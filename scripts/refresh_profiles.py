"""Build data/profiles.json: company description, website and investor relations link.

Usage: python scripts/refresh_profiles.py
Descriptions come from Wikipedia (CC BY-SA, credit and link required), websites from Wikidata (CC0), and the
investor link from the company's own homepage. Anything not found this time keeps its previous value.
"""

from __future__ import annotations

import html
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.metrics import _first_sentence
from core.stocks import symbol_for_yahoo
from scripts.refresh_sp500 import WIKI_URL

OUT = ROOT / "data" / "profiles.json"
AGENT = {"User-Agent": "education-data-research/1.0"}
LINK = re.compile(r"<a\b[^>]*?href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
INVESTOR_TEXT = re.compile(r"(investors?|investor relations|for investors|investor cent(er|re))", re.I)


def fetch(url: str, limit: int = 3_000_000) -> tuple[str, str]:
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=8) as response:
        return response.geturl(), response.read(limit).decode("utf-8", "ignore")


def api(host: str, **params) -> dict:
    query = urllib.parse.urlencode({"format": "json", "formatversion": 2, **params})
    for attempt in range(4):
        time.sleep(2)  # Wikipedia answers 429 to quick bursts
        try:
            return json.loads(fetch(f"https://{host}/w/api.php?{query}", -1)[1])
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise
            time.sleep(min(int(exc.headers.get("Retry-After") or 30), 90))


def articles() -> dict[str, str]:
    """{symbol: Wikipedia article title} from the S&P 500 list."""
    table = pd.read_html(WIKI_URL, storage_options=AGENT, extract_links="body")[0]
    return {
        symbol_for_yahoo(symbol[0].strip()): urllib.parse.unquote(name[1].split("/wiki/")[1]).replace("_", " ")
        for symbol, name in zip(table["Symbol"], table["Security"]) if name[1] and "/wiki/" in name[1]
    }


def clean(text: str) -> str:
    """Drop the brackets left over from pronunciations, such as "Fiserv, Inc. ( fy-SURV) is"."""
    return re.sub(r"\s*\((?:[\s;,][^)]*)?\)", "", text)


def english(claim: dict) -> bool:
    languages = claim.get("qualifiers", {}).get("P407", [])
    return any(q.get("datavalue", {}).get("value", {}).get("id") == "Q1860" for q in languages)


def wikipedia(titles: list[str]) -> dict[str, dict]:
    """{requested title: {about, source, item}} for up to 20 titles."""
    query = api(
        "en.wikipedia.org", action="query", prop="extracts|pageprops", exintro=1, explaintext=1, exlimit=20,
        ppprop="wikibase_item", redirects=1, titles="|".join(titles),
    )["query"]
    moved = {step["from"]: step["to"] for key in ("normalized", "redirects") for step in query.get(key, [])}
    pages = {page["title"]: page for page in query["pages"] if page.get("extract")}
    found = {}
    for title in titles:
        final = title
        while final in moved:
            final = moved[final]
        if final in pages:
            found[title] = {
                "about": _first_sentence(clean(pages[final]["extract"]), 320),
                "source": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(final.replace(" ", "_")),
                "item": pages[final].get("pageprops", {}).get("wikibase_item", ""),
            }
    return found


def websites(items: list[str]) -> dict[str, str]:
    entities = api("www.wikidata.org", action="wbgetentities", props="claims", ids="|".join(items))["entities"]
    found = {}
    for item, entity in entities.items():
        claims = [
            c for c in entity.get("claims", {}).get("P856", []) if c["rank"] != "deprecated" and "datavalue" in c["mainsnak"]
        ]
        claims.sort(key=lambda c: (c["rank"] != "preferred", not english(c), len(c["mainsnak"]["datavalue"]["value"])))
        if claims:
            found[item] = claims[0]["mainsnak"]["datavalue"]["value"]
    return found


def investor_link(page_url: str, page: str) -> str | None:
    """A link called "Investors", or else the front page of a linked ir./investor. site."""
    host_match = None
    for href, label in LINK.findall(page):
        url = urllib.parse.urljoin(page_url, html.unescape(href).strip())
        if not url.startswith("http"):
            continue
        if INVESTOR_TEXT.fullmatch(" ".join(html.unescape(re.sub(r"<[^>]+>", " ", label)).split())):
            return url.split("?_gl=")[0]  # drop tracking codes
        host = urllib.parse.urlsplit(url).hostname or ""
        if re.match(r"(ir|investors?)\.", host):
            host_match = host_match or f"https://{host}/"
    return host_match


def opens(url: str) -> bool:
    try:
        fetch(url, 1000)
        return True
    except urllib.error.HTTPError as exc:
        return exc.code in (401, 403, 406, 429)  # the page is there but refuses scripts; people can open it
    except Exception:
        return False


def resolves(host: str) -> bool:
    try:
        return bool(socket.getaddrinfo(host, 443))
    except OSError:
        return False


def find_investor_page(website: str) -> str | None:
    """The homepage's own investor link, or an investor site on the company's own domain."""
    try:
        link = investor_link(*fetch(website))
        if link and opens(link):
            return link
    except Exception:
        pass  # many homepages refuse scripts, so try the usual investor addresses next
    domain = (urllib.parse.urlsplit(website).hostname or "").removeprefix("www.")
    if resolves(f"no-such-site-7f3k.{domain}"):
        return None  # this domain answers to any name, so a hit would prove nothing
    return next((
        f"https://{name}.{domain}/" for name in ("investor", "investors", "ir")
        if resolves(f"{name}.{domain}") and opens(f"https://{name}.{domain}/")
    ), None)


def batches(values: list, size: int) -> list[list]:
    return [values[i:i + size] for i in range(0, len(values), size)]


def main() -> int:
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    titles = articles()
    pages: dict[str, dict] = {}
    for group in batches(sorted(set(titles.values())), 20):
        pages.update(wikipedia(group))
    sites: dict[str, str] = {}
    for group in batches(sorted({page["item"] for page in pages.values() if page["item"]}), 50):
        sites.update(websites(group))
    print(len(pages), "descriptions,", len(sites), "websites. Looking for investor pages", flush=True)
    with ThreadPoolExecutor(32) as pool:
        unique = sorted(set(sites.values()))
        investors = dict(zip(unique, pool.map(find_investor_page, unique)))
    profiles = {}
    for symbol, title in titles.items():
        page = pages.get(title, {})
        website = sites.get(page.get("item", ""))
        new = {"about": page.get("about"), "source": page.get("source"), "website": website, "investors": investors.get(website)}
        profiles[symbol] = {**old.get(symbol, {}), **{key: value for key, value in new.items() if value}}
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(profiles, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, OUT)
    print(len(profiles), "companies;", {k: sum(k in p for p in profiles.values()) for k in ("about", "website", "investors")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
