import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import app


class ActivityApiTests(unittest.TestCase):
    def setUp(self):
        self.activities = {
            "Chess Club": {
                "description": "Play chess",
                "schedule": "Fridays",
                "max_participants": 12,
                "participants": ["existing@example.com"],
            },
            "Art Club": {
                "description": "Make art",
                "schedule": "Wednesdays",
                "max_participants": 10,
                "participants": [],
            },
        }
        activities_patch = patch("src.app.activities", self.activities)
        activities_patch.start()
        self.addCleanup(activities_patch.stop)
        self.client = TestClient(app)

    def test_root_redirects_to_static_index(self):
        response = self.client.get("/", follow_redirects=False)

        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/static/index.html")
        index = self.client.get(response.headers["location"])
        self.assertEqual(index.status_code, 200)
        self.assertIn("text/html", index.headers["content-type"])
        self.assertIn("Mergington High School", index.text)

    def test_get_activities_returns_activity_details(self):
        response = self.client.get("/activities")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.activities)

    def test_signup_updates_only_the_selected_activity(self):
        response = self.client.post(
            "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "Signed up new@example.com for Chess Club")
        activities = self.client.get("/activities").json()
        self.assertEqual(activities["Chess Club"]["participants"], ["existing@example.com", "new@example.com"])
        self.assertEqual(activities["Art Club"]["participants"], [])

    def test_signup_allows_participant_in_a_different_activity(self):
        response = self.client.post(
            "/activities/Art%20Club/signup", params={"email": "existing@example.com"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.activities["Art Club"]["participants"], ["existing@example.com"])
        self.assertEqual(self.activities["Chess Club"]["participants"], ["existing@example.com"])

    def test_duplicate_signup_is_rejected_without_changing_participants(self):
        response = self.client.post(
            "/activities/Chess%20Club/signup", params={"email": "existing@example.com"}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Student already signed up for this activity")
        self.assertEqual(self.activities["Chess Club"]["participants"], ["existing@example.com"])

    def test_signup_for_unknown_activity_is_rejected(self):
        response = self.client.post(
            "/activities/Unknown/signup", params={"email": "new@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")
        self.assertEqual(self.activities["Chess Club"]["participants"], ["existing@example.com"])
        self.assertEqual(self.activities["Art Club"]["participants"], [])

    def test_signup_and_unregister_require_email(self):
        for method in ("POST", "DELETE"):
            with self.subTest(method=method):
                response = self.client.request(method, "/activities/Chess%20Club/signup")
                self.assertEqual(response.status_code, 422)
                self.assertEqual(self.activities["Chess Club"]["participants"], ["existing@example.com"])


if __name__ == "__main__":
    unittest.main()
