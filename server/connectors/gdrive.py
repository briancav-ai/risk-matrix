"""Google Drive connector: RAID log kept as a Google Sheet, read via Sheets API v4.

Auth, first match wins:
  1. GOOGLE_ACCESS_TOKEN                                  short-lived OAuth token (quick tests)
  2. GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET + GOOGLE_REFRESH_TOKEN
                                                          long-lived; get the refresh token with
                                                          `python -m server.connectors.gdrive_auth`
  3. GOOGLE_API_KEY                                       only for sheets shared "anyone with the link"
GOOGLE_SHEET_ID may be the bare ID or the full sheet URL.
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from server import config

TOKEN_URL = "https://oauth2.googleapis.com/token"
_cache = {"token": None, "expires": 0.0}


def sheet_id(value):
    m = re.search(r"/spreadsheets/d/([\w-]+)", value)
    return m.group(1) if m else value.strip()


def _post_form(url, fields):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode())
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def _access_token():
    if config.get("GOOGLE_ACCESS_TOKEN"):
        return config.get("GOOGLE_ACCESS_TOKEN")
    cid, secret, refresh = (config.get(k) for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"))
    if not (cid and secret and refresh):
        return None
    if _cache["token"] and time.time() < _cache["expires"] - 60:
        return _cache["token"]
    try:
        d = _post_form(TOKEN_URL, {"client_id": cid, "client_secret": secret,
                                   "refresh_token": refresh, "grant_type": "refresh_token"})
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Google rejected the refresh token (HTTP {e.code}); re-run gdrive_auth") from e
    _cache.update(token=d["access_token"], expires=time.time() + int(d.get("expires_in", 3600)))
    return _cache["token"]


def fetch_rows():
    sid = config.get("GOOGLE_SHEET_ID")
    if not sid:
        raise RuntimeError("Google Drive not configured: set GOOGLE_SHEET_ID")
    token, key = _access_token(), config.get("GOOGLE_API_KEY")
    if not (token or key):
        raise RuntimeError("Google Drive not configured: set GOOGLE_CLIENT_ID/SECRET/REFRESH_TOKEN (or GOOGLE_API_KEY for a public sheet)")
    rng = urllib.parse.quote(config.get("GOOGLE_SHEET_RANGE", "RAID Log!A1:Z1000"))
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{sheet_id(sid)}/values/{rng}"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    else:
        url += "?key=" + urllib.parse.quote(key)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            return json.load(r).get("values", [])
    except urllib.error.HTTPError as e:
        hint = {401: "token expired or invalid", 403: "no access to this sheet (share it with the authorised Google account)",
                404: "sheet not found, check GOOGLE_SHEET_ID", 400: "bad range, check the tab name in GOOGLE_SHEET_RANGE"}
        raise RuntimeError(f"Google Sheets error {e.code}: {hint.get(e.code, e.reason)}") from e
