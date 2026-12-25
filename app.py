"""Native Narrative - Flask REST API & Static Web Server.

Implements the layered architecture specified in the project report:
- Presentation Layer: serves static frontend from ./public
- Application Layer: Flask REST endpoints with JWT + bcrypt authentication
- Data Processing & Recommendation Layer: RecommendationEngine (TF-IDF + Cosine + GPS)
- Cultural Storytelling & Mini-Tour Layer: narrative_service (Gemini optional + offline engine)
- Database Layer: Database (SQLite with parameterized queries)
"""

from __future__ import annotations

import csv
import datetime
import io
import json
import os
import re
import secrets
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import bcrypt
import jwt
from dotenv import load_dotenv
from flask import Flask, Response, g, jsonify, request, send_from_directory
from flask_cors import CORS

from database import Database
from narrative_service import assign_local_guide, generate_mini_tour
from recommender import RecommendationEngine

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = BASE_DIR / "public"
load_dotenv(BASE_DIR / ".env")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _create_token(user: Dict[str, Any], secret: str) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "id": int(user["id"]),
        "name": str(user["name"]),
        "email": str(user["email"]),
        "role": str(user["role"]),
        "iat": now,
        "exp": now + datetime.timedelta(hours=24),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def _extract_token() -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        return token or None
    return None


def _public_user(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "interests": row.get("interests") or "heritage,culture",
        "budget_level": row.get("budget_level") or "moderate",
        "travel_type": row.get("travel_type") or "cultural",
        "created_at": row.get("created_at"),
    }


def _safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def create_app(db_path: Optional[str | Path] = None, jwt_secret: Optional[str] = None) -> Flask:
    """Application factory supporting isolated test databases."""
    app = Flask(__name__, static_folder=None)
    CORS(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "*")}})

    secret = jwt_secret or os.getenv("JWT_SECRET") or secrets.token_hex(32)
    app.config["JWT_SECRET"] = secret

    database = Database(db_path=db_path)
    database.init_db()
    recommender = RecommendationEngine()

    app.config["DATABASE"] = database
    app.config["RECOMMENDER"] = recommender

    def decode_request_user(required: bool = True) -> Optional[Dict[str, Any]]:
        token = _extract_token()
        if not token:
            return None
        try:
            data = jwt.decode(token, app.config["JWT_SECRET"], algorithms=["HS256"])
            return data
        except jwt.InvalidTokenError:
            return None

    def token_required(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            user = decode_request_user(required=True)
            if not user:
                return jsonify({"error": "Authentication required. Please sign in."}), 401
            g.user = user
            return func(*args, **kwargs)

        return wrapper

    def role_required(*allowed_roles: str) -> Callable:
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                user = decode_request_user(required=True)
                if not user:
                    return jsonify({"error": "Authentication required. Please sign in."}), 401
                if user.get("role") not in allowed_roles:
                    return jsonify({"error": "Access denied for this role."}), 403
                g.user = user
                return func(*args, **kwargs)

            return wrapper

        return decorator

    # ------------------------------------------------------------------
    # Health & Static Frontend Serving (strictly scoped to ./public)
    # ------------------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health():
        dest_count = database.fetch_one("SELECT COUNT(*) AS count FROM destinations")["count"]
        return jsonify({"status": "ok", "service": "Native Narrative API", "destinations": dest_count})

    @app.route("/", methods=["GET"])
    def serve_index():
        return send_from_directory(str(PUBLIC_DIR), "index.html")

    @app.route("/<path:filename>", methods=["GET"])
    def serve_public(filename: str):
        if filename.startswith("api/"):
            return jsonify({"error": "Endpoint not found."}), 404
        resolved = (PUBLIC_DIR / filename).resolve()
        try:
            resolved.relative_to(PUBLIC_DIR.resolve())
        except ValueError:
            return jsonify({"error": "Forbidden."}), 403
        if resolved.is_file():
            rel = str(resolved.relative_to(PUBLIC_DIR.resolve())).replace("\\", "/")
            return send_from_directory(str(PUBLIC_DIR), rel)
        return send_from_directory(str(PUBLIC_DIR), "index.html")

    # ------------------------------------------------------------------
    # Authentication & User Profile
    # ------------------------------------------------------------------
    @app.route("/api/auth/signup", methods=["POST"])
    def signup():
        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        role = str(data.get("role", "user")).strip().lower()
        interests = str(data.get("interests", "heritage,culture")).strip() or "heritage,culture"
        budget_level = str(data.get("budget_level", "moderate")).strip().lower() or "moderate"
        travel_type = str(data.get("travel_type", "cultural")).strip().lower() or "cultural"

        if not name or not email or not password:
            return jsonify({"error": "Name, email, and password are required."}), 400
        if not EMAIL_RE.match(email):
            return jsonify({"error": "Please enter a valid email address."}), 400
        if len(password) < 6:
            return jsonify({"error": "Password must be at least 6 characters."}), 400
        # Prevent self-assigning admin privileges
        if role not in ("user", "guide"):
            role = "user"
        if budget_level not in ("budget", "moderate", "luxury"):
            budget_level = "moderate"

        existing = database.fetch_one("SELECT id FROM users WHERE email = ?", (email,))
        if existing:
            return jsonify({"error": "An account with this email already exists."}), 409

        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user_id = database.execute(
            """
            INSERT INTO users (name, email, password, role, interests, budget_level, travel_type)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, email, hashed, role, interests, budget_level, travel_type),
        )
        created = database.fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))
        token = _create_token(created, app.config["JWT_SECRET"])
        return jsonify({"token": token, "user": _public_user(created)}), 201

    @app.route("/api/auth/login", methods=["POST"])
    def login():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        if not email or not password:
            return jsonify({"error": "Email and password are required."}), 400

        user = database.fetch_one("SELECT * FROM users WHERE email = ?", (email,))
        if not user:
            return jsonify({"error": "Invalid email or password."}), 401

        if not bcrypt.checkpw(password.encode("utf-8"), user["password"].encode("utf-8")):
            return jsonify({"error": "Invalid email or password."}), 401

        token = _create_token(user, app.config["JWT_SECRET"])
        return jsonify({"token": token, "user": _public_user(user)})

    @app.route("/api/auth/me", methods=["GET"])
    @token_required
    def me():
        user = database.fetch_one("SELECT * FROM users WHERE id = ?", (g.user["id"],))
        if not user:
            return jsonify({"error": "User not found."}), 404
        return jsonify({"user": _public_user(user)})

    @app.route("/api/auth/preferences", methods=["PUT"])
    @token_required
    def update_preferences():
        data = request.get_json(silent=True) or {}
        interests = data.get("interests", "heritage,culture")
        if isinstance(interests, list):
            interests = ",".join(str(i).strip().lower() for i in interests if str(i).strip())
        else:
            interests = str(interests).strip().lower()

        budget_level = str(data.get("budget_level", "moderate")).strip().lower()
        if budget_level not in ("budget", "moderate", "luxury"):
            budget_level = "moderate"
        travel_type = str(data.get("travel_type", "cultural")).strip().lower() or "cultural"

        database.execute(
            """
            UPDATE users
            SET interests = ?, budget_level = ?, travel_type = ?
            WHERE id = ?
            """,
            (interests, budget_level, travel_type, g.user["id"]),
        )
        updated = database.fetch_one("SELECT * FROM users WHERE id = ?", (g.user["id"],))
        return jsonify({"user": _public_user(updated), "message": "Preferences updated."})

    # ------------------------------------------------------------------
    # Destinations & Hybrid ML Recommendation Engine
    # ------------------------------------------------------------------
    @app.route("/api/destinations", methods=["GET"])
    def list_destinations():
        query = str(request.args.get("q", "")).strip().lower()
        category = str(request.args.get("category", "")).strip().lower()
        hidden_only = str(request.args.get("hidden_gems", "")).strip().lower() in ("1", "true", "yes")

        clauses = []
        params = []
        if category and category != "all":
            clauses.append("LOWER(category) = ?")
            params.append(category)
        if hidden_only:
            clauses.append("is_hidden_gem = 1")
        if query:
            like = f"%{query}%"
            clauses.append("(LOWER(name) LIKE ? OR LOWER(city) LIKE ? OR LOWER(state) LIKE ? OR LOWER(tags) LIKE ? OR LOWER(description) LIKE ?)")
            params.extend([like, like, like, like, like])

        sql = "SELECT * FROM destinations"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY is_hidden_gem DESC, rating DESC, name ASC"

        rows = database.fetch_all(sql, tuple(params))
        for row in rows:
            row["is_hidden_gem"] = bool(row.get("is_hidden_gem"))
        return jsonify(rows)

    @app.route("/api/destinations/<int:dest_id>", methods=["GET"])
    def get_destination(dest_id: int):
        dest = database.fetch_one("SELECT * FROM destinations WHERE id = ?", (dest_id,))
        if not dest:
            return jsonify({"error": "Destination not found."}), 404
        dest["is_hidden_gem"] = bool(dest.get("is_hidden_gem"))
        reviews = database.fetch_all(
            """
            SELECT f.id, f.rating, f.liked, f.comment, f.created_at, u.name AS user_name
            FROM feedback f
            LEFT JOIN users u ON f.user_id = u.id
            WHERE f.destination_id = ?
            ORDER BY f.created_at DESC
            LIMIT 10
            """,
            (dest_id,),
        )
        dest["reviews"] = reviews
        return jsonify(dest)

    @app.route("/api/recommend", methods=["POST"])
    def recommend():
        data = request.get_json(silent=True) or {}
        user = decode_request_user(required=False)
        user_id = user["id"] if user else None

        query_text = str(data.get("query", "")).strip()
        raw_interests = data.get("interests", [])
        if isinstance(raw_interests, str):
            interests = [p.strip().lower() for p in raw_interests.split(",") if p.strip()]
        else:
            interests = [str(p).strip().lower() for p in (raw_interests or []) if str(p).strip()]

        budget_level = str(data.get("budget_level", "")).strip().lower()
        travel_type = str(data.get("travel_type", "")).strip().lower()
        season = str(data.get("season", "")).strip().lower()
        location_text = str(data.get("location", "")).strip()
        prefer_hidden = bool(data.get("prefer_hidden_gems", True))
        user_lat = _safe_float(data.get("latitude"))
        user_lon = _safe_float(data.get("longitude"))
        top_k = max(1, min(18, _safe_int(data.get("top_k", 6), 6)))

        destinations = database.fetch_all("SELECT * FROM destinations")
        feedback_rows = database.fetch_all("SELECT user_id, destination_id, rating, liked FROM feedback")

        results = recommender.recommend(
            destinations=destinations,
            query_text=query_text,
            interests=interests,
            budget_level=budget_level,
            travel_type=travel_type,
            season=season,
            location_text=location_text,
            prefer_hidden_gems=prefer_hidden,
            user_lat=user_lat,
            user_lon=user_lon,
            feedback_rows=feedback_rows,
            user_id=user_id,
            top_k=top_k,
        )

        # Log recommendation query for analytics & adaptive history
        database.execute(
            """
            INSERT INTO recommendation_logs (user_id, query_text, interests, budget_level, travel_type, recommended_ids)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                query_text or location_text,
                ",".join(interests),
                budget_level,
                travel_type,
                json.dumps([r["id"] for r in results]),
            ),
        )

        return jsonify(
            {
                "algorithm": "Hybrid TF-IDF + Cosine Similarity + Context + Adaptive Feedback",
                "count": len(results),
                "results": results,
            }
        )

    @app.route("/api/feedback", methods=["POST"])
    @token_required
    def submit_feedback():
        data = request.get_json(silent=True) or {}
        dest_id = _safe_int(data.get("destination_id"), 0)
        rating = _safe_int(data.get("rating"), 0)
        liked = 1 if data.get("liked", True) else 0
        comment = str(data.get("comment", "")).strip()

        if dest_id <= 0 or rating < 1 or rating > 5:
            return jsonify({"error": "Valid destination_id and rating (1-5) are required."}), 400

        dest = database.fetch_one("SELECT id FROM destinations WHERE id = ?", (dest_id,))
        if not dest:
            return jsonify({"error": "Destination not found."}), 404

        fid = database.execute(
            """
            INSERT INTO feedback (user_id, destination_id, rating, liked, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (g.user["id"], dest_id, rating, liked, comment),
        )

        # Recompute destination average rating
        avg_row = database.fetch_one(
            "SELECT AVG(rating) AS avg_rating FROM feedback WHERE destination_id = ?",
            (dest_id,),
        )
        if avg_row and avg_row["avg_rating"] is not None:
            database.execute(
                "UPDATE destinations SET rating = ? WHERE id = ?",
                (round(float(avg_row["avg_rating"]), 2), dest_id),
            )

        return jsonify({"id": fid, "message": "Feedback saved. Recommendations will adapt to your tastes!"}), 201

    @app.route("/api/history", methods=["GET"])
    @token_required
    def user_history():
        tours = database.fetch_all(
            """
            SELECT t.id, t.location, t.status, t.created_at, u.name AS guide_name
            FROM tours t
            LEFT JOIN users u ON t.guide_id = u.id
            WHERE t.user_id = ?
            ORDER BY t.created_at DESC
            LIMIT 20
            """,
            (g.user["id"],),
        )
        logs = database.fetch_all(
            """
            SELECT id, query_text, interests, budget_level, travel_type, created_at
            FROM recommendation_logs
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 20
            """,
            (g.user["id"],),
        )
        return jsonify({"tours": tours, "recommendation_logs": logs})

    # ------------------------------------------------------------------
    # AI Mini Tour Planner & Booking
    # ------------------------------------------------------------------
    @app.route("/api/generate-tour", methods=["POST"])
    @token_required
    def generate_tour():
        data = request.get_json(silent=True) or {}
        location = str(data.get("location", "")).strip()
        if not location:
            return jsonify({"error": "Location is required."}), 400

        guides = database.fetch_all("SELECT id, name, email FROM users WHERE role = 'guide'")
        if not guides:
            return jsonify({"error": "No local guides available."}), 500

        assigned_guide = assign_local_guide(location, guides)
        destinations = database.fetch_all("SELECT * FROM destinations")
        plan = generate_mini_tour(location, assigned_guide, destinations)

        tour_id = database.execute(
            """
            INSERT INTO tours (location, user_id, guide_id, itinerary_html, waypoints_json, status)
            VALUES (?, ?, ?, ?, ?, 'Pending')
            """,
            (
                location,
                g.user["id"],
                assigned_guide.get("id"),
                plan["html"],
                json.dumps(plan["waypoints"]),
            ),
        )

        return jsonify(
            {
                "tour_id": tour_id,
                "location": location,
                "guideAssigned": assigned_guide.get("name"),
                "html": plan["html"],
                "waypoints": plan["waypoints"],
                "source": plan["source"],
            }
        )

    @app.route("/api/tour/book", methods=["POST"])
    @token_required
    def book_tour():
        data = request.get_json(silent=True) or {}
        tour_id = _safe_int(data.get("tour_id"), 0)
        if tour_id <= 0:
            return jsonify({"error": "Valid tour_id is required."}), 400

        updated = database.execute_rowcount(
            "UPDATE tours SET status = 'Booked' WHERE id = ? AND user_id = ?",
            (tour_id, g.user["id"]),
        )
        if updated == 0:
            return jsonify({"error": "Tour not found or unauthorized."}), 404
        return jsonify({"success": True, "tour_id": tour_id, "status": "Booked"})

    @app.route("/api/user/tours", methods=["GET"])
    @token_required
    def user_tours():
        rows = database.fetch_all(
            """
            SELECT t.id, t.location, t.status, t.created_at, u.name AS guide_name
            FROM tours t
            LEFT JOIN users u ON t.guide_id = u.id
            WHERE t.user_id = ?
            ORDER BY t.created_at DESC
            """,
            (g.user["id"],),
        )
        return jsonify(rows)

    # ------------------------------------------------------------------
    # Local Guide Dashboard
    # ------------------------------------------------------------------
    @app.route("/api/guide/tours", methods=["GET"])
    @role_required("guide")
    def guide_tours():
        rows = database.fetch_all(
            """
            SELECT t.id, t.location, t.status, t.created_at,
                   u.name AS user_name, u.email AS user_email
            FROM tours t
            JOIN users u ON t.user_id = u.id
            WHERE t.guide_id = ? AND t.status IN ('Booked', 'Completed', 'Pending')
            ORDER BY t.created_at DESC
            """,
            (g.user["id"],),
        )
        return jsonify(rows)

    @app.route("/api/guide/tours/<int:tour_id>/status", methods=["PATCH"])
    @role_required("guide")
    def update_guide_tour_status(tour_id: int):
        data = request.get_json(silent=True) or {}
        new_status = str(data.get("status", "")).strip()
        if new_status not in ("Booked", "Completed"):
            return jsonify({"error": "Status must be Booked or Completed."}), 400
        updated = database.execute_rowcount(
            "UPDATE tours SET status = ? WHERE id = ? AND guide_id = ?",
            (new_status, tour_id, g.user["id"]),
        )
        if updated == 0:
            return jsonify({"error": "Assigned tour not found."}), 404
        return jsonify({"success": True, "tour_id": tour_id, "status": new_status})

    # ------------------------------------------------------------------
    # Contact Inquiries
    # ------------------------------------------------------------------
    @app.route("/api/contact", methods=["POST"])
    def contact():
        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        phone = str(data.get("phone", "")).strip()
        subject = str(data.get("subject", "")).strip()
        message = str(data.get("message", "")).strip()

        if not name or not email or not message:
            return jsonify({"error": "Name, email, and message are required."}), 400
        if not EMAIL_RE.match(email):
            return jsonify({"error": "Please enter a valid email address."}), 400

        cid = database.execute(
            """
            INSERT INTO contacts (name, email, phone, subject, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, email, phone, subject, message),
        )
        return jsonify({"success": True, "id": cid, "message": "Thank you! We will contact you soon."}), 201

    # ------------------------------------------------------------------
    # Admin Dashboard (Strictly JWT + admin role protected)
    # ------------------------------------------------------------------
    @app.route("/api/admin/stats", methods=["GET"])
    @role_required("admin")
    def admin_stats():
        total_plans = database.fetch_one("SELECT COUNT(*) AS count FROM tours")["count"]
        booked_tours = database.fetch_one("SELECT COUNT(*) AS count FROM tours WHERE status IN ('Booked', 'Completed')")["count"]
        total_inquiries = database.fetch_one("SELECT COUNT(*) AS count FROM contacts")["count"]
        active_destinations = database.fetch_one("SELECT COUNT(*) AS count FROM destinations")["count"]
        hidden_gems = database.fetch_one("SELECT COUNT(*) AS count FROM destinations WHERE is_hidden_gem = 1")["count"]
        total_users = database.fetch_one("SELECT COUNT(*) AS count FROM users")["count"]
        rec_logs = database.fetch_one("SELECT COUNT(*) AS count FROM recommendation_logs")["count"]
        est_revenue = booked_tours * 1499
        return jsonify(
            {
                "totalPlans": total_plans,
                "bookedTours": booked_tours,
                "totalInquiries": total_inquiries,
                "activePackages": active_destinations,
                "hiddenGems": hidden_gems,
                "totalUsers": total_users,
                "recommendationQueries": rec_logs,
                "revenue": f"Rs {est_revenue:,}",
            }
        )

    @app.route("/api/admin/recent-tours", methods=["GET"])
    @role_required("admin")
    def admin_recent_tours():
        rows = database.fetch_all(
            """
            SELECT t.id, t.location, t.status, t.created_at,
                   u.name AS user_name, g.name AS guide_name
            FROM tours t
            LEFT JOIN users u ON t.user_id = u.id
            LEFT JOIN users g ON t.guide_id = g.id
            ORDER BY t.created_at DESC
            LIMIT 25
            """
        )
        return jsonify(rows)

    @app.route("/api/admin/users", methods=["GET"])
    @role_required("admin")
    def admin_users():
        rows = database.fetch_all(
            """
            SELECT id, name, email, role, interests, budget_level, travel_type, created_at
            FROM users
            ORDER BY created_at DESC
            """
        )
        return jsonify(rows)

    @app.route("/api/admin/contacts", methods=["GET"])
    @role_required("admin")
    def admin_contacts():
        rows = database.fetch_all(
            "SELECT * FROM contacts ORDER BY created_at DESC LIMIT 50"
        )
        return jsonify(rows)

    @app.route("/api/admin/destinations", methods=["POST"])
    @role_required("admin")
    def admin_create_destination():
        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        city = str(data.get("city", "")).strip()
        state = str(data.get("state", "")).strip()
        category = str(data.get("category", "culture")).strip().lower()
        description = str(data.get("description", "")).strip()
        cultural_story = str(data.get("cultural_story", "")).strip()

        if not name or not city or not state or not description or not cultural_story:
            return jsonify({"error": "Name, city, state, description, and cultural story are required."}), 400

        existing = database.fetch_one("SELECT id FROM destinations WHERE name = ?", (name,))
        if existing:
            return jsonify({"error": "A destination with that name already exists."}), 409

        did = database.execute(
            """
            INSERT INTO destinations (
                name, city, state, latitude, longitude, category, travel_type,
                budget_level, min_budget, max_budget, rating, popularity_score,
                is_hidden_gem, best_season, duration_hours, image_url,
                description, cultural_story, historical_significance,
                local_experience, tags
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                city,
                state,
                _safe_float(data.get("latitude"), 17.3616),
                _safe_float(data.get("longitude"), 78.4747),
                category,
                str(data.get("travel_type", "cultural")).strip().lower(),
                str(data.get("budget_level", "moderate")).strip().lower(),
                max(0, _safe_int(data.get("min_budget"), 1000)),
                max(500, _safe_int(data.get("max_budget"), 5000)),
                min(5.0, max(1.0, _safe_float(data.get("rating"), 4.6))),
                min(1.0, max(0.0, _safe_float(data.get("popularity_score"), 0.45))),
                1 if data.get("is_hidden_gem") else 0,
                str(data.get("best_season", "winter")).strip().lower(),
                max(1.0, _safe_float(data.get("duration_hours"), 3.0)),
                str(data.get("image_url", "images/img-3.jpg")).strip() or "images/img-3.jpg",
                description,
                cultural_story,
                str(data.get("historical_significance", "")).strip(),
                str(data.get("local_experience", "")).strip(),
                str(data.get("tags", f"{city} {state} {category}")).strip().lower(),
            ),
        )
        created = database.fetch_one("SELECT * FROM destinations WHERE id = ?", (did,))
        created["is_hidden_gem"] = bool(created["is_hidden_gem"])
        return jsonify(created), 201

    @app.route("/api/admin/destinations/<int:dest_id>", methods=["PUT"])
    @role_required("admin")
    def admin_update_destination(dest_id: int):
        existing = database.fetch_one("SELECT * FROM destinations WHERE id = ?", (dest_id,))
        if not existing:
            return jsonify({"error": "Destination not found."}), 404
        data = request.get_json(silent=True) or {}

        database.execute(
            """
            UPDATE destinations
            SET name = ?, city = ?, state = ?, category = ?, budget_level = ?,
                is_hidden_gem = ?, description = ?, cultural_story = ?,
                historical_significance = ?, local_experience = ?
            WHERE id = ?
            """,
            (
                str(data.get("name", existing["name"])).strip(),
                str(data.get("city", existing["city"])).strip(),
                str(data.get("state", existing["state"])).strip(),
                str(data.get("category", existing["category"])).strip().lower(),
                str(data.get("budget_level", existing["budget_level"])).strip().lower(),
                1 if data.get("is_hidden_gem", existing["is_hidden_gem"]) else 0,
                str(data.get("description", existing["description"])).strip(),
                str(data.get("cultural_story", existing["cultural_story"])).strip(),
                str(data.get("historical_significance", existing["historical_significance"])).strip(),
                str(data.get("local_experience", existing["local_experience"])).strip(),
                dest_id,
            ),
        )
        updated = database.fetch_one("SELECT * FROM destinations WHERE id = ?", (dest_id,))
        updated["is_hidden_gem"] = bool(updated["is_hidden_gem"])
        return jsonify(updated)

    @app.route("/api/admin/destinations/<int:dest_id>", methods=["DELETE"])
    @role_required("admin")
    def admin_delete_destination(dest_id: int):
        deleted = database.execute_rowcount("DELETE FROM destinations WHERE id = ?", (dest_id,))
        if deleted == 0:
            return jsonify({"error": "Destination not found."}), 404
        return jsonify({"success": True, "deleted_id": dest_id})

    @app.route("/api/admin/export/tours", methods=["GET"])
    @role_required("admin")
    def admin_export_tours():
        rows = database.fetch_all(
            """
            SELECT t.id, t.location, u.name AS traveler, g.name AS guide, t.status, t.created_at
            FROM tours t
            LEFT JOIN users u ON t.user_id = u.id
            LEFT JOIN users g ON t.guide_id = g.id
            ORDER BY t.created_at DESC
            """
        )
        def _csv_cell(val: Any) -> str:
            text = "" if val is None else str(val)
            return f"'{text}" if text and text[0] in ("=", "+", "-", "@") else text

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["ID", "Location", "Traveler", "Guide", "Status", "Created At"])
        for row in rows:
            writer.writerow([
                row["id"],
                _csv_cell(row["location"]),
                _csv_cell(row["traveler"]),
                _csv_cell(row["guide"]),
                _csv_cell(row["status"]),
                _csv_cell(row["created_at"]),
            ])
        return Response(
            buf.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=native-narrative-tours.csv"},
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "3000"))
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"Native Narrative Flask Server running at http://localhost:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug_mode)
