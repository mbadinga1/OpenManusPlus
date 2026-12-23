"""Sends outbound WhatsApp messages via Meta's Cloud API.

Free tier, no browser involved: a single authenticated POST to
graph.facebook.com. The inbound side (receiving messages) is handled
separately in whatsapp_webhook.py, since Meta delivers those by webhook,
not by a request this script makes.
"""

import argparse
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"


def send_text_message(phone_number_id: str, access_token: str, to: str, body: str) -> dict:
    """Sends a free-form text message through the WhatsApp Cloud API.

    Meta only allows a free-form reply within 24 hours of the user's last
    message (the "customer service window"); outside that window, only a
    pre-approved template message is allowed. This function does not check
    the window itself — Meta's API returns an explicit error if it is
    closed, and that error is not swallowed here.

    Args:
        phone_number_id: The WhatsApp Business phone number ID (not the
            phone number itself) configured in Meta for Developers.
        access_token: A valid Cloud API access token for that number.
        to: Recipient's phone number in international format, digits only
            (e.g. "33612345678").
        body: Message text to send.

    Returns:
        The parsed JSON response from the Cloud API.

    Raises:
        requests.HTTPError: If Meta rejects the request (invalid token,
            closed customer-service window, invalid recipient, etc.).
    """
    resp = requests.post(
        f"{GRAPH_API_BASE}/{phone_number_id}/messages",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": body},
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    """Sends one WhatsApp text message from the CLI, for manual testing."""
    load_dotenv(Path(__file__).parent / ".env")
    parser = argparse.ArgumentParser(description="Envoyer un message WhatsApp (test manuel)")
    parser.add_argument("--to", required=True, help="Numéro destinataire, format international sans + (ex. 33612345678)")
    parser.add_argument("--message", required=True)
    args = parser.parse_args()

    phone_number_id = os.environ.get("WHATSAPP_PHONE_NUMBER_ID")
    access_token = os.environ.get("WHATSAPP_ACCESS_TOKEN")
    if not phone_number_id or not access_token:
        raise SystemExit("WHATSAPP_PHONE_NUMBER_ID et WHATSAPP_ACCESS_TOKEN requis dans community_agent/.env")

    result = send_text_message(phone_number_id, access_token, args.to, args.message)
    print(result)


if __name__ == "__main__":
    main()
