from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from schemas import SearchRequest, SearchResponse, PlatformResult
from scrapers import run_osint_probes
from typing import List, Optional
import uuid

app = FastAPI(title="Clear Search Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def platform_results_to_profiles(results: List[PlatformResult], query: str) -> List[dict]:
    platform_data = {}
    for result in results:
        if result.found and result.data:
            platform_data[result.platform.lower()] = result.data
    
    profile = {
        "id": str(uuid.uuid4()),
        "name": platform_data.get("github", {}).get("name") or query.title(),
        "handle": None,
        "email": None,
        "location": platform_data.get("github", {}).get("location"),
        "institution": None,
        "bio": platform_data.get("github", {}).get("bio"),
        "avatar": None,
        "links": [],
        "confidence": 0,
        "matchedFields": []
    }
    
    found_results = [r for r in results if r.found]
    if not found_results:
        return []
    
    unique_platforms = set(r.platform for r in found_results)
    profile["confidence"] = min(50 + len(unique_platforms) * 20, 95)
    profile["matchedFields"] = sorted(unique_platforms)
    
    seen_platforms = set()
    for result in found_results:
        if result.url and result.platform not in seen_platforms:
            seen_platforms.add(result.platform)
            profile["links"].append({"label": result.platform, "url": result.url})
            if not profile["handle"] and result.platform == "GitHub":
                profile["handle"] = result.url.split("/")[-1]
    
    return [profile]

@app.post("/api/search")
async def search(req: SearchRequest):
    target_handles = set(req.usernames)
    if req.query_type in ["handle", "name"]:
        target_handles.add(req.query)
        
    probes_data = await run_osint_probes(
        list(target_handles), 
        query=req.query, 
        query_type=req.query_type
    )
    
    profiles = platform_results_to_profiles(probes_data, req.query)
    
    return {
        "profiles": profiles,
        "status": "success" if profiles else "error",
        "aiSummary": f"Found {len(profiles)} profile{'s' if len(profiles) != 1 else ''}" if profiles else "No profiles found for the given query.",
        "searchId": str(uuid.uuid4())
    }