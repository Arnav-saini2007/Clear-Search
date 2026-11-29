import os
import re
import uuid
from collections import defaultdict
from difflib import SequenceMatcher
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from schemas import SearchRequest, SearchResponse, Profile, Link
from scrapers import run_osint_probes, normalize_handle, API_PLATFORMS
from phone import analyze_phone, phones_in_text
from web_search import search_linkedin, manual_search_links, linkedin_slug, title_name

load_dotenv()
app = FastAPI(title="Clear Search Engine")
app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"], allow_headers=["*"])

PROVIDER_NAMES = {"linkedin": "LinkedIn", "twitter": "Twitter/X", "github": "GitHub", "youtube": "YouTube", "instagram": "Instagram", "facebook": "Facebook"}
MAX_LINKS = 30  # cap links per profile (Sherlock can return a lot)
DEFAULT_PHONE_REGION = os.getenv("DEFAULT_PHONE_REGION", "IN")  # used when number has no +country code

def sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio() if a and b else 0.0

def loc_match(a: str, b: str) -> bool:
    """True if two free-text locations share a word, e.g. 'Chennai' and 'Chennai, India'."""
    ta, tb = set(re.findall(r"[a-z]{3,}", a.lower())), set(re.findall(r"[a-z]{3,}", b.lower()))
    return bool(ta & tb)

def safe_url(raw: str | None) -> str | None:
    """Profile fields are user-controlled; only allow plain web links."""
    if not raw:
        return None
    raw = raw.strip()
    if not re.match(r"^https?://", raw, re.I):
        if re.match(r"^[a-z][a-z0-9+.-]*:", raw, re.I):   # javascript:, data:, mailto: ...
            return None
        raw = "https://" + raw
    return raw

def build_profiles(results, req: SearchRequest):
    explicit = {h for raw in req.usernames if (h := normalize_handle(raw))}
    if req.query_type == "handle" and (h := normalize_handle(req.query)):
        explicit.add(h)

    by_handle = defaultdict(list)
    for r in results:
        if r.found:
            by_handle[r.handle].append(r)

    profiles = []
    for handle, hits in by_handle.items():
        gh = next((h.data for h in hits if h.platform == "GitHub"), {})
        matched, score = [], 60 if handle in explicit else 15
        if handle in explicit:
            matched.append("User-supplied handle")

        # Sherlock hits: weak evidence (a username existing proves little)
        sherlock_hits = [h for h in hits if h.platform not in API_PLATFORMS]
        if sherlock_hits:
            score += min(3 * len(sherlock_hits), 15)
            matched.append(f"Username exists on {len(sherlock_hits)} other sites (unverified)")

        if req.query_type == "name" and gh.get("name"):
            s = sim(req.query, gh["name"])
            if s > 0.8:
                score += 40; matched.append("Name")
        if req.location and gh.get("location") and loc_match(req.location, gh["location"]):
            score += 15; matched.append("Location")
        if req.email and gh.get("email") and req.email.strip().lower() == gh["email"].strip().lower():
            score += 40; matched.append("Email")

        # Count only the dedicated API platforms, so Sherlock isn't double-rewarded
        api_platforms = {h.platform for h in hits if h.platform in API_PLATFORMS}
        if len(api_platforms) > 1:
            score += 5; matched.append("Handle on multiple platforms")

        # Phones: only numbers the person published themselves in their bio
        phones = phones_in_text(gh.get("bio"), DEFAULT_PHONE_REGION)
        if phones:
            matched.append("Phone number published in bio")

        # Accounts the person chose to list on their own GitHub profile
        extra_links = []
        for acc in gh.get("socials") or []:
            if (u := safe_url(acc.get("url"))):
                extra_links.append(Link(label=f"{PROVIDER_NAMES.get((acc.get('provider') or '').lower(), (acc.get('provider') or 'link').title())} (listed on GitHub)", url=u))
        if (blog := safe_url(gh.get("blog"))):
            extra_links.append(Link(label="Website (listed on GitHub)", url=blog))
        if extra_links:
            matched.append(f"{len(extra_links)} account(s) listed on their own profile")

        # Drop weak guesses: a guessed handle with no corroborating evidence
        if handle not in explicit and score < 50:
            continue

        profiles.append(Profile(
            id=str(uuid.uuid4()), name=gh.get("name") or handle, handle=handle,
            email=gh.get("email"),
            location=gh.get("location"), institution=gh.get("company"),
            bio=gh.get("bio"), avatar=gh.get("avatar_url"),
            phones=phones,
            links=(extra_links + [Link(label=h.platform, url=h.url) for h in hits if h.url])[:MAX_LINKS],
            confidence=min(score, 95), matchedFields=matched))
    return sorted(profiles, key=lambda p: -p.confidence)

def merge_linkedin(profiles, hits, req: SearchRequest):
    """Fold LinkedIn search hits into the profile list.

    A LinkedIn URL the person listed on their own GitHub is real evidence: if the search
    engine returns the same page, that profile gets a strong boost. Other hits become
    separate low-confidence candidates.
    """
    listed = {}
    for p in profiles:
        for l in p.links:
            if (slug := linkedin_slug(l.url)):
                listed[slug] = p

    extra = []
    for h in hits:
        name = title_name(h["title"])
        if sim(req.query, name) <= 0.8:
            continue
        if h["slug"] in listed:
            p = listed[h["slug"]]
            p.confidence = min(p.confidence + 25, 95)
            p.matchedFields.append("LinkedIn listed on their GitHub matches search result")
            continue
        score, matched = 35, ["Name in LinkedIn search result"]
        if req.location and loc_match(req.location, h["title"] + " " + h["snippet"]):
            score += 15; matched.append("Location")
        extra.append(Profile(
            id=str(uuid.uuid4()), name=name, bio=h["snippet"] or None,
            links=[Link(label="LinkedIn (from web search)", url=h["url"])],
            confidence=score, matchedFields=matched))
    return sorted(profiles + extra, key=lambda p: -p.confidence)

def build_phone_profile(req: SearchRequest):
    """Phone search: validate and describe the number. No lookups against any database."""
    info = analyze_phone(req.query, DEFAULT_PHONE_REGION)
    if not info:
        return None
    details = [f"Line type: {info['type']}"]
    if info["carrier"]:
        details.append(f"Original carrier: {info['carrier']}")
    return Profile(
        id=str(uuid.uuid4()), name=info["e164"], location=info["region"] or None,
        bio=" · ".join(details), phones=[info["e164"]],
        confidence=100, matchedFields=["Valid number format"])

@app.get("/")
def health():
    return {"status": "ok", "service": "Clear Search Engine", "docs": "/docs"}

@app.post("/api/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    if req.query_type == "phone":
        p = build_phone_profile(req)
        return SearchResponse(
            profiles=[p] if p else [], status="success", searchId=str(uuid.uuid4()),
            aiSummary=("Number is valid. This describes the number itself, not who owns it."
                       if p else "That doesn't look like a valid phone number. Try including the country code (+91...)."))

    results = await run_osint_probes(req.usernames, req.query, req.query_type)
    profiles = build_profiles(results, req)
    errors = {r.error for r in results if r.error}

    search_links = []
    if req.query_type == "name":
        async with httpx.AsyncClient(follow_redirects=True) as client:
            hits, li_error = await search_linkedin(client, req.query, req.location)
        if li_error:
            errors.add(li_error)
        profiles = merge_linkedin(profiles, hits, req)
        search_links = manual_search_links(req.query, req.location)
    note = f" Some lookups failed ({', '.join(sorted(errors))})." if errors else ""
    return SearchResponse(
        profiles=profiles, status="success", searchId=str(uuid.uuid4()),
        aiSummary=(f"Found {len(profiles)} candidate profile(s). Matches are unverified." if profiles
                   else "No confident matches found.") + note,
        searchLinks=search_links)