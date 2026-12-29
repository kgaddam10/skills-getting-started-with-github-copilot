import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.activities = {
            "Chess Club": {"participants": ["a@example.com", "b@example.com", "a@example.com"]},
            "Art Club": {"participants": ["a@example.com"]},
        }
        self.activities_patch = patch("src.app.activities", self.activities)
        self.activities_patch.start()
        self.addCleanup(self.activities_patch.stop)
        self.client = TestClient(app)

    def test_unregister_removes_all_matching_entries_only_from_selected_activity(self):
        response = self.client.delete("/activities/Chess%20Club/signup", params={"email": "a@example.com"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.activities["Chess Club"]["participants"], ["b@example.com"])
        self.assertEqual(self.activities["Art Club"]["participants"], ["a@example.com"])
        self.assertEqual(self.client.get("/activities").json()["Chess Club"]["participants"], ["b@example.com"])

    def test_missing_activity_and_participant_return_404(self):
        for activity, email in [("Unknown", "a@example.com"), ("Chess Club", "missing@example.com")]:
            with self.subTest(activity=activity, email=email):
                response = self.client.delete(f"/activities/{activity}/signup", params={"email": email})
                self.assertEqual(response.status_code, 404)
        self.assertEqual(len(self.activities["Chess Club"]["participants"]), 3)


if __name__ == "__main__":
    unittest.main()
