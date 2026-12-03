import io
import json
import os
import unittest
import urllib.error
from unittest import mock

from server.connectors import gdrive, normalise

ENV = ("GOOGLE_SHEET_ID", "GOOGLE_ACCESS_TOKEN", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET",
       "GOOGLE_REFRESH_TOKEN", "GOOGLE_API_KEY", "GOOGLE_SHEET_RANGE")


def resp(obj):
    return io.BytesIO(json.dumps(obj).encode())


class GDriveTests(unittest.TestCase):
    def setUp(self):
        for k in ENV:
            os.environ.pop(k, None)
        gdrive._cache.update(token=None, expires=0.0)

    def test_sheet_id_from_url(self):
        self.assertEqual(gdrive.sheet_id("https://docs.google.com/spreadsheets/d/abc-123_X/edit#gid=0"), "abc-123_X")
        self.assertEqual(gdrive.sheet_id("abc123"), "abc123")

    def test_not_configured(self):
        with self.assertRaisesRegex(RuntimeError, "GOOGLE_SHEET_ID"):
            gdrive.fetch_rows()
        os.environ["GOOGLE_SHEET_ID"] = "x"
        with self.assertRaisesRegex(RuntimeError, "REFRESH_TOKEN"):
            gdrive.fetch_rows()

    def test_refresh_token_flow_and_caching(self):
        os.environ.update(GOOGLE_SHEET_ID="sid", GOOGLE_CLIENT_ID="c", GOOGLE_CLIENT_SECRET="s", GOOGLE_REFRESH_TOKEN="r")
        calls = []

        def fake(req, timeout=0):
            calls.append(req.full_url)
            if req.full_url == gdrive.TOKEN_URL:
                return resp({"access_token": "tok", "expires_in": 3600})
            self.assertEqual(req.get_header("Authorization"), "Bearer tok")
            return resp({"values": [["ID"], ["R-1"]]})

        with mock.patch("urllib.request.urlopen", fake):
            self.assertEqual(gdrive.fetch_rows(), [["ID"], ["R-1"]])
            gdrive.fetch_rows()
        self.assertEqual(sum(u == gdrive.TOKEN_URL for u in calls), 1)  # token cached

    def test_api_key_for_public_sheet(self):
        os.environ.update(GOOGLE_SHEET_ID="sid", GOOGLE_API_KEY="k")
        seen = []
        with mock.patch("urllib.request.urlopen", lambda req, timeout=0: (seen.append(req), resp({}))[1]):
            self.assertEqual(gdrive.fetch_rows(), [])
        self.assertIn("key=k", seen[0].full_url)
        self.assertIsNone(seen[0].get_header("Authorization"))

    def test_friendly_http_errors(self):
        os.environ.update(GOOGLE_SHEET_ID="sid", GOOGLE_ACCESS_TOKEN="t")
        err = urllib.error.HTTPError("u", 403, "Forbidden", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaisesRegex(RuntimeError, "share it"):
                gdrive.fetch_rows()

    def test_sheet_values_normalise(self):
        rows = [["ID", "Type", "Description", "Impact", "Probability"], ["R-1", "Risk", "d", "5", "4"],
                ["R-2", "Issue", "x", "3", "3"], ["R-3", "Risk", "y", "9", "1"]]
        self.assertEqual([r["id"] for r in normalise.rows_to_risks(rows)], ["R-1"])


if __name__ == "__main__":
    unittest.main()
