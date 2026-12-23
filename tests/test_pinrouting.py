"""Unit tests for logic that silently corrupts published configs when it breaks. Run: make test"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import http.client
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pinrouting.cli.build import build_all
from pinrouting.cli.check_iplists import (
    MIN_CIDRS,
    check_built_list,
    check_download,
    check_downloads,
)
from pinrouting.cli.check_iplists import main as check_iplists_main
from pinrouting.cli.lint import lint_profiles
from pinrouting.cli.lint import main as lint_main
from pinrouting.emitters.shadowrocket import ShadowrocketEmitter
from pinrouting.geosite import is_valid_domain, parse_rule, remove_domains
from pinrouting.models import ProfileConfig, ProfileError


class GeositeParseTest(unittest.TestCase):
    def test_parse_rule(self):
        self.assertEqual(parse_rule("example.com"), ("domain", "example.com"))
        self.assertEqual(parse_rule("full:Example.COM @ads # note"), ("full", "example.com"))
        self.assertEqual(parse_rule(r"regexp:^A\d+$"), ("regexp", r"^A\d+$"))
        self.assertIsNone(parse_rule("   # comment only"))
        self.assertIsNone(parse_rule("domain:"))

    def test_shadowrocket_strips_inline_comment_and_attrs(self):
        emit = ShadowrocketEmitter(Path(".")).convert_domain_rule
        self.assertEqual(emit("domain:foo.ru # bank"), "DOMAIN-SUFFIX,foo.ru")
        self.assertEqual(emit("full:foo.ru @ads"), "DOMAIN,foo.ru")
        self.assertEqual(emit("keyword:foo"), "DOMAIN-KEYWORD,foo")
        self.assertIsNone(emit("regexp:^foo$"))
        self.assertEqual(emit("# Section"), "# Section")

    def test_is_valid_domain_matches_v2fly(self):
        for ok in ("example.com", "a-b.example.com", "xn--p1ai", "3gppnetwork.org"):
            self.assertTrue(is_valid_domain(ok), ok)
        for bad in ("госуслуги.рф", "_dmarc.example.com", "example..com", "-a.com", "a-.com", "a" * 64 + ".com"):
            self.assertFalse(is_valid_domain(bad), bad)


def load_buildtool(name: str):
    """Imports a standalone script from geosite/buildtools."""
    path = Path(__file__).resolve().parent.parent / "geosite" / "buildtools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LintRulesTest(unittest.TestCase):
    def test_full_rule_repeating_a_domain_rule_is_an_error(self):
        lint_geosite_file = load_buildtool("lint_rules").lint_geosite_file
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "cat"
            path.write_text("full:x.example\ndomain:x.example\n", encoding="utf-8")
            self.assertEqual(lint_geosite_file(path), (1, 0))
            path.write_text("full:a.x.example\ndomain:x.example\nfull:y.example\n", encoding="utf-8")
            self.assertEqual(lint_geosite_file(path), (0, 1))

    def test_regexp_go_re2_rejects_is_an_error(self):
        # Python re accepts these, v2fly's Go RE2 does not: the daily geosite build would fail
        lint_geosite_file = load_buildtool("lint_rules").lint_geosite_file
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "cat"
            for bad in (r"^(?!www)x\.example$", r"(?<=a)b", r"(?>a)", r"(a)\1", r"a++b", r"a{2}+", r"^x\.example\Z",
                        r"(?P<n>a)(?P=n)", r"(a)?(?(1)b|c)", r"(?x)a", r"a{1001}", r"a{1,1001}", r"\u0061b"):
                path.write_text(f"regexp:{bad}\n", encoding="utf-8")
                self.assertEqual(lint_geosite_file(path), (1, 0), bad)
            for ok in (r"^(?:a|b)-[0-9a-z]{6}\.example$", r"(?P<name>x)\.example", r"(?i)a+?\.b\++", r"a{2,300}"):
                path.write_text(f"regexp:{ok}\n", encoding="utf-8")
                self.assertEqual(lint_geosite_file(path), (0, 0), ok)

    def test_geoip_line_is_read_like_the_build_reads_it(self):
        # lint must reject what the Shadowrocket emitter cannot parse, and accept inline comments
        lint_geoip_file = load_buildtool("lint_rules").lint_geoip_file
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "list.txt"
            path.write_text("10.0.0.0/24 # office\n10.0.2.0/24 junk\n", encoding="utf-8")
            self.assertEqual(lint_geoip_file(path), (1, 0))

    def test_same_network_written_two_ways_is_a_duplicate(self):
        lint_geoip_file = load_buildtool("lint_rules").lint_geoip_file
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            path = Path(tmp) / "list.txt"
            path.write_text("10.0.0.0/24\n10.0.0.1/24\n", encoding="utf-8")
            self.assertEqual(lint_geoip_file(path), (1, 0))  # no "can be collapsed" warning on top
        self.assertIn("Duplicate CIDR of line 1: '10.0.0.1/24'", out.getvalue())

    def test_collapse_warning_stays_short(self):
        # The real whitelist collapses 11k nets: listing them all put a 330 KB line into the CI log
        lint_geoip_file = load_buildtool("lint_rules").lint_geoip_file
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            path = Path(tmp) / "list.txt"
            path.write_text("".join(f"10.{i}.0.{j}/32\n" for i in range(50) for j in range(64)), encoding="utf-8")
            self.assertEqual(lint_geoip_file(path), (0, 1))
        self.assertIn(
            "3150 IPv4 network(s) can be collapsed: '10.0.0.0/26' can cover: 10.0.0.0/32 (line 1)", out.getvalue()
        )
        self.assertLess(len(out.getvalue()), 1000)


class RoutingSimulationTest(unittest.TestCase):
    def test_missing_category_is_an_error(self):
        # Skipping it let the suite pass while the profile referenced a category that does not exist
        routing = load_buildtool("test_routing")
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "X.JSON"
            cfg.write_text(json.dumps({"ProxySites": ["geosite:no-such-category"]}), encoding="utf-8")
            with self.assertRaisesRegex(FileNotFoundError, "no-such-category"):
                routing.RoutingTestSuite().resolve_json(cfg, "x.example")
            with self.assertRaises(FileNotFoundError):
                routing.GeositeMatcher("gone", Path(tmp) / "gone")

    def test_regexp_is_case_sensitive(self):
        # Domains are matched in lower case, so an upper-case regexp never fires in a client
        routing = load_buildtool("test_routing")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cat"
            path.write_text("regexp:^API\\.\nregexp:^cdn[0-9]\\.\n", encoding="utf-8")
            matcher = routing.GeositeMatcher("cat", path)
        self.assertFalse(matcher.matches("api.example"))
        self.assertTrue(matcher.matches("CDN1.example"))


class GeoblockReportTest(unittest.TestCase):
    def test_lists_are_read_as_plain_or_hosts_format(self):
        report = load_buildtool("geoblock_report")
        text = "# comment\nExample.COM\n0.0.0.0 ads.example # note\nnot a domain!\n\n"
        self.assertEqual(report.parse_domains(text), {"example.com", "ads.example"})

    def test_only_unexpected_direct_routes_are_reported(self):
        report = load_buildtool("geoblock_report")
        resolvers = {"A": lambda d: "DIRECT" if d.endswith(".ru") else "PROXY", "B": lambda d: "PROXY"}
        found = report.find_direct({"x.ru", "ok.ru", "y.com"}, resolvers, allowed=lambda d: d == "ok.ru")
        self.assertEqual(found, {"A": ["x.ru"], "B": []})

    def test_real_profiles_and_allow_list(self):
        # google.com and Twitch are DIRECT on purpose; any other google.com host must be in geoblock-ru
        report = load_buildtool("geoblock_report")
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            lst = Path(tmp) / "geoblock.lst"
            lst.write_text("google.com\ngql.twitch.tv\ngeminiweb-pa.clients.google.com\n", encoding="utf-8")
            self.assertEqual(report.main([str(lst)]), 0)
            lst.write_text("google.com\nunlisted-probe.google.com\n", encoding="utf-8")
            self.assertEqual(report.main([str(lst)]), 1)
        self.assertIn("`unlisted-probe.google.com`", out.getvalue())


class DeduplicateTest(unittest.TestCase):
    def test_ip_in_direct(self):
        dedup = load_buildtool("deduplicate")
        nets, starts = dedup.parse_cidrs_from_text("# c\n10.0.1.0/24\n10.0.0.0/24\n10.0.0.128/25\n2a02:6b8::/32\nbad\n")
        self.assertEqual([str(n) for n in nets], ["10.0.0.0/23"])
        for ip, inside in (("10.0.0.0", True), ("10.0.1.255", True), ("10.0.2.0", False),
                           ("9.255.255.255", False), ("x", False)):
            self.assertEqual(dedup.ip_in_direct(ip, nets, starts), inside, ip)

    def test_ipv6_only_answer_is_not_nxdomain(self):
        # check-host.net shapes: NXDOMAIN is A=[] and AAAA=[] with TTL null; IPv6-only has AAAA but no A
        dedup = load_buildtool("deduplicate")
        nets, starts = dedup.parse_cidrs_from_text("77.88.8.0/24\n")
        direct = [{"A": ["77.88.8.8"], "AAAA": [], "TTL": 60}]
        ipv6_only = [{"A": [], "AAAA": ["2a00:1450:4001:c0f::71"], "TTL": 110}]
        nxdomain = [{"A": [], "AAAA": [], "TTL": None}]

        def check(foreign):
            nodes = {n: direct for n in dedup.RU_NODES} | {g[0]: foreign for g in dedup.FOREIGN_NODES}
            api = lambda url: {"request_id": "r"} if "/check-dns?" in url else nodes
            with mock.patch.object(dedup, "curl_json", api), mock.patch.object(dedup.time, "sleep"):
                return dedup.check_one_domain(1, "domain", "x.example", nets, starts)[3]

        self.assertTrue(check(direct))
        self.assertTrue(check(nxdomain))  # direct where it resolves, gone elsewhere: still a candidate
        self.assertFalse(check(ipv6_only))  # abroad it lives on IPv6 we cannot place: keep it

    def test_candidate_needs_enough_answers_all_inside_the_list(self):
        dedup = load_buildtool("deduplicate")
        nets, starts = dedup.parse_cidrs_from_text("77.88.8.0/24\n")
        inside, outside = ["77.88.8.8"], ["77.88.8.8", "203.0.113.7"]
        ru, abroad = dedup.RU_NODES[0], [group[0] for group in dedup.FOREIGN_NODES]
        for answers, candidate in (
            ({ru: inside, abroad[0]: inside, abroad[1]: inside}, True),
            ({ru: inside, abroad[0]: inside}, False),  # one foreign answer is not enough
            ({n: inside for n in abroad}, False),  # no Russian answer
            ({ru: inside, abroad[0]: inside, abroad[1]: outside}, False),
            ({ru: outside, abroad[0]: inside, abroad[1]: inside}, False),
        ):
            with self.subTest(answers=answers), mock.patch.object(dedup, "resolve_domain", return_value=answers):
                self.assertEqual(dedup.check_one_domain(1, "domain", "x.example", nets, starts)[3], candidate)

    def test_truncated_response_is_retried_not_raised(self):
        # One cut-off check-host.net answer used to kill the whole run and lose every result
        dedup = load_buildtool("deduplicate")
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.side_effect = http.client.IncompleteRead(b"{")
        with mock.patch.object(dedup.urllib.request, "urlopen", return_value=resp) as urlopen, \
                mock.patch.object(dedup.time, "sleep"):
            self.assertIsNone(dedup.curl_json("https://x.example"))
        self.assertEqual(urlopen.call_count, 3)

    def test_inline_comment_keeps_the_cidr(self):
        nets, _ = load_buildtool("deduplicate").parse_cidrs_from_text("10.0.0.0/24 # office # floor 2\n")
        self.assertEqual([str(n) for n in nets], ["10.0.0.0/24"])


class RemoveDomainsTest(unittest.TestCase):
    def test_removes_only_dead_domain_lines(self):
        source = (
            "# Banks\n"
            "domain:dead.example\n"
            "\n"
            "full:alive.example\n"
            "domain:dead.example.org\n"
            "keyword:dead\n"
            r"regexp:^dead\.example$" "\n"
            "full:dead.example @ads # dup with attr\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cat"
            path.write_text(source, encoding="utf-8")
            removed = remove_domains(path, {"dead.example"})
            self.assertEqual(removed, 2)
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                "# Banks\n\nfull:alive.example\ndomain:dead.example.org\nkeyword:dead\n" r"regexp:^dead\.example$" "\n",
            )

    def test_blank_lines_collapse_only_where_a_rule_was_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cat"
            path.write_text("a.example\n\n\nb.example\n\ndead.example\n\nc.example\n", encoding="utf-8")
            self.assertEqual(remove_domains(path, {"dead.example"}), 1)
            self.assertEqual(path.read_text(encoding="utf-8"), "a.example\n\n\nb.example\n\nc.example\n")


@unittest.skipUnless(importlib.util.find_spec("dns"), "dnspython is not installed")
class DomainLivenessTest(unittest.TestCase):
    def test_suffix_rule_alive_when_subdomain_resolves(self):
        import dns.asyncresolver
        import dns.resolver
        from pinrouting.cli.check_dead import check_domain_liveness

        # Like xmpush.xiaomi.com: NXDOMAIN for the rule itself, a live name below it
        async def fake_resolve(self, name, rdtype):
            if name == "api.ent.example":
                return object()
            raise dns.resolver.NXDOMAIN

        def alive(domain: str, suffix: bool) -> bool:
            return asyncio.run(check_domain_liveness(domain, ["192.0.2.1"], retries=0, suffix=suffix))[0]

        with mock.patch.object(dns.asyncresolver.Resolver, "resolve", fake_resolve):
            self.assertTrue(alive("ent.example", suffix=True))
            self.assertFalse(alive("ent.example", suffix=False))
            self.assertFalse(alive("dead.example", suffix=True))

    def test_dead_only_when_every_resolver_says_nxdomain(self):
        import dns.asyncresolver
        import dns.exception
        import dns.resolver
        from pinrouting.cli.check_dead import check_domain_liveness

        gone, timeout, no_a = dns.resolver.NXDOMAIN, dns.exception.Timeout, dns.resolver.NoAnswer
        for answers, alive in (
            ((gone, gone, gone), False),
            ((gone, gone, timeout), True),
            ((timeout, timeout, timeout), True),
            ((gone, gone, no_a), True),
            ((gone, gone, None), True),
        ):
            by_server = dict(zip(("192.0.2.1", "192.0.2.2", "192.0.2.3"), answers, strict=True))

            async def fake_resolve(self, name, rdtype, by_server=by_server):
                if error := by_server[self.nameservers[0]]:
                    raise error
                return object()

            with self.subTest(answers=answers), \
                    mock.patch.object(dns.asyncresolver.Resolver, "resolve", fake_resolve):
                result = asyncio.run(check_domain_liveness("x.example", list(by_server), retries=0))
                self.assertEqual(result[0], alive, result[1])

    def test_only_remove_deletes_and_never_from_excluded_files(self):
        from pinrouting.cli import check_dead

        async def fake_liveness(domain, **_):
            return domain != "dead.example", "fake"

        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(check_dead, "check_domain_liveness", fake_liveness):
            data = Path(tmp) / "geosite/data"
            data.mkdir(parents=True)
            (Path(tmp) / "profiles").mkdir()
            source = "domain:live.example\ndomain:dead.example\n"
            for name in ("cat", "skipped"):
                (data / name).write_text(source, encoding="utf-8")
            args = ["--root-dir", tmp, "--exclude-files", "skipped"]

            self.assertEqual(check_dead.main(args), 0)
            self.assertEqual((data / "cat").read_text(encoding="utf-8"), source)  # dry run
            self.assertEqual(check_dead.main([*args, "--remove"]), 0)
            self.assertEqual((data / "cat").read_text(encoding="utf-8"), "domain:live.example\n")
            self.assertEqual((data / "skipped").read_text(encoding="utf-8"), source)

    def test_moved_or_dead_dns_hosts_pin_is_reported(self):
        import dns.resolver
        from pinrouting.cli.check_dead import stale_dns_hosts

        live = {"same.example": {"203.0.113.7", "203.0.113.8"}, "moved.example": {"198.51.100.1"}}

        def resolve(host: str) -> set[str]:
            if host not in live:
                raise dns.resolver.NXDOMAIN
            return live[host]

        with tempfile.TemporaryDirectory() as tmp:
            hosts = {"same.example": "203.0.113.7", "moved.example": "203.0.113.9", "gone.example": "203.0.113.10"}
            (Path(tmp) / "p.json").write_text(json.dumps({"Name": "p", "DnsHosts": hosts}), encoding="utf-8")
            problems = stale_dns_hosts(Path(tmp), resolve)
        self.assertEqual(len(problems), 2)
        self.assertIn("gone.example to 203.0.113.10, but gone.example does not resolve (NXDOMAIN)", problems[0])
        self.assertIn("moved.example to 203.0.113.9, but DNS now answers 198.51.100.1", problems[1])


class LintProfilesTest(unittest.TestCase):
    def test_typos_in_profile_values_are_errors(self):
        profile = {
            "Name": "x",
            "FakeDNS": "ture",
            "RemoteDNSIP": "9.9.9",
            "DomainStrategy": "Bogus",
            "DirectSites": ["geosite:ok"],
            "ProxySites": ["domain:example.org"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for d in ("profiles", "geosite/data", "geoip"):
                (root / d).mkdir(parents=True)
            (root / "geosite/data/ok").write_text("example.com\n", encoding="utf-8")
            (root / "geoip/config.json").write_text('{"input": []}', encoding="utf-8")
            (root / "profiles/X.json").write_text(json.dumps(profile), encoding="utf-8")
            errors = "\n".join(lint_profiles(root))
        for expected in ("FakeDNS", "RemoteDNSIP", "DomainStrategy", "domain:example.org"):
            self.assertIn(expected, errors)
        self.assertEqual(errors.count("\n"), 3, errors)  # nothing else is reported

    def test_categories_must_exist_in_the_repo(self):
        geoip_config = {"input": [
            {"type": "text", "action": "remove", "args": {"name": "gone"}},
            {"type": "private", "action": "add"},
            {"type": "text", "action": "add", "args": {"name": "RU"}},
            {"type": "maxmindMMDB", "action": "add", "args": {"wantedList": ["BY"]}},
        ]}
        profile = {
            "Name": "x",
            "ProxySites": ["geosite:ok", "geosite:missing", "geosite:.DS_Store"],
            "DirectIp": ["geoip:ru", "geoip:by", "geoip:private", "geoip:gone", "10.0.0.0/8"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for d in ("profiles", "geosite/data", "geoip"):
                (root / d).mkdir(parents=True)
            (root / "geosite/data/ok").write_text("example.com\n", encoding="utf-8")
            (root / "geosite/data/.DS_Store").write_text("", encoding="utf-8")  # Finder litter is not a category
            (root / "geoip/config.json").write_text(json.dumps(geoip_config), encoding="utf-8")
            (root / "profiles/X.json").write_text(json.dumps(profile), encoding="utf-8")
            errors = lint_profiles(root)
        self.assertEqual(len(errors), 3, errors)
        self.assertIn("'missing'", errors[0])
        self.assertIn("'.DS_Store'", errors[1])
        self.assertIn("'gone'", errors[2])


class ExitCodeTest(unittest.TestCase):
    """CI looks only at the exit code: a gate that finds the problem and returns 0 publishes it."""

    def test_check_iplists_output(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            (Path(tmp) / "direct.txt").write_text("10.0.0.0/7\n", encoding="utf-8")
            (Path(tmp) / "whitelist.txt").write_text("10.0.0.0/14\n", encoding="utf-8")
            self.assertEqual(check_iplists_main(["output", tmp]), 0)
            (Path(tmp) / "whitelist.txt").write_text("0.0.0.0/0\n", encoding="utf-8")
            self.assertEqual(check_iplists_main(["output", tmp]), 1)
        self.assertIn("::error::whitelist.txt", out.getvalue())

    def test_lint(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            for d in ("profiles", "geosite/data", "geosite/buildtools", "geoip"):
                (root / d).mkdir(parents=True)
            (root / "geoip/config.json").write_text('{"input": []}', encoding="utf-8")
            profile, rules_linter = root / "profiles/X.json", root / "geosite/buildtools/lint_rules.py"
            for name, linter_code, expected in (("x", 0, 0), ("", 0, 1), ("x", 1, 1)):
                with self.subTest(name=name, linter_code=linter_code):
                    profile.write_text(json.dumps({"Name": name}), encoding="utf-8")
                    rules_linter.write_text(f"raise SystemExit({linter_code})\n", encoding="utf-8")
                    self.assertEqual(lint_main(["--root-dir", tmp]), expected)

    def test_lint_rules(self):
        lint_rules = load_buildtool("lint_rules")
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.multiple(lint_rules, GEOSITE_DIR=Path(tmp), GEOIP_DIR=Path(tmp) / "none"):
            rules = Path(tmp) / "cat"
            rules.write_text("domain:x.example\n", encoding="utf-8")
            lint_rules.main()
            rules.write_text("domain:-bad-.example\n", encoding="utf-8")
            with self.assertRaises(SystemExit) as cm:
                lint_rules.main()
        self.assertEqual(cm.exception.code, 1)


class ShadowrocketProfileTest(unittest.TestCase):
    def test_dropped_regexp_rules_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            src, dst = Path(tmp) / "cat", Path(tmp) / "cat.list"
            src.write_text("# note\n\ndomain:x.example\nregexp:^nas$\n", encoding="utf-8")
            self.assertEqual(ShadowrocketEmitter(Path(tmp)).build_ruleset_file(src, dst, repo="o/r", updated_str=""), 1)
        self.assertIn("cat: 1 regexp rule(s)", out.getvalue())

    def test_ip_rule_without_equivalent_is_an_error(self):
        cfg = ProfileConfig.from_dict({"Name": "x", "DirectIp": ["geoip:private"], "BlockIp": ["203.0.113.0/24"]})
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "203.0.113.0/24"):
            ShadowrocketEmitter(Path(tmp)).emit_profile("X", cfg, Path(tmp), repo="o/r", epoch="0", updated_str="")

    def test_settings_shadowrocket_cannot_follow_are_errors(self):
        # The .CONF hardcodes always-real-ip and resolve-then-match-IP; Happ/INCY would obey the profile instead
        for key, value in (("FakeDNS", "true"), ("DomainStrategy", "AsIs")):
            cfg = ProfileConfig.from_dict({"Name": "x", key: value})
            with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, key):
                ShadowrocketEmitter(Path(tmp)).emit_profile("X", cfg, Path(tmp), repo="o/r", epoch="0", updated_str="")


class IpListGateTest(unittest.TestCase):
    def test_download_must_be_a_cidr_list_of_enough_size(self):
        name = "antifilterdownloadcommunity.txt"  # fixed floor 400
        full = "# header\n" + "".join(f"10.{i >> 8}.{i & 255}.0/24\n" for i in range(500))
        self.assertEqual(check_download(name, full), (500, None))
        self.assertIn("not a CIDR list", check_download(name, "<html>\n10.0.0.0/24\n")[1] or "")
        self.assertIn("not a CIDR list", check_download(name, "")[1] or "")
        self.assertIn("at least 400", check_download(name, "10.0.0.0/24\n")[1] or "")
        # 1000+ CIDRs in the previous release: half of that raises the fixed floor
        self.assertIn("at least 1000", check_download(name, full, last=2000)[1] or "")
        self.assertIsNone(check_download(name, full, last=100)[1])

    def test_daily_shrinking_never_goes_below_the_fixed_floor(self):
        # Losing just under half every day passed the previous-release check each time
        text = "".join(f"10.{i >> 8}.{i & 255}.0/24\n" for i in range(6000))
        self.assertIn("at least 9000", check_download("merged.sum", text, last=11000)[1] or "")

    def test_built_list_too_big_or_foreign(self):
        self.assertEqual(check_built_list("whitelist", "10.0.0.0/14\n2a02:6b8::/32\n"), [])
        errors = check_built_list("whitelist", "77.88.8.0/24\n0.0.0.0/0\n")
        self.assertEqual(len(errors), 2)  # over the address limit, and 8.8.8.8 goes DIRECT
        self.assertEqual(len(check_built_list("direct", "10.0.0.0/7\n8.8.8.0/24\n")), 1)
        # A /13 (524k addresses) fits under the old 1M whitelist limit: twice today's whole list
        self.assertEqual(len(check_built_list("whitelist", "10.0.0.0/13\n")), 1)

    def test_nearly_empty_built_list_is_an_error(self):
        # 0.0.0.0/0 in an upstream "remove" list leaves only the IPv6 nets: the file is not empty,
        # yet every Russian IP goes through the VPN
        for name in ("direct", "whitelist"):
            errors = check_built_list(name, "2a02:6b8::/32\n")
            self.assertEqual(len(errors), 1, name)
            self.assertIn("covers 0 IPv4 addresses", errors[0])

    def test_failed_check_keeps_yesterdays_baseline(self):
        # list-counts.txt is tomorrow's baseline: written after a failure, a truncated size would
        # lower the half-of-previous floor for good
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            d = Path(tmp)
            for name, floor in MIN_CIDRS.items():
                (d / name).write_text("".join(f"10.{i >> 8 & 255}.{i & 255}.0/24\n" for i in range(floor)))
            baseline = d / "list-counts.txt"
            self.assertEqual(check_downloads(d, None, accept=False), [])
            self.assertIn("refilter.txt 10000\n", baseline.read_text())
            self.assertEqual(check_downloads(d, baseline, accept=False), [])  # reads its own output back

            yesterday = d / "prev.txt"
            yesterday.write_text("refilter.txt 30000\nmerged.sum\n")  # cut off
            with self.assertRaises(ValueError):
                check_downloads(d, yesterday, accept=False)
            yesterday.write_text("refilter.txt 30000\n")
            baseline.unlink()
            errors = check_downloads(d, yesterday, accept=False)
            self.assertEqual(len(errors), 1)
            self.assertIn("at least 15000", errors[0])
            self.assertFalse(baseline.exists())
            self.assertEqual(check_downloads(d, yesterday, accept=True), [])  # a real drop, accepted by hand
            self.assertTrue(baseline.exists())


class BuildTest(unittest.TestCase):
    def test_bad_inputs_stop_the_build(self):
        # Silently falling back would publish profile URLs and "now" instead of the pinned values
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "HAPP").mkdir()
            (root / "HAPP/DEFAULT.JSON").write_text("{", encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                build_all(root, repo="o/r")
            (root / "HAPP/DEFAULT.JSON").unlink()
            with self.assertRaisesRegex(ValueError, "abc"):
                build_all(root, repo="o/r", epoch="abc")


class BuiltFilesTest(unittest.TestCase):
    """Builds one small profile the way CI does and reads what the clients would download."""

    GEODATA_REF = "a" * 40

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        sources = {
            "profiles/MINI.json": json.dumps({
                "Name": "Mini",
                "DnsHosts": {"a.example": "203.0.113.7"},
                "ProxySites": ["geosite:foreign"],
                "DirectSites": ["geosite:local"],
                "DirectIp": ["geoip:direct", "geoip:whitelist"],
            }),
            "geosite/data/foreign": "domain:foreign.example\n",
            "geosite/data/local": "full:local.example\n",
            "text/direct.txt": "77.88.0.0/18\n2a02:6b8::/32\n",
            "text/whitelist.txt": "213.24.64.0/24\n",
        }
        for name, text in sources.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            build_all(self.root, repo="o/r", epoch="1800000000", geoip_text_dir=self.root / "text",
                      geodata_ref=self.GEODATA_REF)

    def lines(self, name: str) -> list[str]:
        """Lines of a built file without comments and blanks."""
        text = (self.root / name).read_text(encoding="utf-8")
        return [ln for ln in text.splitlines() if ln and not ln.startswith("#")]

    def test_shadowrocket_conf(self):
        conf = self.lines("SHADOWROCKET/MINI.CONF")
        raw = "https://raw.githubusercontent.com/o/r/main/SHADOWROCKET"
        for line in (
            "dns-server = https://dns.quad9.net/dns-query, 9.9.9.9",
            "fallback-dns-server = https://common.dot.dns.yandex.net/dns-query, 77.88.8.8, system",
            f"update-url = {raw}/MINI.CONF",
            "a.example = 203.0.113.7",
        ):
            self.assertIn(line, conf)
        self.assertEqual(conf[conf.index("[Rule]") + 1:], [
            f"RULE-SET,{raw}/rules/foreign.list,PROXY",
            f"RULE-SET,{raw}/rules/local.list,DIRECT",
            f"RULE-SET,{raw}/rules/direct-ips.list,DIRECT",
            f"RULE-SET,{raw}/rules/whitelist-ips.list,DIRECT",
            "FINAL,PROXY",
        ])

    def test_shadowrocket_lists(self):
        for name, rules in (
            ("foreign", ["DOMAIN-SUFFIX,foreign.example"]),
            ("local", ["DOMAIN,local.example"]),
            ("direct-ips", ["IP-CIDR,77.88.0.0/18", "IP-CIDR6,2a02:6b8::/32"]),
            ("whitelist-ips", ["IP-CIDR,213.24.64.0/24"]),
        ):
            with self.subTest(name=name):
                self.assertEqual(self.lines(f"SHADOWROCKET/rules/{name}.list"), rules)

    def test_happ_and_incy_files(self):
        cdn = "https://cdn.jsdelivr.net/gh"
        for client, scheme in (("HAPP", "happ"), ("INCY", "incy")):
            with self.subTest(client=client):
                config = json.loads((self.root / client / "MINI.JSON").read_text(encoding="utf-8"))
                self.assertEqual(config["Geoipurl"], f"{cdn}/o/r@{self.GEODATA_REF}/geoip.dat")
                self.assertEqual(config["Geositeurl"], f"{cdn}/o/r@{self.GEODATA_REF}/geosite.dat")
                self.assertEqual(config["LastUpdated"], "1800000000")

                prefix, _, payload = self.lines(f"{client}/MINI.DEEPLINK")[0].partition("/onadd/")
                self.assertEqual(prefix, f"{scheme}://routing")
                # Same profile, but on @release: a deeplink is imported once and never refreshed
                release = {"Geoipurl": f"{cdn}/pincetgore/PinRouting@release/geoip.dat",
                           "Geositeurl": f"{cdn}/pincetgore/PinRouting@release/geosite.dat"}
                self.assertEqual(json.loads(base64.b64decode(payload)), config | release)
        self.assertEqual(self.lines("INCY/MINI.AUTOLINK"),
                         ["incy://autorouting/onadd/https://raw.githubusercontent.com/o/r/main/INCY/MINI.JSON"])


class ProfileConfigTest(unittest.TestCase):
    def test_unknown_key_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "ProxySite"):
            ProfileConfig.from_dict({"Name": "x", "ProxySite": ["geosite:youtube"]})

    def test_bad_values_are_rejected_on_load(self):
        # build loads profiles without lint: a bad value must not reach the emitted configs
        bad = {
            "Name": "",
            "FakeDNS": "ture",
            "RemoteDNSIP": "9.9.9",
            "DomesticDNSType": "DoQ",
            "DomainStrategy": "Bogus",
            "RouteOrder": "block-proxy-dirct",
            "DnsHosts": {"a.example": "nope"},
            "ProxySites": ["domain:example.org"],
            "BlockIp": ["10.0.0.0/33"],
        }
        with self.assertRaises(ValueError) as cm:
            ProfileConfig.from_dict(bad)
        for expected in ("Name", "FakeDNS", "RemoteDNSIP", "DomesticDNSType", "DomainStrategy", "RouteOrder",
                         "a.example", "domain:example.org", "10.0.0.0/33"):
            self.assertIn(expected, str(cm.exception))

    def test_empty_addresses_and_broken_hosts_are_rejected(self):
        for key, value in (("RemoteDNSDomain", ""), ("DomesticDNSDomain", " "), ("Geoipurl", ""), ("Geositeurl", ""),
                           ("DnsHosts", {"a.example = 203.0.113.7\n[Rule]": "203.0.113.7"})):
            with self.subTest(key=key), self.assertRaisesRegex(ProfileError, key):
                ProfileConfig.from_dict({"Name": "x", key: value})

    def test_wrong_json_types_are_profile_errors(self):
        # lint reports ProfileError per file; anything else crashed it with a traceback
        for key, value in (("DnsHosts", ["a.example"]), ("DnsHosts", {"a.example": 1}), ("DirectSites", [1]),
                           ("ProxyIp", None), ("BlockSites", "geosite:ads"), ("RemoteDNSIP", 9), ("Name", 5)):
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ProfileError, f"^{key} must be"):
                ProfileConfig.from_dict({"Name": "x", key: value})
        with self.assertRaisesRegex(ProfileError, "JSON object"):
            ProfileConfig.from_dict([])  # type: ignore[arg-type]

    def test_known_keys_load(self):
        cfg = ProfileConfig.from_dict({
            "Name": "x",
            "ProxySites": ["geosite:youtube"],
            "GlobalProxy": True,
            "DnsHosts": {"a.example": "203.0.113.7"},
            "ProxyIp": ["10.0.0.1/24"],  # host bits set: clients accept it, so must we
        })
        self.assertEqual(cfg.proxy_sites, ["geosite:youtube"])
        self.assertEqual(cfg.global_proxy, "true")
        self.assertEqual(ProfileConfig.from_dict({}).name, "Default")


if __name__ == "__main__":
    unittest.main()
