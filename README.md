# 🛡️ PinRouting

[![Build and Update Routing](https://github.com/pincetgore/PinRouting/actions/workflows/build-and-update.yml/badge.svg)](https://github.com/pincetgore/PinRouting/actions/workflows/build-and-update.yml)
[![Check and Cleanup Dead Entries](https://github.com/pincetgore/PinRouting/actions/workflows/check-dead-entries.yml/badge.svg)](https://github.com/pincetgore/PinRouting/actions/workflows/check-dead-entries.yml)
[![GitHub Release](https://img.shields.io/github/v/release/pincetgore/PinRouting?style=flat-square&color=blue)](https://github.com/pincetgore/PinRouting/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Clients](https://img.shields.io/badge/Clients-Happ%20%7C%20INCY%20%7C%20Shadowrocket-blueviolet?style=flat-square)](#-быстрая-установка)
<p align="center">
  <a href="https://yoomoney.ru/to/4100119554027650">
    <img src="https://img.shields.io/badge/Поддержать-ЮMoney-8B3FFD?style=for-the-badge&logo=yoomoney&logoColor=white" alt="Поддержать" />
  </a>
</p>

Оптимизированные конфигурации маршрутизации (роутинга) для мобильных устройств для клиентов **Happ**, **INCY** и **Shadowrocket** на базе кастомных легковесных баз GeoIP и Geosite.

Проект автоматически собирает компактные бинарные базы правил (`geoip.dat` и `geosite.dat`), блокирует крупные рекламные сети и обеспечивает прямое соединение (Direct) с российскими сервисами без задержек VPN, направляя заблокированные и зарубежные ресурсы в прокси-туннель.

---

## 📱 Быстрая установка

### Для Happ

<table width="100%">
<thead><tr><th align="left">Профиль</th><th align="left">Файл диплинка (.DEEPLINK)</th><th align="left">JSON-конфиг</th><th align="left">Описание</th></tr></thead>
<tbody>
<tr>
  <td><b>DEFAULT</b></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/HAPP/DEFAULT.DEEPLINK">DEFAULT.DEEPLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/HAPP/DEFAULT.JSON">DEFAULT.JSON</a></td>
  <td><b>Основной профиль:</b> RU/BY, банки, гос. сервисы, Twitch напрямую. YouTube, Telegram, GitHub и зарубежный интернет — через прокси. Реклама заблокирована.</td>
</tr>
<tr>
  <td><b>WHITELIST</b></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/HAPP/WHITELIST.DEEPLINK">WHITELIST.DEEPLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/HAPP/WHITELIST.JSON">WHITELIST.JSON</a></td>
  <td><b>Белый список:</b> Напрямую идут <i>только</i> проверенные ресурсы из <code>geosite:whitelist</code> и <code>geoip:whitelist</code> (банки, Госуслуги и др.). Весь остальной интернет — через прокси.</td>
</tr>
<tr>
  <td><b>BASIC</b></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/HAPP/BASIC.DEEPLINK">BASIC.DEEPLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/HAPP/BASIC.JSON">BASIC.JSON</a></td>
  <td><b>Базовый профиль:</b> Настроены DoH DNS, ссылки на кастомные базы geodata и прямой доступ для системных пуш-уведомлений (<code>geosite:apple-push</code>, <code>geosite:android-push</code>), без других правил (для ручной настройки).</td>
</tr>
</tbody>
</table>

У Happ нет автообновления профиля по ссылке, как у INCY: `.DEEPLINK` (`happ://routing/onadd/...`) импортирует профиль один раз. Чтобы профиль обновлялся, его должен отдавать VPN-провайдер в подписке — заголовком `routing: <содержимое .DEEPLINK>` или отдельной строкой в теле подписки ([документация Happ](https://www.happ.su/main/ru/dev-docs/routing)).

Гео-файлы Happ перекачивает, когда в профиле приходит более новый `LastUpdated`, но, по документации, не чаще раза в неделю. Поэтому изменения в правилах доменов и IP доходят до Happ с задержкой до 7 дней.

### Для INCY

<table width="100%">
<thead><tr><th align="left">Профиль</th><th align="left">Автообновление (Autorouting)</th><th align="left">Разовый импорт (.DEEPLINK)</th><th align="left">JSON-конфиг</th><th align="left">Описание</th></tr></thead>
<tbody>
<tr>
  <td><b>DEFAULT</b></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/DEFAULT.AUTOLINK">DEFAULT.AUTOLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/DEFAULT.DEEPLINK">DEFAULT.DEEPLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/DEFAULT.JSON">DEFAULT.JSON</a></td>
  <td><b>Основной профиль:</b> Полная маршрутизация с разделением RU-трафика и зарубежных ресурсов.</td>
</tr>
<tr>
  <td><b>WHITELIST</b></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/WHITELIST.AUTOLINK">WHITELIST.AUTOLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/WHITELIST.DEEPLINK">WHITELIST.DEEPLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/WHITELIST.JSON">WHITELIST.JSON</a></td>
  <td><b>Белый список:</b> Прямой доступ только к доверенным государственным и банковским сервисам.</td>
</tr>
<tr>
  <td><b>BASIC</b></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/BASIC.AUTOLINK">BASIC.AUTOLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/BASIC.DEEPLINK">BASIC.DEEPLINK</a></td>
  <td><a href="https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/INCY/BASIC.JSON">BASIC.JSON</a></td>
  <td><b>Базовый профиль:</b> Системные пуши напрямую, DNS и базы geodata для тонкой ручной кастомизации.</td>
</tr>
</tbody>
</table>

### Для Shadowrocket

Импортируйте нужный `.CONF` файл по ссылке в Shadowrocket (**Config** ➔ **+** ➔ вставить URL):

* 🛡️ **[DEFAULT.CONF](https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/SHADOWROCKET/DEFAULT.CONF)** — основной профиль со всеми оптимизациями.
* 📋 **[WHITELIST.CONF](https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/SHADOWROCKET/WHITELIST.CONF)** — режим строгого белого списка.
* ⚙️ **[BASIC.CONF](https://raw.githubusercontent.com/pincetgore/PinRouting/refs/heads/main/SHADOWROCKET/BASIC.CONF)** — базовый профиль без предустановленных правил маршрутизации сайтов.

---

## 🧭 Логика маршрутизации

Правила проверяются по порядку `block → proxy → direct` (`RouteOrder: block-proxy-direct`), и срабатывает первое совпадение. Поэтому домен из списка Proxy уйдёт в VPN, даже если он (или его родительский домен) есть в списке Direct.

1. **Блокировка (Block / Reject):**
   * Рекламные сети и баннеры (`geosite:category-ads`). Аналитика (Google Analytics, AppsFlyer и т.п.) не блокируется: без неё ломаются сайты и ссылки в приложениях.
   * Торрент-трекеры (`geosite:torrent`), предотвращающие утечки в туннель и нагрузку на сервер.
2. **Проксирование (Proxy):**
   * Заблокированные и международные социальные сети: YouTube (`geosite:youtube`), Telegram (`geosite:telegram`), Instagram / Threads (`geosite:instagram`), X / Twitter (`geosite:twitter`).
   * Инструменты разработки: GitHub (`geosite:github`).
   * Ресурсы, блокирующие пользователей из РФ (GeoBlock): AI-сервисы (ChatGPT, Claude, Gemini, Copilot), Canva, Spotify, Notion и др. (`geosite:category-geoblock-ru`).
3. **Системные исключения (Direct):**
   * Push-уведомления Apple (`geosite:apple-push`) и Google FCM / Huawei HMS / Xiaomi (`geosite:android-push`).
   * Загрузка системных обновлений iOS/macOS (`geosite:apple-update`).
   * Скачивание APK и приложений из Google Play (`geosite:google-play`).
   * Домены локального определения IP (`geosite:domains-geo-detect`).
   * VoWiFi / IMS операторов связи: домен `3gppnetwork.org` в `geosite:whitelist` и IP шлюзов ePDG в `geoip:whitelist` (IKE/IPsec не несёт домена, поэтому маршрут выбирается по IP).
4. **Прямое соединение (Direct):**
   * Локальные и приватные адреса (`geosite:private`, `geoip:private`).
   * Российские ресурсы, порталы и банки (`geosite:category-ru`, `geoip:direct` — IP РФ/РБ без заблокированных РКН и зарубежных CDN, плюс `CUSTOM-LIST-ADD.txt`).
   * Ресурсы белого списка (`geosite:whitelist`, `geoip:whitelist`).
   * Стриминг и медиа: Twitch (`geosite:twitch`), Pinterest (`geosite:pinterest`).
5. **Финальное правило (Catch-all):** весь остальной трафик, не попавший ни в одно правило выше (в том числе по IP), направляется через Proxy.

В профиле WHITELIST в Proxy идут `category-geoblock-ru`, `youtube`, `instagram` и `twitter`, а напрямую — только системные исключения и белый список. Сайт, домен которого не найден в списках, проверяется по IP: Happ/INCY (`DomainStrategy: IPIfNonMatch`) и Shadowrocket одинаково узнают IP и сверяют его с `geoip:direct` / `geoip:whitelist`.

---

## ⚙️ Настройки DNS

Все сгенерированные конфигурации по умолчанию используют защищённые DoH/DoH3 резолверы. Happ и INCY делят запросы между ними, как описано ниже. В Shadowrocket все запросы идут на Remote DNS, а Domestic DNS — резервный:

* **Remote DNS (для зарубежных и заблокированных доменов):**
  * `Quad9 DoH3/DoH` — `https://dns.quad9.net/dns-query` (IP: `9.9.9.9`)
* **Domestic DNS (для прямого соединения и российских ресурсов):**
  * `Yandex DoH` — `https://common.dot.dns.yandex.net/dns-query` (IP: `77.88.8.8`)
* **Статические DNS-записи (`DnsHosts`):**
  * Прямой резолвинг кабинетов ФНС (`lkfl2.nalog.ru`, `lknpd.nalog.ru`) для гарантированного доступа.

---

## 📦 Релизы и ссылки на базы

Скомпилированные файлы всегда доступны в ветке [`release`](https://github.com/pincetgore/PinRouting/tree/release) и через глобальный CDN:

| Файл | Описание | Прямая ссылка через jsDelivr CDN |
| :--- | :--- | :--- |
| `geoip.dat` | Бинарная база диапазонов IP | `https://cdn.jsdelivr.net/gh/pincetgore/PinRouting@release/geoip.dat` |
| `geosite.dat` | Бинарная база доменных правил | `https://cdn.jsdelivr.net/gh/pincetgore/PinRouting@release/geosite.dat` |
| `geoip.dat.sha256` | Контрольная сумма SHA-256 | `https://cdn.jsdelivr.net/gh/pincetgore/PinRouting@release/geoip.dat.sha256` |
| `geosite.dat.sha256` | Контрольная сумма SHA-256 | `https://cdn.jsdelivr.net/gh/pincetgore/PinRouting@release/geosite.dat.sha256` |
| `text.tar.gz` | Текстовые дампы CIDR списков | В релизах [GitHub Releases](https://github.com/pincetgore/PinRouting/releases) |

JSON-профили Happ и INCY (подписка провайдера у Happ, автообновление у INCY) ссылаются не на `@release`, а на конкретный коммит ветки `release` (`@<sha>`): такие ссылки jsDelivr отдаёт без устаревшего кэша, а новый коммит приходит с ежедневным обновлением профиля. Разовый импорт через `.DEEPLINK` профиль не обновляет, поэтому в диплинках стоит `@release`: по нему всегда скачивается последняя сборка, хотя jsDelivr может несколько часов отдавать прежние файлы.

---

## 🔄 Автоматизация (CI/CD)

В репозитории настроен автоматический пайплайн GitHub Actions:

### 1. `build-and-update.yml` (Сборка баз и конфигов)
1. **Проверяет синтаксис** и валидность всех профилей и правил (`ruff`, `pinrouting lint`).
2. **Загружает свежие списки** GeoLite2, DB-IP, IPinfo, Re:filter, Antifilter и CDN (пустой, битый или сократившийся вдвое против прошлого релиза список останавливает сборку; если сокращение настоящее, запустите workflow вручную с `accept_list_sizes`; ниже минимума из `MIN_CIDRS` список не пройдёт и так).
3. **Компилирует бинарные файлы** `geoip.dat` и `geosite.dat` через `geoip-tool` и `domain-list-community` (версии сборщиков закреплены по SHA). Слишком большой или почти пустой итоговый список `direct`/`whitelist` (например, из-за `0.0.0.0/0` в чужом списке) останавливает сборку.
4. **Генерирует клиентские конфигурации** Happ, INCY и Shadowrocket (IP-списки Shadowrocket строятся из тех же `direct`/`whitelist`, что и `geoip.dat`).
5. **Запускает тесты** (`pinrouting test`): модульные тесты из `tests/` и симуляцию роутинга всех профилей на только что собранных конфигурациях.
6. **Публикует релизы**: сначала ветку `release` с бинарниками и контрольными суммами (профили ссылаются на её коммит), затем GitHub Release с архивом `text.tar.gz`. Предыдущие релизы и их теги удаляются, остаётся только последний.

Расписание запуска: **ежедневно в 01:00 UTC**, при коммите в `main`, который меняет данные, профили, код, тесты или сам workflow, либо вручную через **Actions**.

### 2. `check-dead-entries.yml` (Проверка и очистка неживых доменов)
1. **Проверяет домены** через 3 независимых DNS-резолвера (`1.1.1.1`, `8.8.8.8`, `77.88.8.8`): домен считается неживым, только если **все** резолверы ответили `NXDOMAIN`. Ошибки и таймауты считаются «жив».
2. **Формирует детальный отчет** в Markdown и JSON (прикрепляется к GitHub Step Summary и артефактам).
3. **Удаляет неживые домены**, пересобирает конфиги, прогоняет линтер и тесты и создает Pull Request (`action: pr`) либо коммитит в ветку.
4. **Сверяет сторонние geoblock-списки** (itdoginfo, dartraiden, RussiaFancyLists) с профилями: геоблокированные сервисы, которые уходят в DIRECT, попадают в отчёт. Данные не меняются: пропуски добавляются в `category-geoblock-ru`, осознанные исключения — в `geosite/buildtools/geoblock_allow_direct.txt`.

IP-списки не проверяются: APNs и RU-only хосты не отвечают зарубежным CI-раннерам, поэтому «нет ответа» не значит «не используется».

Расписание запуска: **ежемесячно 1-го числа в 03:00 UTC** или вручную через **Actions** (`workflow_dispatch`).

---

## 📁 Структура репозитория

```text
├── .github/workflows/
│   ├── build-and-update.yml   # Автоматизированный CI/CD пайплайн сборки
│   └── check-dead-entries.yml # Проверка и очистка неживых доменов (PR / Commit)
├── HAPP/                      # Конфигурации и диплинки для клиента Happ
│   ├── DEFAULT.JSON / .DEEPLINK
│   ├── WHITELIST.JSON / .DEEPLINK
│   └── BASIC.JSON / .DEEPLINK
├── INCY/                      # Конфигурации для клиента INCY (автообновление и разовый импорт)
│   ├── DEFAULT.JSON / .AUTOLINK / .DEEPLINK
│   ├── WHITELIST.JSON / .AUTOLINK / .DEEPLINK
│   └── BASIC.JSON / .AUTOLINK / .DEEPLINK
├── SHADOWROCKET/              # Конфигурации и списки правил для Shadowrocket
│   ├── DEFAULT.CONF           # Основной профиль маршрутизации
│   ├── WHITELIST.CONF         # Профиль белого списка РФ
│   ├── BASIC.CONF             # Базовый профиль для подписки
│   ├── EXTENDED.CONF          # Шаблон пользовательских правил (include)
│   └── rules/                 # Сгенерированные списки правил (.list)
├── geoip/                     # Конфигурация и кастомные списки GeoIP
│   ├── config.json            # Правила объединения баз и вычитания списков РКН
│   ├── CUSTOM-LIST-ADD.txt    # Зарубежная инфраструктура Yandex и Apple APNs
│   └── CUSTOM-WHITELIST.txt   # Кастомный белый список подсетей
├── geosite/
│   ├── buildtools/            # Скрипты тестирования, линтинга и дедупликации доменов
│   │   ├── lint_rules.py      # Линтер синтаксиса (по правилам v2fly) и избыточности правил
│   │   ├── test_routing.py    # Симуляция и регрессионное тестирование роутинга
│   │   ├── geoblock_report.py # Сверка сторонних geoblock-списков с профилями (отчёт)
│   │   └── deduplicate.py     # Анализатор пересечений IP и доменов
│   └── data/                  # Текстовые списки доменов по категориям
├── profiles/                  # SSOT JSON-манифесты профилей (DEFAULT, WHITELIST, BASIC)
├── tools/                     # Пакет PinRouting CLI и инструментов автоматизации
│   └── pinrouting/
│       ├── cli/
│       │   ├── build.py       # Сборка конфигураций всех клиентов
│       │   ├── check_dead.py  # Проверка и очистка неживых доменов
│       │   ├── check_iplists.py # Проверка размеров IP-списков при сборке geoip
│       │   ├── lint.py        # Линтинг профилей и правил
│       │   └── test.py        # Модульные тесты и регрессионные тесты роутинга
│       ├── emitters/          # Генераторы форматов HAPP/INCY (json_client.py) и Shadowrocket
│       ├── geosite.py         # Единый разбор строк geosite (как в v2fly)
│       └── models.py          # Модели конфигураций и профилей
├── tests/                     # Модульные тесты (запускаются в make test)
├── Makefile                   # make lint, make test, make build, make check-dead
├── pyproject.toml             # Конфигурация Python проекта и линтера Ruff
├── LICENSE                    # Лицензия MIT
└── README.md                  # Документация проекта
```

---

## 🔗 Источники и благодарности

Проект агрегирует данные, списки и инструменты из следующих открытых источников:

### 🛠️ Инструменты сборки
* [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) — инструмент компиляции бинарных баз `geoip.dat`.
* [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) — компилятор бинарных баз правил `geosite.dat`.

### 🌍 Базы IP-геолокации (GeoIP)
* [@ip-location-db](https://github.com/sapics/ip-location-db) — ежедневные выгрузки сопоставления IP и стран (GeoLite2, DB-IP Lite).
* [Davoyan/ipinfo](https://github.com/Davoyan/ipinfo) — ежедневные списки IP-диапазонов IPinfo Lite для России и Беларуси.
* [Loyalsoldier/geoip (ветка release)](https://github.com/Loyalsoldier/geoip/tree/release) — зеркало базы MaxMind GeoLite2 ASN для фильтрации подсетей по номерам автономных систем (ASN).

### 🛡️ Списки блокировок РКН (для исключения из прямого трафика)
* [Re:filter](https://github.com/1andrevich/Re-filter-lists) — актуальные списки заблокированных ресурсов (ipsum, community).
* [Antifilter.Network](https://antifilter.network) — выгрузка заблокированных IP-адресов.
* [Antifilter Community](https://community.antifilter.download) — общественный список блокировок.

### 🌐 Исключение зарубежных CDN и хостингов
* [PentiumB/CDN-RuleSet](https://github.com/PentiumB/CDN-RuleSet) — сводная база диапазонов глобальных CDN.
* [mansourjabin/cdn-ip-database](https://github.com/mansourjabin/cdn-ip-database) — база IP-адресов сетей доставки контента.

### 📋 Белые списки и правила маршрутизации
* [DigneZzZ/routing](https://github.com/DigneZzZ/routing) — архитектурные подходы к оптимизации мобильного роутинга и концепции сквозного тестирования правил.
* [escapingworm/russia-whitelist](https://github.com/escapingworm/russia-whitelist) — проверенные белые списки подсетей РФ (CIDR); снимок 04.2026 хранится в `geoip/CUSTOM-WHITELIST.txt`.
* [kirilllavrov/RU-domain-list-for-whitelist](https://github.com/kirilllavrov/RU-domain-list-for-whitelist) — списки российских доменов для белого списка.
* [hxehex/russia-mobile-internet-whitelist](https://github.com/hxehex/russia-mobile-internet-whitelist) — белые списки ресурсов мобильного интернета РФ.
* [pincetgore/amnezia-app-ru-list](https://github.com/pincetgore/amnezia-app-ru-list) — структурированные базы доверенных доменов РФ по отраслям.
* [misha-tgshv/shadowrocket-configuration-file](https://github.com/misha-tgshv/shadowrocket-configuration-file) — база сайтов кредитных организаций ЦБ РФ, чекеры доступности и шаблоны конфигураций Shadowrocket.
* [roscomvpn-routing](https://github.com/hydraponique/roscomvpn-routing), [roscomvpn-geoip](https://github.com/hydraponique/roscomvpn-geoip), [roscomvpn-geosite](https://github.com/hydraponique/roscomvpn-geosite) — базовые правила маршрутизации от hydraponique.

---

## 📄 Лицензия

Проект распространяется под открытой лицензией [MIT](LICENSE). Вы можете свободно использовать, модифицировать и распространять его как в личных, так и в коммерческих целях с обязательным сохранением указания авторства.

---

## ☕ Поддержка автора

Если проект оказался вам полезен и помогает удобно маршрутизировать трафик, вы можете поддержать его развитие и поблагодарить автора:

<p align="center">
  <a href="https://yoomoney.ru/to/4100119554027650">
    <img src="https://img.shields.io/badge/Поддержать_проект-ЮMoney-8B3FFD?style=for-the-badge&logo=yoomoney&logoColor=white" alt="Поддержать проект" />
  </a>
</p>
