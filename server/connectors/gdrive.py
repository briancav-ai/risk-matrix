"""Google Drive connector: RAID log kept as a Google Sheet, read via Sheets API v4.
Auth: GOOGLE_ACCESS_TOKEN (OAuth, scope spreadsheets.readonly)."""
import json
import urllib.parse
import urllib.request
from server import config


def fetch_rows():
    sid, token = config.get("GOOGLE_SHEET_ID"), config.get("GOOGLE_ACCESS_TOKEN")
    if not (sid and token):
        raise RuntimeError("Google Drive not configured: set GOOGLE_SHEET_ID and GOOGLE_ACCESS_TOKEN")
    rng = urllib.parse.quote(config.get("GOOGLE_SHEET_RANGE", "RAID Log!A1:Z1000"))
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{sid}/values/{rng}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("values", [])
