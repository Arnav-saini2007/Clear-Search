from pydantic import BaseModel, Field
from typing import Optional, List, Literal

class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    query_type: Literal["name", "email", "handle", "phone", "unknown"] = "unknown"
    usernames: List[str] = []
    location: Optional[str] = None
    email: Optional[str] = None

class PlatformResult(BaseModel):
    platform: str
    handle: str
    found: bool
    url: Optional[str] = None
    data: dict = {}
    error: Optional[str] = None   # "rate_limited", "blocked", "timeout"...

class Link(BaseModel):
    label: str
    url: str

class Profile(BaseModel):
    id: str
    name: str
    handle: Optional[str] = None
    email: Optional[str] = None
    phones: List[str] = []
    location: Optional[str] = None
    institution: Optional[str] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None
    links: List[Link] = []
    confidence: int = 0
    matchedFields: List[str] = []

class SearchResponse(BaseModel):
    profiles: List[Profile]
    status: Literal["success", "error"]
    aiSummary: Optional[str] = None
    searchId: str
    searchLinks: List[Link] = []