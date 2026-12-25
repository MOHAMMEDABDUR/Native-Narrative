"""Hybrid ML Recommendation Engine for Native Narrative.

Implements the multi-stage pipeline described in the project report (Chapter 3.5):
1. Input cleaning & normalization
2. NLP tokenization & TF-IDF vectorization
3. Cosine similarity: Similarity(A, B) = (A . B) / (||A|| * ||B||)
4. Haversine GPS distance scoring (when coordinates are supplied)
5. Budget, travel-type, season & hidden-gem diversity scoring
6. Adaptive feedback-based collaborative boost from the database
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Tuple

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "with",
    "near", "me", "i", "want", "like", "place", "places", "trip", "tour",
    "visit", "india", "best", "good", "very", "my",
}

SYNONYM_MAP = {
    "beaches": "beach",
    "coastal": "beach",
    "mountains": "mountain",
    "hills": "hill",
    "hillstation": "hill",
    "forts": "fort",
    "temples": "temple",
    "palaces": "palace",
    "stepwells": "stepwell",
    "baoli": "stepwell",
    "stories": "story",
    "historical": "history",
    "histories": "history",
    "cultures": "culture",
    "cultural": "culture",
    "traditional": "culture",
    "crafts": "craft",
    "artisan": "craft",
    "artisans": "craft",
    "treks": "trek",
    "trekking": "trek",
    "hiking": "trek",
    "foods": "food",
    "cuisine": "food",
    "chai": "food",
    "offbeat": "hidden",
    "unexplored": "hidden",
    "peaceful": "hidden",
    "quiet": "hidden",
    "secret": "hidden",
    "gems": "gem",
    "odissa": "odisha",
    "vizag": "visakhapatnam",
    "hyd": "hyderabad",
}

BUDGET_ORDER = {"budget": 0, "moderate": 1, "luxury": 2}


def preprocess_text(text: str) -> List[str]:
    """Lowercase, strip punctuation, normalize synonyms, and remove stopwords."""
    if not text:
        return []
    cleaned = re.sub(r"[^a-z0-9\s]", " ", str(text).lower())
    tokens: List[str] = []
    for raw in cleaned.split():
        if len(raw) < 2 or raw in STOPWORDS:
            continue
        token = SYNONYM_MAP.get(raw, raw)
        if token.endswith("ies") and len(token) > 4:
            token = token[:-3] + "y"
        elif token.endswith("s") and len(token) > 4 and not token.endswith("ss"):
            token = token[:-1]
        token = SYNONYM_MAP.get(token, token)
        tokens.append(token)
    return tokens


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two GPS coordinates."""
    radius = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def cosine_similarity(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """Exact cosine similarity: (A . B) / (||A|| * ||B||)."""
    if not vec_a or not vec_b:
        return 0.0
    shared = set(vec_a.keys()) & set(vec_b.keys())
    if not shared:
        return 0.0
    dot = sum(vec_a[k] * vec_b[k] for k in shared)
    mag_a = math.sqrt(sum(v * v for v in vec_a.values()))
    mag_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)


class RecommendationEngine:
    """Hybrid Content-Based + Location-Aware + Adaptive Feedback Recommender."""

    def __init__(self) -> None:
        self.idf: Dict[str, float] = {}
        self.dest_vectors: Dict[int, Dict[str, float]] = {}

    def _build_document(self, dest: Dict[str, Any]) -> str:
        parts = [
            dest.get("name", ""),
            dest.get("city", ""),
            dest.get("state", ""),
            dest.get("category", "") + " " + dest.get("category", ""),
            dest.get("travel_type", ""),
            dest.get("budget_level", ""),
            dest.get("best_season", ""),
            dest.get("tags", "") + " " + dest.get("tags", ""),
            dest.get("description", ""),
            dest.get("cultural_story", ""),
            "hidden gem offbeat" if dest.get("is_hidden_gem") else "popular",
        ]
        return " ".join(str(p) for p in parts if p)

    def _fit_tfidf(self, destinations: List[Dict[str, Any]]) -> None:
        n_docs = len(destinations)
        if n_docs == 0:
            self.idf = {}
            self.dest_vectors = {}
            return

        doc_tokens: List[Tuple[int, List[str]]] = []
        df: Counter[str] = Counter()

        for dest in destinations:
            tokens = preprocess_text(self._build_document(dest))
            did = int(dest["id"])
            doc_tokens.append((did, tokens))
            for term in set(tokens):
                df[term] += 1

        self.idf = {
            term: math.log((1.0 + n_docs) / (1.0 + count)) + 1.0
            for term, count in df.items()
        }

        self.dest_vectors = {}
        for did, tokens in doc_tokens:
            counts = Counter(tokens)
            total = float(len(tokens)) or 1.0
            self.dest_vectors[did] = {
                term: (cnt / total) * self.idf[term] for term, cnt in counts.items()
            }

    def _vectorize_query(self, text: str) -> Dict[str, float]:
        tokens = preprocess_text(text)
        if not tokens:
            return {}
        counts = Counter(tokens)
        total = float(len(tokens))
        return {
            term: (cnt / total) * self.idf.get(term, 1.0)
            for term, cnt in counts.items()
        }

    def _compute_feedback_signals(
        self,
        feedback_rows: Iterable[Dict[str, Any]],
        destinations_by_id: Dict[int, Dict[str, Any]],
        user_id: Optional[int],
    ) -> Tuple[Dict[int, float], Counter[str]]:
        dest_scores: Dict[int, List[float]] = {}
        user_cat_affinity: Counter[str] = Counter()

        for fb in feedback_rows:
            did = int(fb.get("destination_id", 0))
            rating = float(fb.get("rating", 3))
            liked = 1.0 if fb.get("liked", 1) else -0.5
            norm = max(0.0, min(1.0, ((rating / 5.0) * 0.8) + (liked * 0.2)))
            dest_scores.setdefault(did, []).append(norm)

            if user_id is not None and fb.get("user_id") == user_id and rating >= 4:
                dest = destinations_by_id.get(did)
                if dest:
                    user_cat_affinity[str(dest.get("category", "")).lower()] += 1

        avg_dest_score = {
            did: sum(vals) / len(vals) for did, vals in dest_scores.items()
        }
        return avg_dest_score, user_cat_affinity

    def recommend(
        self,
        destinations: List[Dict[str, Any]],
        query_text: str = "",
        interests: Optional[List[str]] = None,
        budget_level: str = "",
        travel_type: str = "",
        season: str = "",
        location_text: str = "",
        prefer_hidden_gems: bool = True,
        user_lat: Optional[float] = None,
        user_lon: Optional[float] = None,
        feedback_rows: Optional[List[Dict[str, Any]]] = None,
        user_id: Optional[int] = None,
        top_k: int = 6,
    ) -> List[Dict[str, Any]]:
        """Rank destinations using the hybrid similarity + context pipeline."""
        if not destinations:
            return []

        self._fit_tfidf(destinations)
        dest_by_id = {int(d["id"]): d for d in destinations}

        interest_list = [str(i).strip().lower() for i in (interests or []) if str(i).strip()]
        budget_norm = str(budget_level or "").strip().lower()
        travel_norm = str(travel_type or "").strip().lower()
        season_norm = str(season or "").strip().lower()
        loc_norm = str(location_text or "").strip().lower()

        query_blob = " ".join(
            [
                query_text or "",
                " ".join(interest_list),
                budget_norm,
                travel_norm,
                season_norm,
                loc_norm,
                "hidden gem" if prefer_hidden_gems else "",
            ]
        ).strip()
        query_vec = self._vectorize_query(query_blob)

        avg_fb, user_affinity = self._compute_feedback_signals(
            feedback_rows or [], dest_by_id, user_id
        )

        has_gps = user_lat is not None and user_lon is not None
        max_affinity = max(user_affinity.values()) if user_affinity else 1

        ranked: List[Dict[str, Any]] = []
        for dest in destinations:
            did = int(dest["id"])
            dest_vec = self.dest_vectors.get(did, {})
            cos_sim = cosine_similarity(query_vec, dest_vec) if query_vec else 0.5

            reasons: List[str] = []

            # Interest / category alignment
            dest_cat = str(dest.get("category", "")).lower()
            dest_tags = str(dest.get("tags", "")).lower()
            interest_score = 0.0
            if interest_list:
                hits = sum(1 for item in interest_list if item in dest_cat or item in dest_tags)
                interest_score = hits / len(interest_list)
                if hits > 0:
                    reasons.append(f"Matches {dest_cat.title()} interest")
            else:
                interest_score = 0.5

            # Travel type alignment
            dest_travel = str(dest.get("travel_type", "")).lower()
            travel_score = 0.5
            if travel_norm:
                if dest_travel == travel_norm:
                    travel_score = 1.0
                    reasons.append(f"Ideal for {travel_norm.title()} trips")
                elif travel_norm in dest_tags:
                    travel_score = 0.75
                else:
                    travel_score = 0.25

            # Budget compatibility
            dest_budget = str(dest.get("budget_level", "moderate")).lower()
            budget_score = 0.6
            if budget_norm in BUDGET_ORDER and dest_budget in BUDGET_ORDER:
                diff = abs(BUDGET_ORDER[budget_norm] - BUDGET_ORDER[dest_budget])
                if diff == 0:
                    budget_score = 1.0
                    reasons.append(f"{dest_budget.title()} budget fit")
                elif diff == 1:
                    budget_score = 0.65
                else:
                    budget_score = 0.2

            # Season alignment
            dest_season = str(dest.get("best_season", "")).lower()
            season_score = 0.6
            if season_norm:
                if season_norm == dest_season:
                    season_score = 1.0
                    reasons.append(f"Best in {season_norm.title()}")
                else:
                    season_score = 0.4

            # Location text or GPS distance
            distance_km: Optional[float] = None
            location_score = 0.5
            if has_gps:
                distance_km = round(
                    haversine_km(
                        float(user_lat),
                        float(user_lon),
                        float(dest.get("latitude", 20.5937)),
                        float(dest.get("longitude", 78.9629)),
                    ),
                    1,
                )
                location_score = max(0.1, 1.0 - min(distance_km, 2000.0) / 2000.0)
                if distance_km <= 350:
                    reasons.append(f"Nearby ({distance_km:.0f} km)")
            elif loc_norm:
                haystack = f"{dest.get('city', '')} {dest.get('state', '')} {dest.get('name', '')}".lower()
                if loc_norm in haystack:
                    location_score = 1.0
                    reasons.append(f"In {dest.get('state', 'target region')}")
                else:
                    location_score = 0.35

            # Hidden gem diversity boost (core Native Narrative mission)
            is_gem = bool(dest.get("is_hidden_gem"))
            gem_bonus = 0.14 if (prefer_hidden_gems and is_gem) else (0.04 if is_gem else 0.0)
            if is_gem:
                reasons.append("Hidden Cultural Gem")

            # Collaborative / feedback adaptive signal
            fb_score = avg_fb.get(did, float(dest.get("rating", 4.5)) / 5.0)
            aff_score = user_affinity.get(dest_cat, 0) / max_affinity if user_affinity else 0.0
            adaptive_score = (fb_score * 0.65) + (aff_score * 0.35)
            if aff_score > 0:
                reasons.append("Learned from your ratings")

            # Weighted hybrid score (normalized 0–100)
            raw_score = (
                cos_sim * 0.30
                + interest_score * 0.22
                + budget_score * 0.12
                + travel_score * 0.10
                + season_score * 0.06
                + location_score * 0.12
                + adaptive_score * 0.08
                + gem_bonus
            )
            match_pct = round(min(99.0, max(15.0, raw_score * 100.0)), 1)

            enriched = dict(dest)
            enriched["is_hidden_gem"] = is_gem
            enriched["cosine_similarity"] = round(cos_sim, 4)
            enriched["match_score"] = match_pct
            enriched["distance_km"] = distance_km
            enriched["reason_tags"] = reasons[:4]
            ranked.append(enriched)

        ranked.sort(key=lambda d: (d["match_score"], d["cosine_similarity"], d.get("rating", 0)), reverse=True)
        return ranked[: max(1, int(top_k))]
