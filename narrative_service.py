"""Cultural Storytelling & AI Mini-Tour Planner Service.

Supports:
1. Regional verified guide assignment (Odisha -> Satya, Hyderabad -> Zubair,
   Andhra -> Mujeeb, else Vighnesh or random available guide).
2. Optional live Gemini API integration (via GEMINI_API_KEY in .env ONLY).
3. Safe HTML sanitization to prevent XSS before returning generated HTML.
4. Built-in offline cultural storytelling itinerary generator with real
   waypoints so the platform works cleanly even without an external API key.
"""

from __future__ import annotations

import html
import os
import random
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

# Curated city coordinates for offline interactive map plotting
CITY_COORDS: Dict[str, Tuple[float, float]] = {
    "hyderabad": (17.3616, 78.4747),
    "puri": (19.8833, 85.8167),
    "odisha": (20.2961, 85.8245),
    "konark": (19.8876, 86.0945),
    "andhra": (16.5062, 80.6480),
    "visakhapatnam": (17.6868, 83.2185),
    "araku": (18.3273, 82.8775),
    "gandikota": (14.8152, 78.2856),
    "lepakshi": (13.8037, 77.6095),
    "jaipur": (26.9239, 75.8267),
    "bundi": (25.4305, 75.6499),
    "rajasthan": (26.9124, 75.7873),
    "manali": (32.2432, 77.1892),
    "goa": (15.4989, 73.8350),
    "delhi": (28.5245, 77.1855),
    "kerala": (9.4981, 76.3388),
    "alleppey": (9.4981, 76.3388),
    "darjeeling": (27.0410, 88.2663),
    "hampi": (15.3350, 76.4600),
    "ziro": (27.5449, 93.8196),
    "paris": (48.8584, 2.2945),
    "rome": (41.8902, 12.4922),
    "tokyo": (35.6938, 139.7034),
    "new york": (40.7829, -73.9654),
}


def sanitize_ai_html(raw_html: str) -> str:
    """Remove script tags, event handlers, and javascript: URIs from AI HTML."""
    cleaned = raw_html.replace("```html", "").replace("```", "")
    cleaned = re.sub(r"<\s*(script|style|iframe|object|embed)[^>]*>.*?<\s*/\s*\1\s*>", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<\s*(script|style|iframe|object|embed)[^>]*/?\s*>", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+on[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"javascript\s*:", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def assign_local_guide(location: str, guides: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Assign a verified regional guide matching the project report logic."""
    if not guides:
        return {"id": None, "name": "Local Guide", "email": ""}

    loc_lower = (location or "").lower()
    target_name: Optional[str] = None
    if any(k in loc_lower for k in ("odissa", "odisha", "puri", "konark", "bhubaneswar", "chilika")):
        target_name = "Satya"
    elif any(k in loc_lower for k in ("hyderabad", "telangana", "charminar", "golconda", "secunderabad")):
        target_name = "Zubair"
    elif any(k in loc_lower for k in ("andhra", "araku", "vizag", "visakhapatnam", "gandikota", "lepakshi", "tirupati")):
        target_name = "Mujeeb"
    elif any(k in loc_lower for k in ("rajasthan", "jaipur", "bundi", "delhi", "manali", "goa", "kashmir")):
        target_name = "Vighnesh"

    if target_name:
        for guide in guides:
            if str(guide.get("name", "")).lower() == target_name.lower():
                return dict(guide)
    return dict(random.choice(guides))


def _resolve_base_coords(location: str, matched: List[Dict[str, Any]]) -> Tuple[float, float]:
    if matched:
        return float(matched[0].get("latitude", 20.5937)), float(matched[0].get("longitude", 78.9629))
    loc_lower = location.lower()
    for key, coords in CITY_COORDS.items():
        if key in loc_lower:
            return coords
    return (17.3616, 78.4747)


def _extract_waypoints(html_text: str, location: str, base_lat: float, base_lon: float) -> List[Dict[str, Any]]:
    match = re.search(r'<span[^>]*id=["\']tour-waypoints["\'][^>]*>(.*?)</span>', html_text, flags=re.IGNORECASE | re.DOTALL)
    names: List[str] = []
    if match:
        raw_list = re.sub(r"<[^>]+>", "", match.group(1))
        names = [part.strip() for part in raw_list.split(",") if part.strip()][:4]

    if not names:
        names = [f"{location} Heritage Quarter", f"{location} Local Market", f"{location} Cultural Viewpoint"]

    offsets = [(0.0, 0.0), (0.008, 0.011), (-0.007, 0.014), (0.012, -0.008)]
    waypoints: List[Dict[str, Any]] = []
    for idx, spot in enumerate(names):
        dlat, dlon = offsets[idx % len(offsets)]
        waypoints.append(
            {
                "name": spot,
                "lat": round(base_lat + dlat, 5),
                "lng": round(base_lon + dlon, 5),
                "order": idx + 1,
            }
        )
    return waypoints


def _build_offline_itinerary(
    location: str,
    guide_name: str,
    matched_destinations: List[Dict[str, Any]],
) -> Tuple[str, List[Dict[str, Any]]]:
    """Generate a rich 2.5-hour cultural storytelling itinerary without external API calls."""
    safe_loc = html.escape(location.strip())
    safe_guide = html.escape(guide_name)
    base_lat, base_lon = _resolve_base_coords(location, matched_destinations)

    if matched_destinations:
        spots = matched_destinations[:3]
        items_html = []
        waypoints: List[Dict[str, Any]] = []
        time_slots = ["0:00 – 0:50 (50 mins)", "1:00 – 1:50 (50 mins)", "2:00 – 2:45 (45 mins)"]
        for idx, dest in enumerate(spots):
            dname = html.escape(str(dest["name"]))
            dstory = html.escape(str(dest.get("cultural_story", dest.get("description", ""))))
            dexp = html.escape(str(dest.get("local_experience", "")))
            badge = " <em>(Hidden Gem)</em>" if dest.get("is_hidden_gem") else ""
            items_html.append(
                f"<li><strong>{dname}</strong>{badge} — <span>{time_slots[idx]}</span>"
                f"<p>{dstory}</p>"
                f"<p><strong>Local Tip:</strong> {dexp or 'Ask your guide for seasonal artisan workshops nearby.'}</p></li>"
            )
            waypoints.append(
                {
                    "name": str(dest["name"]),
                    "lat": round(float(dest.get("latitude", base_lat)), 5),
                    "lng": round(float(dest.get("longitude", base_lon)), 5),
                    "order": idx + 1,
                }
            )
        waypoint_names = ", ".join(html.escape(w["name"]) for w in waypoints)
        html_out = (
            f"<h3>Your 2.5-Hour Cultural Mini-Tour: {safe_loc}</h3>"
            f"<p>Welcome! Your verified local storyteller guide <strong>{safe_guide}</strong> has curated "
            f"this intimate route balancing heritage icons with authentic local corners.</p>"
            f"<ol>{''.join(items_html)}</ol>"
            f"<h3>Walking &amp; Transit Notes</h3>"
            f"<ul>"
            f"<li>Short auto-rickshaw or 10–15 minute heritage walks connect each stop comfortably.</li>"
            f"<li><strong>{safe_guide}</strong> will introduce you to local craftspeople, food stalls, and lesser-known viewpoints.</li>"
            f"<li>Total duration: ~2 hours 45 minutes (ideal in morning light or golden hour).</li>"
            f"</ul>"
            f'<span id="tour-waypoints" style="display:none;">{waypoint_names}</span>'
        )
        return html_out, waypoints

    # Generic cultural template for any custom city query
    spots_generic = [
        (f"{safe_loc} Old Heritage Quarter", "0:00 – 0:50 (50 mins)", f"Begin where {safe_loc}'s earliest architecture, shrines, and community courtyards still echo centuries of everyday craft and folklore."),
        (f"{safe_loc} Artisan Bazaar & Spice Lane", "1:00 – 1:45 (45 mins)", f"Sample regional street snacks while hearing how trade routes shaped {safe_loc}'s distinct culinary and textile traditions."),
        (f"{safe_loc} Quiet Cultural Overlook", "2:00 – 2:40 (40 mins)", f"End away from crowded circuits at a local viewpoint where {safe_guide} shares oral histories and contemporary neighborhood life."),
    ]
    offsets = [(0.0, 0.0), (0.008, 0.011), (-0.006, 0.013)]
    waypoints = []
    items_html = []
    for idx, (sname, slot, desc) in enumerate(spots_generic):
        items_html.append(f"<li><strong>{sname}</strong> — <span>{slot}</span><p>{desc}</p></li>")
        dlat, dlon = offsets[idx]
        waypoints.append(
            {
                "name": html.unescape(sname),
                "lat": round(base_lat + dlat, 5),
                "lng": round(base_lon + dlon, 5),
                "order": idx + 1,
            }
        )
    waypoint_names = ", ".join(html.escape(w["name"]) for w in waypoints)
    html_out = (
        f"<h3>Your 2.5-Hour Cultural Mini-Tour: {safe_loc}</h3>"
        f"<p>Welcome! Your assigned local guide <strong>{safe_guide}</strong> will lead you through "
        f"a storytelling-first route designed to stay strictly under 3 hours.</p>"
        f"<ol>{''.join(items_html)}</ol>"
        f"<h3>Walking &amp; Transit Tips</h3>"
        f"<ul>"
        f"<li>Use walkable lanes between the heritage core and bazaar, reserving local transit for the final overlook.</li>"
        f"<li>Bring comfortable footwear and a refillable bottle; ask <strong>{safe_guide}</strong> about seasonal festivals.</li>"
        f"</ul>"
        f'<span id="tour-waypoints" style="display:none;">{waypoint_names}</span>'
    )
    return html_out, waypoints


def generate_mini_tour(
    location: str,
    guide: Dict[str, Any],
    all_destinations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Generate a personalized mini-tour using Gemini if configured, else offline engine."""
    loc_clean = (location or "").strip()
    guide_name = str(guide.get("name", "Local Guide"))
    loc_lower = loc_clean.lower()

    matched = [
        d for d in all_destinations
        if loc_lower in f"{d.get('name', '')} {d.get('city', '')} {d.get('state', '')} {d.get('tags', '')}".lower()
        or str(d.get("city", "")).lower() in loc_lower
        or str(d.get("state", "")).lower() in loc_lower
    ]

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        prompt = (
            f"Act as an expert local cultural storyteller and tour guide. Create a practical 2-3 hour "
            f"sightseeing mini-tour for {loc_clean}. Assigned verified local guide: {guide_name}. "
            f"Include: 1) enthusiastic intro naming {guide_name}, 2) 3-4 nearby spots with short cultural/historical stories "
            f"and time at each spot, 3) walking/transport tips. Keep strictly under 3 hours. "
            f"Respond in clean HTML using <h3>, <p>, <ol>, <ul>, <li> without markdown fences. "
            f'End with exactly: <span id="tour-waypoints" style="display:none;">Spot 1, Spot 2, Spot 3</span>'
        )
        try:
            resp = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15,
            )
            payload = resp.json()
            candidates = payload.get("candidates") or []
            if candidates and candidates[0].get("content"):
                raw_html = candidates[0]["content"]["parts"][0]["text"]
                safe_html = sanitize_ai_html(raw_html)
                base_lat, base_lon = _resolve_base_coords(loc_clean, matched)
                waypoints = _extract_waypoints(safe_html, loc_clean, base_lat, base_lon)
                return {
                    "html": safe_html,
                    "waypoints": waypoints,
                    "source": "gemini",
                }
        except Exception:
            # Gracefully fall back to the built-in cultural storytelling engine
            pass

    offline_html, waypoints = _build_offline_itinerary(loc_clean, guide_name, matched)
    return {
        "html": offline_html,
        "waypoints": waypoints,
        "source": "native-story-engine",
    }
