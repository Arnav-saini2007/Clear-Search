import asyncio
import httpx
import re
from typing import List
from schemas import PlatformResult

def generate_handle_candidates(query: str) -> List[str]:
    candidates = set()
    cleaned = query.strip().lower()
    
    candidates.add(re.sub(r'\s+', '', cleaned))
    candidates.add(re.sub(r'\s+', '.', cleaned))
    candidates.add(re.sub(r'\s+', '_', cleaned))
    candidates.add(re.sub(r'\s+', '-', cleaned))
    
    parts = cleaned.split()
    if len(parts) >= 2:
        candidates.add(parts[0] + parts[1])
        candidates.add(parts[0] + '.' + parts[1])
        candidates.add(parts[0] + '_' + parts[1])
        candidates.add(parts[0][0] + parts[1])
        candidates.add(parts[0][0] + '.' + parts[1])
        candidates.add(parts[0][0] + '_' + parts[1])
    
    return [c for c in candidates if c and len(c) > 2]

async def check_github(client: httpx.AsyncClient, handle: str) -> PlatformResult:
    try:
        res = await client.get(f"https://api.github.com/users/{handle}", timeout=5.0)
        if res.status_code == 200:
            user_data = res.json()
            return PlatformResult(
                platform="GitHub",
                found=True,
                url=f"https://github.com/{handle}",
                data={
                    "name": user_data.get("name"),
                    "bio": user_data.get("bio"),
                    "location": user_data.get("location"),
                    "public_repos": user_data.get("public_repos")
                }
            )
    except Exception:
        pass
    return PlatformResult(platform="GitHub", found=False)

async def check_reddit(client: httpx.AsyncClient, handle: str) -> PlatformResult:
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = await client.get(f"https://www.reddit.com/user/{handle}/about.json", headers=headers, timeout=5.0)
        if res.status_code == 200:
            return PlatformResult(
                platform="Reddit",
                found=True,
                url=f"https://reddit.com/user/{handle}"
            )
    except Exception:
        pass
    return PlatformResult(platform="Reddit", found=False)

async def run_osint_probes(
    handles: List[str], 
    query: str = "", 
    query_type: str = "handle"
) -> List[PlatformResult]:
    target_handles = set()
    
    for handle in handles:
        clean_handle = handle.strip().lstrip("@")
        if clean_handle:
            target_handles.add(clean_handle)
    
    if (not handles or query_type == "name") and query:
        for candidate in generate_handle_candidates(query):
            target_handles.add(candidate)
    
    async with httpx.AsyncClient() as client:
        tasks = []
        for handle in target_handles:
            tasks.append(check_github(client, handle))
            tasks.append(check_reddit(client, handle))
        
        results = await asyncio.gather(*tasks)
        return list(results)