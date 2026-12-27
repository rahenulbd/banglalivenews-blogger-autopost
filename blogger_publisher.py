"""Google Blogger API v3 Publisher + ImgBB Free Image Uploader."""

import base64
import os
import requests


def upload_image_to_imgbb(image_bytes: bytes) -> str:
    """Upload clean featured image to ImgBB (free) and return permanent HTTPS URL."""
    api_key = os.environ.get("IMGBB_API_KEY", "").strip()
    if not api_key:
        return ""

    resp = requests.post(
        "https://api.imgbb.com/1/upload",
        data={
            "key": api_key,
            "image": base64.b64encode(image_bytes).decode("ascii"),
        },
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()
    return payload.get("data", {}).get("url", "")


def get_blogger_access_token() -> str:
    """Exchange OAuth2 refresh token for a fresh Blogger access token."""
    client_id = os.environ.get("BLOGGER_CLIENT_ID", "").strip()
    client_secret = os.environ.get("BLOGGER_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("BLOGGER_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError("Missing BLOGGER_CLIENT_ID / BLOGGER_CLIENT_SECRET / BLOGGER_REFRESH_TOKEN.")

    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def publish_to_blogger(
    title: str,
    article_html: str,
    category: str,
    featured_image_url: str,
) -> str:
    """Publish formatted news article with featured photo and Bengali Label to Blogger."""
    blog_id = os.environ.get("BLOGGER_BLOG_ID", "").strip()
    if not blog_id:
        raise RuntimeError("BLOGGER_BLOG_ID is missing.")

    access_token = get_blogger_access_token()

    hero_block = ""
    if featured_image_url:
        hero_block = (
            f'<figure style="margin:0 0 22px 0;">'
            f'<img src="{featured_image_url}" alt="{title}" '
            f'style="width:100%;height:auto;border-radius:3px;display:block;"/>'
            f"</figure>\n"
        )

    full_html = hero_block + article_html

    resp = requests.post(
        f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={
            "kind": "blogger#post",
            "title": title,
            "content": full_html,
            "labels": [category],
        },
        timeout=30,
    )
    resp.raise_for_status()
    post_data = resp.json()
    return post_data.get("url", "")
