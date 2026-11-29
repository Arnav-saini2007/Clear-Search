import asyncio, os, re
from typing import List
import httpx
from schemas import PlatformResult
from sherlock_probe import run_sherlock

HANDLE_RE = re.compile(r"^[A-Za-z0-9_.-]{3,39}$")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com|reddit\.com/(?:user|u)|twitter\.com|x\.com)/@?([^/?#\s]+)", re.I)
UA = "ClearSearch/1.0 (open-source OSINT research tool)"
MAX_CANDIDATES = 8
MAX_NAME_RESULTS = 5   # GitHub profiles fetched per name search

def normalize_handle(raw: str) -> str | None:
    raw = raw.strip()
    m = URL_RE.search(raw)
    handle = (m.group(1) if m else raw).lstrip("@")
    return handle if HANDLE_RE.match(handle) else None

def generate_handle_candidates(query: str) -> List[str]:
    parts = re.findall(r"[a-z0-9]+", query.lower())
    if not parts:
        return []
    out = []
    if len(parts) >= 2:
        f, l = parts[0], parts[-1]
        out += [f + l, f"{f}.{l}", f"{f}_{l}", f"{f}-{l}", f[0] + l, l + f]
    else:
        out.append(parts[0])
    seen, uniq = set(), []
    for c in out:
        if len(c) >= 3 and c not in seen:
            seen.add(c); uniq.append(c)
    return uniq[:MAX_CANDIDATES]

def _gh_headers() -> dict:
    h = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token := os.getenv("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {token}"
    return h

async def check_github(client, handle) -> PlatformResult:
    headers = _gh_headers()
    try:
        r = await client.get(f"https://api.github.com/users/{handle}", headers=headers, timeout=8)
        if r.status_code == 200:
            d = r.json()
            data = {k: d.get(k) for k in
                    ("name", "bio", "location", "avatar_url", "company", "public_repos",
                     "email", "blog", "twitter_username")}
            # Accounts the person chose to list on their own profile (LinkedIn etc.)
            data["socials"] = []
            try:
                sr = await client.get(f"https://api.github.com/users/{handle}/social_accounts",
                                      headers=headers, timeout=8)
                if sr.status_code == 200:
                    data["socials"] = [{"provider": a.get("provider"), "url": a.get("url")} for a in sr.json()]
            except httpx.HTTPError:
                pass
            return PlatformResult(platform="GitHub", handle=handle, found=True,
                                  url=d.get("html_url"), data=data)
        if r.status_code in (403, 429):
            return PlatformResult(platform="GitHub", handle=handle, found=False, error="rate_limited")
        return PlatformResult(platform="GitHub", handle=handle, found=False)
    except httpx.HTTPError as e:
        return PlatformResult(platform="GitHub", handle=handle, found=False, error=type(e).__name__)

async def search_github_users(client, name: str, limit: int = MAX_NAME_RESULTS) -> List[PlatformResult]:
    """Find GitHub accounts whose display name matches, whatever their handle is."""
    try:
        r = await client.get("https://api.github.com/search/users",
                             params={"q": f"{name} in:fullname", "per_page": limit},
                             headers=_gh_headers(), timeout=10)
    except httpx.HTTPError as e:
        return [PlatformResult(platform="GitHub", handle="", found=False, error=type(e).__name__)]
    if r.status_code in (403, 429):
        return [PlatformResult(platform="GitHub", handle="", found=False, error="rate_limited")]
    if r.status_code != 200:
        return []
    logins = [i["login"] for i in r.json().get("items", [])][:limit]
    return list(await asyncio.gather(*[check_github(client, l) for l in logins]))

API_PLATFORMS = {"GitHub"}   # checked by the dedicated API checker
MAX_SHERLOCK_HANDLES = 3     # each handle = ~400 requests

async def run_osint_probes(handles: List[str], query: str = "", query_type: str = "handle"):
    # Handles the user actually supplied (safe for Sherlock)
    explicit = {h for raw in handles if (h := normalize_handle(raw))}
    if query_type == "handle" and (h := normalize_handle(query)):
        explicit.add(h)

    sem = asyncio.Semaphore(5)
    async def guarded(fn, client, h):
        async with sem:
            return await fn(client, h)

    async with httpx.AsyncClient(follow_redirects=True) as client:
        # Name searches: look people up by display name on GitHub (handle-independent)
        name_results, guessed = [], set()
        if query_type == "name":
            name_results = await search_github_users(client, query)
            if not any(r.found for r in name_results):
                # Fallback only: made-up handles cost API quota and rarely hit
                guessed = set(generate_handle_candidates(query)) - explicit

        api_tasks = [guarded(fn, client, h)
                     for h in explicit | guessed
                     for fn in (check_github,)]
        api_results = list(await asyncio.gather(*api_tasks)) + name_results

    # Same account can arrive twice (explicit + name search): keep one, prefer found
    best = {}
    for r in api_results:
        key = (r.platform, r.handle)
        if key not in best or (r.found and not best[key].found):
            best[key] = r
    api_results = list(best.values())

    sherlock_results = []
    if explicit:
        sherlock_results = await run_sherlock(sorted(explicit)[:MAX_SHERLOCK_HANDLES])
        # GitHub was already checked more thoroughly above
        sherlock_results = [r for r in sherlock_results if r.platform not in API_PLATFORMS]

    return api_results + sherlock_results