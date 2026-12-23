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
