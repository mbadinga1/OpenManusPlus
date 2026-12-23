"""Récupère les commentaires récents Facebook (Page) et Instagram (compte
pro) via l'API Graph de Meta — gratuite, mais nécessite un token d'accès
(pas de clé API façon Yahoo/GitHub/BOAMP : il faut une Page Facebook, un
compte Instagram professionnel lié, et un token généré via Meta for
Developers — voir README.md).

Le fetch réseau (fetch_*) et le traitement (flatten_*) sont séparés pour
pouvoir tester le traitement avec des données réalistes sans avoir de vrai
token ici.
"""

import os
from dataclasses import dataclass

import requests

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"


@dataclass
class Comment:
    platform: str  # "facebook" ou "instagram"
    post_id: str
    post_caption: str
    comment_id: str
    author: str
    text: str
    created_time: str


def fetch_page_comments(page_id: str, access_token: str, limit: int = 10) -> dict:
    """Fetches recent Facebook Page posts with their comments.

    Args:
        page_id: Facebook Page ID.
        access_token: Valid Page access token with at least
            pages_read_engagement.
        limit: Maximum number of recent posts to fetch (each with up to
            25 comments).

    Returns:
        The raw parsed JSON response from the Graph API.

    Raises:
        requests.HTTPError: If Meta rejects the request (invalid token,
            missing permission, etc.).
    """
    resp = requests.get(
        f"{GRAPH_API_BASE}/{page_id}/feed",
        params={
            "fields": f"id,message,comments.limit(25){{id,message,from,created_time}}",
            "limit": limit,
            "access_token": access_token,
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def fetch_ig_comments(ig_business_id: str, access_token: str, limit: int = 10) -> dict:
    """Fetches recent Instagram media with their comments.

    Args:
        ig_business_id: Instagram professional account ID, linked to a
            Facebook Page.
        access_token: Valid access token (the same Page token used for
            Facebook covers the linked Instagram account).
        limit: Maximum number of recent media items to fetch (each with
            up to 25 comments).

    Returns:
        The raw parsed JSON response from the Graph API.

    Raises:
        requests.HTTPError: If Meta rejects the request.
    """
    resp = requests.get(
        f"{GRAPH_API_BASE}/{ig_business_id}/media",
        params={
            "fields": f"id,caption,comments.limit(25){{id,text,username,timestamp}}",
            "limit": limit,
            "access_token": access_token,
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def flatten_page_comments(raw: dict) -> list[Comment]:
    """Flattens a fetch_page_comments() response into a flat Comment list.

    Args:
        raw: The dict returned by fetch_page_comments().

    Returns:
        One Comment per comment found across all posts in the response,
        each carrying its parent post's caption for context.
    """
    out = []
    for post in raw.get("data", []):
        caption = post.get("message", "(sans texte)")
        for c in post.get("comments", {}).get("data", []):
            out.append(
                Comment(
                    platform="facebook",
                    post_id=post["id"],
                    post_caption=caption,
                    comment_id=c["id"],
                    author=c.get("from", {}).get("name", "?"),
                    text=c.get("message", ""),
                    created_time=c.get("created_time", ""),
                )
            )
    return out


def flatten_ig_comments(raw: dict) -> list[Comment]:
    """Flattens a fetch_ig_comments() response into a flat Comment list.

    Args:
        raw: The dict returned by fetch_ig_comments().

    Returns:
        One Comment per comment found across all media items in the
        response, each carrying its parent media's caption for context.
    """
    out = []
    for media in raw.get("data", []):
        caption = media.get("caption", "(sans légende)")
        for c in media.get("comments", {}).get("data", []):
            out.append(
                Comment(
                    platform="instagram",
                    post_id=media["id"],
                    post_caption=caption,
                    comment_id=c["id"],
                    author=c.get("username", "?"),
                    text=c.get("text", ""),
                    created_time=c.get("timestamp", ""),
                )
            )
    return out
