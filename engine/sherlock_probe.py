import asyncio, json, re
from pathlib import Path
from typing import List
import httpx
from schemas import PlatformResult

DATA_URL = ("https://raw.githubusercontent.com/sherlock-project/sherlock/master/"
            "sherlock_project/resources/data.json")
CACHE = Path(__file__).parent / "sherlock_data.json"
UA = "Mozilla/5.0 (compatible; ClearSearch/1.0)"

async def load_sites(client: httpx.AsyncClient) -> dict:
    if CACHE.exists():
        return json.loads(CACHE.read_text())
    r = await client.get(DATA_URL, timeout=20)
    r.raise_for_status()
    CACHE.write_text(r.text)
    return r.json()

async def check_site(client, name: str, site: dict, handle: str):
    if site.get("isNSFW"):
        return None
    if (rx := site.get("regexCheck")) and not re.match(rx, handle):
        return None
    url = site["url"].format(handle)
    probe = site.get("urlProbe", site["url"]).format(handle)
    etype = site.get("errorType")
    headers = {"User-Agent": UA, **site.get("headers", {})}
    try:
        r = await client.get(probe, headers=headers, timeout=8,
                             follow_redirects=(etype != "response_url"))
    except httpx.HTTPError:
        return None
    if etype == "status_code":
        found = 200 <= r.status_code < 300
    elif etype == "message":
        errs = site.get("errorMsg", [])
        errs = [errs] if isinstance(errs, str) else errs
        found = r.status_code < 400 and not any(e in r.text for e in errs)
    elif etype == "response_url":
        found = 200 <= r.status_code < 300
    else:
        return None
    return PlatformResult(platform=name, handle=handle, found=True, url=url) if found else None

async def run_sherlock(handles: List[str]) -> List[PlatformResult]:
    sem = asyncio.Semaphore(20)
    async with httpx.AsyncClient() as client:
        sites = await load_sites(client)
        sites.pop("$schema", None)

        async def guarded(n, s, h):
            async with sem:
                return await check_site(client, n, s, h)

        out = await asyncio.gather(*[guarded(n, s, h) for h in handles for n, s in sites.items()])
    return [r for r in out if r]