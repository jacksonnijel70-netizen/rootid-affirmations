"""Loopback-only test endpoint for future Assist integration; no actual device action."""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

ROUTE = "/home-assistant-webhook"
SLOTS = {"morning", "leaving", "arrival"}


def validate(received, expected, data):
    if not expected or not hmac.compare_digest(received.encode(), expected.encode()):
        return 401, {"error": "unauthorized"}
    try:
        event = json.loads(data)
        if not isinstance(event, dict) or set(event) != {"intent", "slot"}:
            raise ValueError()
        if event["intent"] != "affirmation" or event["slot"] not in SLOTS:
            raise ValueError()
    except (ValueError, TypeError):
        return 400, {"error": "only an affirmation slot is accepted"}
    return 202, {"accepted": True, "mode": "validation-only", "slot": event["slot"]}


def serve():
    token = os.environ.get("VOICE_BRIDGE_TOKEN", "")
    if len(token) < 24:
        raise SystemExit("Set a private VOICE_BRIDGE_TOKEN with 24+ characters")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != ROUTE:
                self.send_error(404)
                return
            self.connection.settimeout(4)
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = 0
            if not 1 <= n <= 1024:
                self.send_error(413)
                return
            scheme, _, received = self.headers.get("Authorization", "").partition(" ")
            code, doc = validate(received if scheme.lower() == "bearer" else "", token, self.rfile.read(n))
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(doc).encode())

    HTTPServer(("127.0.0.1", 8775), Handler).serve_forever()


if __name__ == "__main__":
    serve()
