import os
import re
from typing import List, Optional, Tuple
from urllib.parse import quote_plus, unquote

import httpx

from schemas import Link

LINKEDIN_RE = re.compile(r"^https?://(?:[a-z]{2,3}\.)?linkedin\.com/in/([^/?#]+)", re.I)
UA = "ClearSearch/1.0 (open-source OSINT research tool)"


def linkedin_slug(url: Optional[str]) -> Optional[str]:
    """'https://in.linkedin.com/in/Arnav-Saini-123/' -> 'arnav-saini-123'."""
    m = LINKEDIN_RE.match((url or "").strip())
    return unquote(m.group(1)).lower().rstrip("/") if m else None


def title_name(title: str) -> str:
    """LinkedIn result titles look like 'Arnav Saini - Engineer - Acme | LinkedIn'."""
    return re.split(r"\s[-–—|·]\s", title or "")[0].strip()


# (provider name, env var holding its key), in order of preference
PROVIDERS = [("serper", "SERPER_API_KEY"), ("tavily", "TAVILY_API_KEY"), ("brave", "BRAVE_API_KEY")]


def pick_provider() -> Tuple[Optional[str], Optional[str]]:
    """Use whichever search key is set. SEARCH_PROVIDER=serper|tavily|brave forces one."""
    forced = (os.getenv("SEARCH_PROVIDER") or "").strip().lower()
    for name, env in PROVIDERS:
        if os.getenv(env) and (not forced or forced == name):
            return name, os.getenv(env)
    return None, None


async def _query(client: httpx.AsyncClient, provider: str, key: str, name: str,
                 location: Optional[str]) -> Tuple[Optional[httpx.Response], List[dict]]:
    """Run one search. Returns (response, results) where results are {url, title, snippet}."""
    loc = (" " + location) if location else ""
    if provider == "serper":
        r = await client.post("https://google.serper.dev/search",
                              json={"q": 'site:linkedin.com/in "' + name + '"' + loc, "num": 10},
                              headers={"X-API-KEY": key}, timeout=10)
        key_of = ("link", "snippet")
        items = r.json().get("organic", []) if r.status_code == 200 else []
    elif provider == "tavily":
        r = await client.post("https://api.tavily.com/search",
                              json={"query": name + loc + " LinkedIn", "include_domains": ["linkedin.com"],
                                    "max_results": 10},
                              headers={"Authorization": "Bearer " + key}, timeout=15)
        key_of = ("url", "content")
        items = r.json().get("results", []) if r.status_code == 200 else []
    else:  # brave
        r = await client.get("https://api.search.brave.com/res/v1/web/search",
                             params={"q": 'site:linkedin.com/in "' + name + '"' + loc, "count": 10},
                             headers={"Accept": "application/json", "X-Subscription-Token": key}, timeout=10)
        key_of = ("url", "description")
        items = (r.json().get("web") or {}).get("results", []) if r.status_code == 200 else []
    return r, [{"url": i.get(key_of[0], ""), "title": i.get("title", ""), "snippet": i.get(key_of[1], "")}
               for i in items]


async def search_linkedin(client: httpx.AsyncClient, name: str, location: Optional[str] = None,
                          limit: int = 5) -> Tuple[List[dict], Optional[str]]:
    """Ask a web search engine for public LinkedIn profile pages. Never contacts linkedin.com.

    Returns (hits, error_code). With no search key set this quietly returns nothing.
    """
    provider, key = pick_provider()
    if not provider:
        return [], None
    try:
        r, results = await _query(client, provider, key, name, location)
    except httpx.HTTPError as e:
        return [], "search_" + type(e).__name__
    if r.status_code == 429:
        return [], "search_rate_limited"
    if r.status_code != 200:
        return [], "search_http_" + str(r.status_code)

    hits = []
    for it in results:
        slug = linkedin_slug(it["url"])
        if slug:
            hits.append({"slug": slug, **it})
    return hits[:limit], None


def _google(site: str, name: str, extra: Optional[str] = None) -> str:
    query = "site:" + site + ' "' + name + '"' + ((" " + extra) if extra else "")
    return "https://www.google.com/search?q=" + quote_plus(query)


def manual_search_links(name: str, location: Optional[str] = None) -> List[Link]:
    """Links the user opens in their own browser. For sites with no usable free API."""
    return [
        Link(label="LinkedIn people search", url="https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(name)),
        Link(label="LinkedIn via Google", url=_google("linkedin.com/in", name, location)),
        Link(label="Reddit search", url="https://www.reddit.com/search/?q=" + quote_plus(name)),
        Link(label="Reddit users via Google", url=_google("reddit.com/user", name)),
        Link(label="Instagram via Google", url=_google("instagram.com", name, location)),
        Link(label="Facebook people search", url="https://www.facebook.com/search/people/?q=" + quote_plus(name)),
    ]