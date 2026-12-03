"""SharePoint / OneDrive connector via Microsoft Graph.

Reads the used range of a worksheet in an Excel RAID log stored in SharePoint.
Auth: MS_ACCESS_TOKEN, or client-credentials (tenant/client/secret; app needs Files.Read.All / Sites.Read.All).
"""
import json
import urllib.parse
import urllib.request
from server import config

GRAPH = "https://graph.microsoft.com/v1.0"


def _token():
    if config.get("MS_ACCESS_TOKEN"):
        return config.get("MS_ACCESS_TOKEN")
    tenant, cid, secret = (config.get(k) for k in ("MS_TENANT_ID", "MS_CLIENT_ID", "MS_CLIENT_SECRET"))
    if not (tenant and cid and secret):
        raise RuntimeError("SharePoint not configured: set MS_ACCESS_TOKEN or MS_TENANT_ID/MS_CLIENT_ID/MS_CLIENT_SECRET")
    data = urllib.parse.urlencode({
        "client_id": cid, "client_secret": secret, "grant_type": "client_credentials",
        "scope": "https://graph.microsoft.com/.default"}).encode()
    req = urllib.request.Request(f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token", data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["access_token"]


def fetch_rows():
    item = config.get("MS_DRIVE_ITEM_PATH")
    if not item:
        raise RuntimeError("Set MS_DRIVE_ITEM_PATH, e.g. /sites/{site-id}/drive/items/{item-id}")
    sheet = urllib.parse.quote(config.get("MS_WORKSHEET", "RAID Log"))
    url = f"{GRAPH}{item}/workbook/worksheets('{sheet}')/usedRange(valuesOnly=true)?$select=values"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {_token()}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["values"]
