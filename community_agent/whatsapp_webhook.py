"""Receives inbound WhatsApp messages from Meta's Cloud API webhook.

Unlike Facebook/Instagram (a periodic fetch), WhatsApp is push-based: Meta
calls a public URL on this server whenever a message arrives. This module
is the server Meta calls — it must run continuously on a reachable host
(the tower, not this sandbox) with a real public URL and a verified
WhatsApp Business phone number.

Two things Meta requires, both implemented here:
    1. Verification handshake (GET): Meta calls the webhook URL once with
       hub.mode, hub.verify_token and hub.challenge query params to confirm
       ownership before sending real traffic.
    2. Signature check (POST): every delivery carries an
       X-Hub-Signature-256 header, an HMAC-SHA256 of the raw request body
       keyed with the Meta app secret. A message is only trusted if this
       matches — anyone who does not know the app secret cannot forge
       deliveries.
"""

import hashlib
import hmac
import json
import os
from pathlib import Path

from flask import Flask, request

from community_agent.report import save_report

app = Flask(__name__)

VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
APP_SECRET = os.environ.get("WHATSAPP_APP_SECRET", "")


def verify_signature(raw_body: bytes, signature_header: str, app_secret: str) -> bool:
    """Checks a WhatsApp webhook delivery's X-Hub-Signature-256 header.

    Args:
        raw_body: The exact, unparsed request body bytes Meta sent. Must be
            the raw bytes, not a re-serialized copy — any difference (key
            order, whitespace) changes the hash and breaks verification.
        signature_header: The value of the X-Hub-Signature-256 header, in
            the form "sha256=<hex digest>".
        app_secret: The Meta app secret configured for this app.

    Returns:
        True if the signature matches, False otherwise (including when the
        header is missing or malformed).
    """
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    provided = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, provided)


def extract_messages(payload: dict) -> list[dict]:
    """Pulls the individual inbound messages out of a webhook payload.

    Meta's payload nests messages under entry -> changes -> value ->
    messages, with the sender's display name available in a parallel
    "contacts" list keyed by the same wa_id. This flattens that into a
    simple list, matching each message to its sender's name when present.

    Args:
        payload: The parsed JSON body of a WhatsApp webhook POST.

    Returns:
        A list of dicts with keys "from", "name", "type", "text" and
        "timestamp". Non-text messages (image, audio, ...) still appear,
        with "text" set to None.
    """
    out = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            contacts_by_wa_id = {c["wa_id"]: c.get("profile", {}).get("name", "?") for c in value.get("contacts", [])}
            for msg in value.get("messages", []):
                out.append(
                    {
                        "from": msg.get("from"),
                        "name": contacts_by_wa_id.get(msg.get("from"), "?"),
                        "type": msg.get("type"),
                        "text": msg.get("text", {}).get("body") if msg.get("type") == "text" else None,
                        "timestamp": msg.get("timestamp"),
                    }
                )
    return out


@app.get("/webhook")
def handshake():
    """Answers Meta's one-time webhook verification handshake.

    Returns:
        The hub.challenge value with HTTP 200 if hub.verify_token matches
        WHATSAPP_VERIFY_TOKEN, otherwise an HTTP 403.
    """
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge", "")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Forbidden", 403


@app.post("/webhook")
def receive():
    """Receives and logs inbound WhatsApp messages.

    Rejects the delivery with HTTP 403 if the signature does not match.
    On success, extracts the messages and saves them as a report — it does
    not reply or act on them; drafting a reply is a separate, deliberate
    step (see draft_replies.py), never automatic from this endpoint.

    Returns:
        "OK" with HTTP 200 on success, "Forbidden" with HTTP 403 on a bad
        signature.
    """
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(request.get_data(), signature, APP_SECRET):
        return "Forbidden", 403

    payload = request.get_json(force=True)
    messages = extract_messages(payload)
    if messages:
        body = "\n".join(f"- **{m['name']}** ({m['from']}, {m['type']}) : {m['text']}" for m in messages)
        save_report("whatsapp_inbound", "Messages WhatsApp reçus", body)
    return "OK", 200


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 8080)))
