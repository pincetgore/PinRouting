"""Sanity gates for the daily geoip build: a broken upstream list must stop the release, not reroute users."""

from __future__ import annotations

import argparse
import ipaddress
import re
from pathlib import Path

from pinrouting.geoip import cidr_of_line

# Fixed floor of CIDRs per downloaded list, about half its 10.2026 size. It always applies: the
# half-of-previous rule alone lets a list shrink a little under half every day. ipinfo_by swung
# between 1199 and 2360 in 11-12.2026. refiltercommunity has held 1..14 entries: non-empty only.
MIN_CIDRS = {
    "antifilterdownloadcommunity.txt": 400,
    "refilter.txt": 10000,
    "refiltercommunity.txt": 1,
    "antifilternetwork.txt": 50000,
    "cdn.lst": 1500,
    "merged.sum": 9000,
    "ipinfo_ru.lst": 30000,
    "ipinfo_by.lst": 600,
    "geolite_ru.lst": 6000,
    "dbip_ru.lst": 6000,
}
_CIDR = re.compile(r"[0-9a-fA-F:.]+/[0-9]+")

# (min, max) IPv4 addresses a built list may cover. In 12.2026 direct covered 49.1M and whitelist 0.22M: one
# 0.0.0.0/0 line in an upstream "add" list would otherwise send nearly all traffic DIRECT, past the VPN,
# and in a "remove" list it would send Russian sites through the VPN.
IPV4_ADDRESSES = {"direct": (25_000_000, 80_000_000), "whitelist": (110_000, 400_000)}
# Foreign addresses (Google DNS) that must never be routed DIRECT
MUST_NOT_CONTAIN = ("8.8.8.8", "2001:4860:4860::8888")


def check_download(name: str, text: str, last: int = 0) -> tuple[int, str | None]:
    """Checks one downloaded list; `last` is its CIDR count in the previous release. Returns (count, error).

    The list must start with a CIDR line and keep enough CIDRs: an empty, HTML or truncated "remove"
    list would silently route blocked IPs DIRECT. A list that had 1000+ CIDRs in the previous release
    must also keep half of that; smaller lists swing too much for this rule.
    """
    lines = text.splitlines()
    first = next((ln for ln in lines if ln.strip() and not ln.lstrip().startswith("#")), "")
    if not _CIDR.fullmatch(first.rstrip()):
        return 0, f"Download {name} is empty or not a CIDR list (first line: '{first[:80]}')"
    count = sum(1 for ln in lines if _CIDR.match(ln))
    minimum, why, fix = MIN_CIDRS[name], "fixed floor", "lower MIN_CIDRS in check_iplists.py"
    if last >= 1000 and last // 2 > minimum:
        minimum, why = last // 2, f"half of {last} in the previous release"
        fix = "run this workflow by hand with accept_list_sizes"
    if count < minimum:
        return count, (
            f"Download {name} has {count} CIDRs, expected at least {minimum} ({why}). Truncated upstream? "
            f"If the drop is real, {fix}."
        )
    return count, None


def check_downloads(directory: Path, prev_file: Path | None, accept: bool) -> list[str]:
    """Checks every list in MIN_CIDRS and writes list-counts.txt, the baseline for the next run."""
    prev: dict[str, int] = {}
    if accept:
        print("::warning::accept_list_sizes: today's list sizes become the new baseline")
    elif prev_file and prev_file.is_file() and (tokens := prev_file.read_text(encoding="utf-8").split()):
        # Lines are "<file> <count>"; strict: a cut file must not quietly drop a list to its fixed floor
        prev = dict(zip(tokens[::2], map(int, tokens[1::2]), strict=True))
    else:
        print("::warning::No list-counts.txt in the release branch: only the fixed floors are checked")

    errors: list[str] = []
    counts: list[str] = []
    for name in MIN_CIDRS:
        text = (directory / name).read_text(encoding="utf-8", errors="replace")
        count, error = check_download(name, text, prev.get(name, 0))
        counts.append(f"{name} {count}\n")
        if error:
            errors.append(error)
    if not errors:
        (directory / "list-counts.txt").write_text("".join(counts), encoding="utf-8")
    return errors


def _networks(text: str) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    cidrs = (cidr_of_line(line) for line in text.splitlines())
    return [ipaddress.ip_network(c, strict=False) for c in cidrs if c]


def check_built_list(name: str, text: str) -> list[str]:
    """Checks one text dump of the geoip builder (output/text/<name>.txt). Returns error messages."""
    nets = _networks(text)
    errors: list[str] = []
    v4 = [n for n in nets if isinstance(n, ipaddress.IPv4Network)]
    total = sum(n.num_addresses for n in ipaddress.collapse_addresses(v4))
    low, high = IPV4_ADDRESSES[name]
    if not low <= total <= high:
        errors.append(f"{name}.txt covers {total:,} IPv4 addresses, expected {low:,} to {high:,}")
    for ip in MUST_NOT_CONTAIN:
        addr = ipaddress.ip_address(ip)
        hit = next((n for n in nets if addr in n), None)
        if hit:
            errors.append(f"{name}.txt would route {ip} DIRECT (via {hit})")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pinrouting check-iplists", description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    downloads = sub.add_parser("downloads", help="check the downloaded lists, write list-counts.txt")
    downloads.add_argument("dir", type=Path, help="dir with the downloaded lists")
    downloads.add_argument("--prev", type=Path, help="list-counts.txt of the previous release")
    downloads.add_argument("--accept", action="store_true", help="skip the half-of-previous-release check")
    output = sub.add_parser("output", help="check the built direct.txt / whitelist.txt")
    output.add_argument("text_dir", type=Path, help="geoip builder output/text dir")
    args = parser.parse_args(argv)

    if args.mode == "downloads":
        errors = check_downloads(args.dir, args.prev, args.accept)
    else:
        errors = []
        texts = {name: (args.text_dir / f"{name}.txt").read_text(encoding="utf-8") for name in IPV4_ADDRESSES}
        for name, text in texts.items():
            errors += check_built_list(name, text)
    for err in errors:
        print(f"::error::{err}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
