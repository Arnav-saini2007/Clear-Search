import asyncio, os, re
from typing import List
import httpx
from schemas import PlatformResult

HANDLE_RE = re.compile(r"^[A-Za-z0-9_.-]{3,39}$")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com|reddit\.com/(?:user|u)|twitter\.com|x\.com)/@?([^/?#\s]+)", re.I)
UA = "ClearSearch/1.0 (open-source OSINT research tool)"
MAX_CANDIDATES = 8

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

async def check_github(client, handle) -> PlatformResult:
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        r = await client.get(f"https://api.github.com/users/{handle}", headers=headers, timeout=8)
        if r.status_code == 200:
            d = r.json()
            return PlatformResult(platform="GitHub", handle=handle, found=True,
                url=d.get("html_url"), data={k: d.get(k) for k in
                ("name", "bio", "location", "avatar_url", "company", "public_repos")})
        if r.status_code in (403, 429):
            return PlatformResult(platform="GitHub", handle=handle, found=False, error="rate_limited")
        return PlatformResult(platform="GitHub", handle=handle, found=False)
    except httpx.HTTPError as e:
        return PlatformResult(platform="GitHub", handle=handle, found=False, error=type(e).__name__)

async def check_reddit(client, handle) -> PlatformResult:
    try:
        r = await client.get(f"https://www.reddit.com/user/{handle}/about.json",
                             headers={"User-Agent": UA}, timeout=8)
        if r.status_code == 200:
            return PlatformResult(platform="Reddit", handle=handle, found=True,
                                  url=f"https://www.reddit.com/user/{handle}")
        if r.status_code in (403, 429):
            return PlatformResult(platform="Reddit", handle=handle, found=False, error="blocked")
        return PlatformResult(platform="Reddit", handle=handle, found=False)
    except httpx.HTTPError as e:
        return PlatformResult(platform="Reddit", handle=handle, found=False, error=type(e).__name__)

API_PLATFORMS = {"GitHub", "Reddit"}   # already checked by the dedicated checkers
MAX_SHERLOCK_HANDLES = 3               # each handle = ~400 requests

async def run_osint_probes(handles: List[str], query: str = "", query_type: str = "handle"):
    # Handles the user actually supplied (safe for Sherlock)
    explicit = {h for raw in handles if (h := normalize_handle(raw))}
    if query_type == "handle" and (h := normalize_handle(query)):
        explicit.add(h)

    # Handles we made up from a name (API checks only, never Sherlock)
    guessed = set()
    if query_type == "name":
        guessed.update(generate_handle_candidates(query))
    guessed -= explicit

    sem = asyncio.Semaphore(5)
    async def guarded(fn, client, h):
        async with sem:
            return await fn(client, h)

    async with httpx.AsyncClient(follow_redirects=True) as client:
        api_tasks = [guarded(fn, client, h)
                     for h in explicit | guessed
                     for fn in (check_github, check_reddit)]
        api_results = list(await asyncio.gather(*api_tasks))

    sherlock_results = []
    if explicit:
        sherlock_results = await run_sherlock(sorted(explicit)[:MAX_SHERLOCK_HANDLES])
        # GitHub/Reddit were already checked more thoroughly above
        sherlock_results = [r for r in sherlock_results if r.platform not in API_PLATFORMS]

    return api_results + sherlock_results