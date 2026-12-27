"""Facebook Page Graph API Publisher (Photocard Post + First Comment News Link)."""

import os
import requests

GRAPH_API_VERSION = "v21.0"


def publish_photocard_to_facebook(
    photocard_path: str,
    caption: str,
    article_url: str,
) -> dict:
    """Upload Style 2 photocard to Facebook Page and add the article link as the 1st comment."""
    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    access_token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not (page_id and access_token):
        print("[facebook] FB_PAGE_ID or FB_PAGE_ACCESS_TOKEN not configured; skipping Facebook post.")
        return {"skipped": True}

    # 1. Upload photocard image to Page
    with open(photocard_path, "rb") as img_file:
        photo_resp = requests.post(
            f"https://graph.facebook.com/{GRAPH_API_VERSION}/{page_id}/photos",
            data={
                "caption": caption,
                "access_token": access_token,
                "published": "true",
            },
            files={"source": (os.path.basename(photocard_path), img_file, "image/jpeg")},
            timeout=45,
        )
    photo_resp.raise_for_status()
    photo_data = photo_resp.json()
    post_id = photo_data.get("post_id") or photo_data.get("id")

    # 2. Drop the live Blogger article link in the 1st comment (best for organic reach)
    comment_id = ""
    if post_id and article_url:
        comment_text = f"বিস্তারিত সংবাদ পড়ুন এখানে 👉 {article_url}"
        c_resp = requests.post(
            f"https://graph.facebook.com/{GRAPH_API_VERSION}/{post_id}/comments",
            data={
                "message": comment_text,
                "access_token": access_token,
            },
            timeout=25,
        )
        if c_resp.ok:
            comment_id = c_resp.json().get("id", "")
        else:
            print(f"[facebook] Warning: could not add 1st comment: {c_resp.text}")

    return {"post_id": post_id, "comment_id": comment_id}
