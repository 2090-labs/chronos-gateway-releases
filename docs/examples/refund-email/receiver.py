"""The refund-email receiver from docs/self-host.md "Held side effects": the gateway POSTs each `refunds` effect
here once its change is approved; this checks the signature, drops a repeat by its Idempotency-Key, and mails it.

    pip install chronos-gateway
    EFFECTS_SECRET=... SMTP_HOST=localhost python3 receiver.py   # listens on :8088
"""
import json, os, smtplib
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, HTTPServer
from chronos_gateway import verify_signature

SECRET = os.environ["EFFECTS_SECRET"]  # the gateway's GATEWAY_EFFECTS_SECRET
seen = set()  # keep these in your own database in production: a restart must not send twice


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if not verify_signature(SECRET, self.headers.get("Chronos-Signature", ""), body):
            return self.answer(401, {"error": "not signed by the gateway"})
        key = self.headers["Idempotency-Key"]
        if key not in seen:
            p = json.loads(body)["payload"]  # what the agent wrote in NOTIFY ON MERGE refunds, '{...}'
            mail = EmailMessage()
            mail["From"], mail["To"], mail["Subject"] = "billing@example.com", p["to"], p["subject"]
            mail.set_content(p["body"])
            with smtplib.SMTP(os.environ.get("SMTP_HOST", "localhost")) as s:
                s.send_message(mail)  # fails: answer 500, the gateway tries again later
            seen.add(key)
        self.answer(200, {"sent": key})  # kept as the effect's receipt in GET /v1/effects

    def answer(self, status, out):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(out).encode())


HTTPServer(("", 8088), Receiver).serve_forever()
