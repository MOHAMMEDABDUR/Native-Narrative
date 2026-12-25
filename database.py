"""Database layer for Native Narrative.

Implements the Database class described in the project report (Chapter 4 & 8)
using SQLite with parameterized queries, foreign keys, indexes, and automatic
seeding from data/destinations.csv.
"""

from __future__ import annotations

import csv
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

import bcrypt

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "tour.db"
DEFAULT_CSV_PATH = BASE_DIR / "data" / "destinations.csv"


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _clean_text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip()


def load_clean_destinations_csv(csv_path: Path = DEFAULT_CSV_PATH) -> List[Dict[str, Any]]:
    """Read, clean, deduplicate, and normalize destination records from CSV."""
    if not csv_path.exists():
        return []

    cleaned: List[Dict[str, Any]] = []
    seen_names = set()

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            name = _clean_text(row.get("name"))
            if not name:
                continue
            key = name.lower()
            if key in seen_names:
                continue
            seen_names.add(key)

            cleaned.append(
                {
                    "name": name,
                    "city": _clean_text(row.get("city"), "India"),
                    "state": _clean_text(row.get("state"), "India"),
                    "latitude": _to_float(row.get("latitude"), 20.5937),
                    "longitude": _to_float(row.get("longitude"), 78.9629),
                    "category": _clean_text(row.get("category"), "culture").lower(),
                    "travel_type": _clean_text(row.get("travel_type"), "cultural").lower(),
                    "budget_level": _clean_text(row.get("budget_level"), "moderate").lower(),
                    "min_budget": max(0, _to_int(row.get("min_budget"), 1000)),
                    "max_budget": max(500, _to_int(row.get("max_budget"), 5000)),
                    "rating": min(5.0, max(1.0, _to_float(row.get("rating"), 4.5))),
                    "popularity_score": min(1.0, max(0.0, _to_float(row.get("popularity_score"), 0.5))),
                    "is_hidden_gem": 1 if _to_int(row.get("is_hidden_gem"), 0) else 0,
                    "best_season": _clean_text(row.get("best_season"), "winter").lower(),
                    "duration_hours": max(1.0, _to_float(row.get("duration_hours"), 3.0)),
                    "image_url": _clean_text(row.get("image_url"), "images/img-3.jpg"),
                    "description": _clean_text(row.get("description")),
                    "cultural_story": _clean_text(row.get("cultural_story")),
                    "historical_significance": _clean_text(row.get("historical_significance")),
                    "local_experience": _clean_text(row.get("local_experience")),
                    "tags": _clean_text(row.get("tags")).lower(),
                }
            )
    return cleaned


class Database:
    """Encapsulates SQLite schema management, seeding, and CRUD operations."""

    def __init__(self, db_path: Optional[str | Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else Path(os.getenv("DB_PATH", str(DEFAULT_DB_PATH)))

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self, csv_path: Path = DEFAULT_CSV_PATH) -> None:
        """Create normalized tables, indexes, and seed initial project data."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'guide', 'admin')),
                    interests TEXT DEFAULT 'heritage,culture',
                    budget_level TEXT DEFAULT 'moderate',
                    travel_type TEXT DEFAULT 'cultural',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS destinations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    city TEXT NOT NULL,
                    state TEXT NOT NULL,
                    latitude REAL DEFAULT 20.5937,
                    longitude REAL DEFAULT 78.9629,
                    category TEXT NOT NULL,
                    travel_type TEXT DEFAULT 'cultural',
                    budget_level TEXT DEFAULT 'moderate',
                    min_budget INTEGER DEFAULT 1000,
                    max_budget INTEGER DEFAULT 5000,
                    rating REAL DEFAULT 4.5,
                    popularity_score REAL DEFAULT 0.5,
                    is_hidden_gem INTEGER DEFAULT 0,
                    best_season TEXT DEFAULT 'winter',
                    duration_hours REAL DEFAULT 3.0,
                    image_url TEXT DEFAULT 'images/img-3.jpg',
                    description TEXT NOT NULL,
                    cultural_story TEXT NOT NULL,
                    historical_significance TEXT DEFAULT '',
                    local_experience TEXT DEFAULT '',
                    tags TEXT DEFAULT '',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tours (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    location TEXT NOT NULL,
                    user_id INTEGER,
                    guide_id INTEGER,
                    itinerary_html TEXT DEFAULT '',
                    waypoints_json TEXT DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'Processing',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
                    FOREIGN KEY(guide_id) REFERENCES users(id) ON DELETE SET NULL
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT DEFAULT '',
                    subject TEXT DEFAULT '',
                    message TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    destination_id INTEGER NOT NULL,
                    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                    liked INTEGER DEFAULT 1,
                    comment TEXT DEFAULT '',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
                    FOREIGN KEY(destination_id) REFERENCES destinations(id) ON DELETE CASCADE
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS recommendation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    query_text TEXT DEFAULT '',
                    interests TEXT DEFAULT '',
                    budget_level TEXT DEFAULT '',
                    travel_type TEXT DEFAULT '',
                    recommended_ids TEXT DEFAULT '[]',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
                )
                """
            )

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dest_category ON destinations(category)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tours_user ON tours(user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tours_guide ON tours(guide_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_feedback_dest ON feedback(destination_id)")

            self._seed_users(cursor)
            self._seed_destinations(cursor, csv_path)
            self._seed_tours(cursor)
            self._seed_feedback(cursor)
            conn.commit()

    def _hash_password(self, raw: str) -> str:
        return bcrypt.hashpw(raw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    def _seed_users(self, cursor: sqlite3.Cursor) -> None:
        guide_hash = self._hash_password("guide123")
        user_hash = self._hash_password("user123")
        admin_hash = self._hash_password("admin123")

        seed_accounts = [
            ("Admin", "admin@nativenarrative.com", admin_hash, "admin", "heritage,culture", "moderate", "cultural"),
            ("Satya", "satya@tour.com", guide_hash, "guide", "culture,heritage,nature", "budget", "cultural"),
            ("Vighnesh", "vighnesh@tour.com", guide_hash, "guide", "adventure,heritage", "moderate", "adventure"),
            ("Mujeeb", "mujeeb@tour.com", guide_hash, "guide", "adventure,nature,heritage", "budget", "adventure"),
            ("Zubair", "zubair@tour.com", guide_hash, "guide", "heritage,culture,food", "budget", "cultural"),
            ("Alice Smith", "alice@example.com", user_hash, "user", "heritage,culture", "moderate", "cultural"),
            ("Bob Jones", "bob@example.com", user_hash, "user", "adventure,nature", "budget", "adventure"),
            ("M A Raouf Farooqui", "raouf@example.com", user_hash, "user", "heritage,nature,culture", "moderate", "cultural"),
        ]
        for account in seed_accounts:
            cursor.execute("SELECT id FROM users WHERE email = ?", (account[1],))
            if not cursor.fetchone():
                cursor.execute(
                    """
                    INSERT INTO users (name, email, password, role, interests, budget_level, travel_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    account,
                )

    def _seed_destinations(self, cursor: sqlite3.Cursor, csv_path: Path) -> None:
        rows = load_clean_destinations_csv(csv_path)
        for item in rows:
            cursor.execute("SELECT id FROM destinations WHERE name = ?", (item["name"],))
            if not cursor.fetchone():
                cursor.execute(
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
                        item["name"],
                        item["city"],
                        item["state"],
                        item["latitude"],
                        item["longitude"],
                        item["category"],
                        item["travel_type"],
                        item["budget_level"],
                        item["min_budget"],
                        item["max_budget"],
                        item["rating"],
                        item["popularity_score"],
                        item["is_hidden_gem"],
                        item["best_season"],
                        item["duration_hours"],
                        item["image_url"],
                        item["description"],
                        item["cultural_story"],
                        item["historical_significance"],
                        item["local_experience"],
                        item["tags"],
                    ),
                )

    def _seed_tours(self, cursor: sqlite3.Cursor) -> None:
        cursor.execute("SELECT COUNT(*) AS count FROM tours")
        if cursor.fetchone()["count"] > 0:
            return

        def _uid(email: str) -> Optional[int]:
            cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
            row = cursor.fetchone()
            return row["id"] if row else None

        alice = _uid("alice@example.com")
        bob = _uid("bob@example.com")
        raouf = _uid("raouf@example.com")
        satya = _uid("satya@tour.com")
        vighnesh = _uid("vighnesh@tour.com")
        zubair = _uid("zubair@tour.com")
        mujeeb = _uid("mujeeb@tour.com")

        sample_tours = [
            ("Heritage Walk, Hyderabad Old City", raouf, zubair, "Booked"),
            ("Charminar & Chowmahalla Trail, Hyderabad", alice, zubair, "Completed"),
            ("Raghurajpur Crafts Walk, Odisha", alice, satya, "Completed"),
            ("Gandikota Canyon Dawn Trail, Andhra Pradesh", bob, mujeeb, "Booked"),
            ("Bundi Stepwells Exploration, Rajasthan", bob, vighnesh, "Pending"),
        ]
        for location, uid, gid, status in sample_tours:
            if uid and gid:
                cursor.execute(
                    """
                    INSERT INTO tours (location, user_id, guide_id, status)
                    VALUES (?, ?, ?, ?)
                    """,
                    (location, uid, gid, status),
                )

    def _seed_feedback(self, cursor: sqlite3.Cursor) -> None:
        cursor.execute("SELECT COUNT(*) AS count FROM feedback")
        if cursor.fetchone()["count"] > 0:
            return

        cursor.execute("SELECT id, email FROM users WHERE role = 'user'")
        users = {row["email"]: row["id"] for row in cursor.fetchall()}
        cursor.execute("SELECT id, name FROM destinations")
        dests = {row["name"]: row["id"] for row in cursor.fetchall()}

        seed_rows = [
            ("alice@example.com", "Charminar & Laad Bazaar", 5, 1, "Loved the Irani chai and bangle artisans."),
            ("alice@example.com", "Raghurajpur Heritage Crafts Village", 5, 1, "Unforgettable living heritage village."),
            ("bob@example.com", "Gandikota Gorge & Forgotten Fort", 5, 1, "Breathtaking hidden canyon."),
            ("bob@example.com", "Old Manali & Vashisht Pine Trails", 4, 1, "Great pine trails above the crowds."),
            ("raouf@example.com", "Chowmahalla & Hidden Courtyard Walk", 5, 1, "Peaceful palaces and deep stories."),
        ]
        for email, dest_name, rating, liked, comment in seed_rows:
            if email in users and dest_name in dests:
                cursor.execute(
                    """
                    INSERT INTO feedback (user_id, destination_id, rating, liked, comment)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (users[email], dests[dest_name], rating, liked, comment),
                )

    # Generic CRUD helpers matching report Class Diagram
    def fetch_all(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def fetch_one(self, sql: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row else None

    def execute(self, sql: str, params: tuple = ()) -> int:
        with self.connect() as conn:
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.lastrowid

    def execute_rowcount(self, sql: str, params: tuple = ()) -> int:
        with self.connect() as conn:
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.rowcount
