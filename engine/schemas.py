from pydantic import BaseModel
from typing import Optional, List

class SearchRequest(BaseModel):
    query: str
    query_type: str  # "name", "email", or "handle"
    usernames: Optional[List[str]] = []
    location: Optional[str] = None
    email: Optional[str] = None

class PlatformResult(BaseModel):
    platform: str
    found: bool
    url: Optional[str] = None
    data: Optional[dict] = None

class SearchResponse(BaseModel):
    query: str
    results: List[PlatformResult]
    summary: Optional[str] = None   