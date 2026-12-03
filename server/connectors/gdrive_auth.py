"""One-off helper to obtain a Google refresh token (read-only Sheets scope).

1. In Google Cloud Console: enable the Google Sheets API, create an OAuth client of type
   "Desktop app" (or Web with redirect http://localhost:8765), and note the client ID/secret.
2. Run:  python -m server.connectors.gdrive_auth
3. Copy the printed GOOGLE_REFRESH_TOKEN into .env.
"""
import secrets
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from server import config
from server.connectors.gdrive import TOKEN_URL, _post_form

PORT = 8765
REDIRECT = f"http://localhost:{PORT}"
SCOPE = "https://www.googleapis.com/auth/spreadsheets.readonly"


def main():
    config.load_env()
    cid, secret = config.get("GOOGLE_CLIENT_ID"), config.get("GOOGLE_CLIENT_SECRET")
    if not (cid and secret):
        raise SystemExit("Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env first")
    state = secrets.token_urlsafe(16)
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state})
    result = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state") == [state] and "code" in q:
                result["code"] = q["code"][0]
            self.send_response(200); self.send_header("Content-Type", "text/plain"); self.end_headers()
            self.wfile.write(b"Done. You can close this tab." if result else b"Authorisation failed.")

        def log_message(self, *a):
            pass

    print("Opening browser to authorise... if it doesn't open, visit:\n" + url)
    webbrowser.open(url)
    srv = HTTPServer(("127.0.0.1", PORT), H)
    while not result:
        srv.handle_request()
    tok = _post_form(TOKEN_URL, {"code": result["code"], "client_id": cid, "client_secret": secret,
                                 "redirect_uri": REDIRECT, "grant_type": "authorization_code"})
    if "refresh_token" not in tok:
        raise SystemExit("No refresh token returned; revoke the app at myaccount.google.com/permissions and retry")
    print("\nAdd to .env:\nGOOGLE_REFRESH_TOKEN=" + tok["refresh_token"])


if __name__ == "__main__":
    main()
