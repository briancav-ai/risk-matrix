"""Risk Matrix Dashboard server. Stdlib only: `python -m server.app` -> http://localhost:8000"""
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import config  # noqa: E402

config.load_env()
from server.connectors import gdrive, normalise, sample, sharepoint, slack  # noqa: E402

SOURCES = {"sample": sample, "sharepoint": sharepoint, "gdrive": gdrive}
PUBLIC = config.ROOT / "public"


def load_risks():
    name = config.get("RAID_SOURCE", "sample").lower()
    return name, normalise.rows_to_risks(SOURCES[name].fetch_rows())


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/risks":
            try:
                src, risks = load_risks()
                return self._json({"source": src, "risks": risks})
            except Exception as e:  # surface connector problems to the UI
                return self._json({"error": str(e)}, 502)
        f = (PUBLIC / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if PUBLIC not in f.parents or not f.is_file():
            return self._json({"error": "not found"}, 404)
        body = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/flag":
            return self._json({"error": "not found"}, 404)
        try:
            rid = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["id"]
            risk = next((r for r in load_risks()[1] if r["id"] == rid), None)  # re-read from source: never trust client data
            if not risk:
                return self._json({"error": f"{rid} not found"}, 404)
            self._json(slack.post(risk))
        except Exception as e:
            self._json({"error": str(e)}, 502)

    def log_message(self, fmt, *a):
        sys.stderr.write("%s\n" % (fmt % a))


if __name__ == "__main__":
    port = int(config.get("PORT", "8000"))
    print(f"Risk Matrix running on http://localhost:{port}  (source: {config.get('RAID_SOURCE', 'sample')})")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
