import os
import tempfile
import unittest
from urllib.error import URLError
from unittest.mock import patch

from app import create_app


class QuoteAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "quotes.db")
        self.app = create_app(
            {"TESTING": True, "DATABASE": self.database_path}
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_quote_endpoint_returns_external_quote(self):
        quote = {"quote": "Keep looking up.", "author": "A. Writer"}
        with patch("app.fetch_random_quote", return_value=quote):
            response = self.client.get("/api/quote")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), quote)

    def test_quote_endpoint_reports_upstream_failure(self):
        with patch("app.fetch_random_quote", side_effect=URLError("offline")):
            response = self.client.get("/api/quote")

        self.assertEqual(response.status_code, 502)
        self.assertIn("error", response.get_json())

    def test_save_history_and_restart_persistence(self):
        response = self.client.post(
            "/api/save-quote",
            json={"quote": "Keep looking up.", "author": "A. Writer"},
        )

        self.assertEqual(response.status_code, 201)
        saved = response.get_json()
        self.assertEqual(saved["quote"], "Keep looking up.")
        self.assertEqual(saved["author"], "A. Writer")
        self.assertTrue(saved["created_at"])

        restarted_app = create_app(
            {"TESTING": True, "DATABASE": self.database_path}
        )
        history = restarted_app.test_client().get("/api/history").get_json()
        self.assertEqual(len(history["quotes"]), 1)
        self.assertEqual(history["quotes"][0]["id"], saved["id"])

    def test_save_requires_quote_and_author(self):
        response = self.client.post("/api/save-quote", json={"quote": "Only a quote"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_delete_clears_history(self):
        self.client.post(
            "/api/save-quote",
            json={"quote": "A saved thought.", "author": "A. Writer"},
        )

        response = self.client.delete("/api/history")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/history").get_json()["quotes"], [])


if __name__ == "__main__":
    unittest.main()