"""Automated unit & integration tests for Native Narrative."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from recommender import cosine_similarity, haversine_km


class NativeNarrativeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_tour.db"
        self.app = create_app(db_path=self.db_path, jwt_secret="unit-test-secret-key")
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def _login(self, email: str, password: str) -> dict:
        resp = self.client.post("/api/auth/login", json={"email": email, "password": password})
        self.assertEqual(resp.status_code, 200)
        return resp.get_json()

    def _auth_header(self, token: str) -> dict:
        return {"Authorization": f"Bearer {token}"}

    def test_health_and_seeded_destinations(self) -> None:
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload["status"], "ok")
        self.assertGreaterEqual(payload["destinations"], 18)

    def test_math_helpers(self) -> None:
        self.assertAlmostEqual(cosine_similarity({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0}), 1.0, places=5)
        self.assertAlmostEqual(cosine_similarity({"a": 1.0}, {"b": 1.0}), 0.0, places=5)
        dist = haversine_km(17.3616, 78.4747, 17.3833, 78.4011)
        self.assertTrue(5.0 < dist < 12.0)

    def test_signup_prevents_admin_escalation(self) -> None:
        resp = self.client.post(
            "/api/auth/signup",
            json={"name": "Eve", "email": "eve@test.com", "password": "password123", "role": "admin"},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.get_json()["user"]["role"], "user")

    def test_recommendation_engine_and_hidden_gems(self) -> None:
        resp = self.client.post(
            "/api/recommend",
            json={
                "interests": ["heritage", "culture"],
                "budget_level": "budget",
                "travel_type": "cultural",
                "location": "Odisha",
                "prefer_hidden_gems": True,
                "top_k": 5,
            },
        )
        self.assertEqual(resp.status_code, 200)
        results = resp.get_json()["results"]
        self.assertEqual(len(results), 5)
        self.assertIn("odisha", results[0]["state"].lower())
        self.assertGreater(results[0]["match_score"], 40.0)

    def test_tour_generation_guide_assignment_and_booking(self) -> None:
        auth = self._login("alice@example.com", "user123")
        headers = self._auth_header(auth["token"])

        gen = self.client.post("/api/generate-tour", json={"location": "Hyderabad"}, headers=headers)
        self.assertEqual(gen.status_code, 200)
        tour_data = gen.get_json()
        self.assertEqual(tour_data["guideAssigned"], "Zubair")
        self.assertGreaterEqual(len(tour_data["waypoints"]), 1)

        book = self.client.post("/api/tour/book", json={"tour_id": tour_data["tour_id"]}, headers=headers)
        self.assertEqual(book.status_code, 200)
        self.assertEqual(book.get_json()["status"], "Booked")

        guide_auth = self._login("zubair@tour.com", "guide123")
        guide_resp = self.client.get("/api/guide/tours", headers=self._auth_header(guide_auth["token"]))
        self.assertEqual(guide_resp.status_code, 200)
        ids = [t["id"] for t in guide_resp.get_json()]
        self.assertIn(tour_data["tour_id"], ids)

    def test_admin_endpoints_protected_and_crud(self) -> None:
        unauth = self.client.get("/api/admin/stats")
        self.assertEqual(unauth.status_code, 401)

        user_auth = self._login("alice@example.com", "user123")
        forbidden = self.client.get("/api/admin/stats", headers=self._auth_header(user_auth["token"]))
        self.assertEqual(forbidden.status_code, 403)

        admin_auth = self._login("admin@nativenarrative.com", "admin123")
        headers = self._auth_header(admin_auth["token"])

        stats = self.client.get("/api/admin/stats", headers=headers)
        self.assertEqual(stats.status_code, 200)
        self.assertGreaterEqual(stats.get_json()["activePackages"], 18)

        created = self.client.post(
            "/api/admin/destinations",
            json={
                "name": "Test Hidden Valley",
                "city": "TestCity",
                "state": "Telangana",
                "category": "nature",
                "description": "Quiet valley for testing.",
                "cultural_story": "Rich local lore passed down by elders.",
                "is_hidden_gem": True,
            },
            headers=headers,
        )
        self.assertEqual(created.status_code, 201)
        did = created.get_json()["id"]

        updated = self.client.put(
            f"/api/admin/destinations/{did}",
            json={"description": "Updated valley description."},
            headers=headers,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["description"], "Updated valley description.")

        deleted = self.client.delete(f"/api/admin/destinations/{did}", headers=headers)
        self.assertEqual(deleted.status_code, 200)

        csv_resp = self.client.get("/api/admin/export/tours", headers=headers)
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp.content_type)

    def test_contact_validation_and_static_security(self) -> None:
        bad = self.client.post("/api/contact", json={"name": "", "email": "bad", "message": ""})
        self.assertEqual(bad.status_code, 400)

        good = self.client.post(
            "/api/contact",
            json={"name": "Yash", "email": "yash@example.com", "phone": "9876543210", "subject": "Tour", "message": "Hello!"},
        )
        self.assertEqual(good.status_code, 201)

        traversal = self.client.get("/../app.py")
        self.assertIn(traversal.status_code, (403, 404))


if __name__ == "__main__":
    unittest.main()
