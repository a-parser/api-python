# a-parser (Python)

Official **Python** client (both synchronous `AParser` and asynchronous `AsyncAParser`, zero third-party dependencies) for **[A-Parser](https://a-parser.com/en/)** — a self-hosted, multi-threaded data extraction engine featuring **110+ built-in scrapers** across search engines, marketplaces, SEO analytics, DNS/WHOIS, and custom JS/TS modules.

Built for Python data engineering, SEO automation, price intelligence, ML/LLM dataset collection, and ETL pipelines (`Python >= 3.9`, full PEP 561 type annotations).

## Installation

```bash
pip install a-parser
```

## Quick Start

### Synchronous

```python
from a_parser import AParser

ap = AParser("http://127.0.0.1:9091", "YOUR_PASSWORD", auth_mode="bearer", raise_on_error=True)

# Check server health & runtime stats
print(ap.server.info()["data"])

# Run a single live query
res = ap.requests.run("SE::Google", "python data pipelines", preset="default")
print(res["data"]["resultString"])
```

### Asynchronous (`asyncio`)

```python
import asyncio
from a_parser import AsyncAParser

async def collect():
    ap = AsyncAParser("http://127.0.0.1:9091", "YOUR_PASSWORD", auth_mode="bearer", raise_on_error=True)
    task = await ap.tasks.create(
        parsers=[{"parser": "SE::Google", "preset": "default"}],
        queries=["python", "data science", "a-parser"],
        resultsFileName="keywords.txt",
    )
    task_id = task["data"]["taskId"]
    await ap.wait_for_task(task_id)
    preview = await ap.tasks.get_results(task_id, max_lines=100)
    print(preview["data"]["preview"])

asyncio.run(collect())
```

## Full Coverage of API v2 (56 Methods in 11 Domains)

- `ap.server`: `ping`, `info`, `update`, `restart`
- `ap.config`: `get`, `update`, `update_advanced`
- `ap.requests`: `run`, `batch`
- `ap.parser_test`: `start`, `get_state`, `stop`
- `ap.templates`: `test`, `get_tools`, `set_tools`
- `ap.tasks`: `list`, `create`, `get`, `get_batch`, `get_config`, `update`, `control`, `move`, `clear_completed`, `get_results`, `get_results_link`, `delete_results`, `list_logged`, `get_logs` (+ `ap.wait_for_task(task_id)`)
- `ap.parsers`: `list`, `get_info`, `get_accounts`, `list_files`, `read_file`, `write_file`, `create`, `delete`
- `ap.presets`: `list`, `get`, `set`, `delete`, `rename`, `set_category`
- `ap.proxies`: `list`, `list_checkers`, `set_checker_enabled`, `restart_checker`, `set_checker_preset`, `delete_checker_preset`
- `ap.scheduler`: `list`, `upsert`, `set_active`, `delete`
- `ap.files`: `list`, `write_query`, `read_result`
- Generic call: `ap.call("domain.verb", data)`

## Proxy Management & Proxy Plans

A-Parser ships with a native multi-threaded **Proxy Checker** (HTTP/HTTPS/SOCKS4/SOCKS5) that continuously verifies proxy sources and rotates live pools for your scraping tasks (`ap.proxies.list()`, `ap.proxies.list_checkers()` — [Proxy Checker Guide](https://a-parser.com/docs/en/guides/proxy-checkers)).

Need reliable proxies out of the box?
- **[Premium Residential Proxies](https://a-parser.com/en/pages/proxy/)** — 10M+ residential IPs worldwide, from **$0.9/GB** (1 GB trial).
- **[Unlimited Proxies](https://a-parser.com/en/pages/proxy-unlimited/)** — unlimited bandwidth plans starting at **$10/week**.
- **[Premium Mix Proxies](https://a-parser.com/en/pages/proxy-premium-mix/)** — high-volume mixed pools from **$0.3/GB** (free trial).

## About A-Parser & Editions

The `a-parser` Python library is MIT-licensed. The A-Parser scraping server is commercial self-hosted software with one-time licensing (no per-query billing):

- **Lite ($179):** Google & Yandex scrapers, 3 months of updates, 2-week bonus proxies (20 threads).
- **Pro ($299):** Full catalog of [110+ scrapers](https://a-parser.com/en/parsers/), custom JS/TS scrapers, 6 months of updates, 1-month bonus proxies (50 threads).
- **Enterprise ($479):** Required for **HTTP API v2**, **MCP server**, multi-core task processing, and Redis API.

Full details & purchase: **[https://a-parser.com/en/pages/buy/](https://a-parser.com/en/pages/buy/)** · License comparison: **[https://a-parser.com/docs/en/a-parser/license](https://a-parser.com/docs/en/a-parser/license)**

## Documentation

- English Website: https://a-parser.com/en/
- API v2 Overview: https://a-parser.com/docs/en/api/overview
- API v2 Methods: https://a-parser.com/docs/en/api/methods

## License

MIT
