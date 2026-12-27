"""Bangla Live News — Free GitHub Actions Blogger + Facebook Photocard Auto-Publisher."""

import json
import os
import tempfile
from dotenv import load_dotenv

from sources import fetch_fresh_candidates
from rewriter import rewrite_news_article
from photocard import render_photocard_jpg
from blogger_publisher import upload_image_to_imgbb, publish_to_blogger
from facebook_publisher import publish_photocard_to_facebook

STATE_PATH = os.path.join(os.path.dirname(__file__), "state", "published.json")


def load_state() -> dict:
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"published_urls": [], "published_titles": []}


def save_state(state: dict) -> None:
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    # Keep latest 1000 items to keep repo history lightweight
    state["published_urls"] = state["published_urls"][-1000:]
    state["published_titles"] = state["published_titles"][-1000:]
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def load_bundle_secret() -> None:
    """Support single bundled GitHub secret (BanglaLiveNews) with KEY = VALUE lines."""
    bundle = os.environ.get("BANGLALIVENEWS_BUNDLE", "")
    for line in bundle.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if key and val and not os.environ.get(key):
            os.environ[key] = val


def main() -> None:
    load_dotenv()
    load_bundle_secret()

    max_posts = int(os.environ.get("MAX_POSTS_PER_RUN", "1"))
    site_name = os.environ.get("SITE_NAME", "বাংলা লাইভ নিউজ")
    site_domain = os.environ.get("SITE_DOMAIN", "banglalivenews.com")

    state = load_state()
    published_urls = set(state.get("published_urls", []))

    print(f"[main] Fetching fresh Bengali news candidates (max_posts={max_posts})...")
    candidates = fetch_fresh_candidates(published_urls, limit=max_posts * 3)
    if not candidates:
        print("[main] No fresh unpublished news found in this cycle.")
        return

    published_count = 0
    for item in candidates:
        if published_count >= max_posts:
            break

        print(f"\n[main] Processing ({item['source']}): {item['original_title']}")
        try:
            # 1. AI Editorial Gate + Rewrite (rejects opinions, columns, exclusive investigations)
            rewritten = rewrite_news_article(item["original_title"], item["source_text"])
            if not rewritten.get("is_general_news", False):
                print(f"[ai-filter] Skipped ({item['source']}): {rewritten.get('skip_reason')}")
                state["published_urls"].append(item["url"])
                save_state(state)
                continue

            article_title = rewritten["article_title"]
            pc_headline = rewritten["photocard_headline"]
            hl_phrase = rewritten.get("highlight_phrase", "")
            category = rewritten["category"]
            article_html = rewritten["article_html"]
            fb_caption = rewritten["fb_caption"]

            # 2. Render Style 2 Minimal White Photocard (1080x1080 JPG)
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf:
                card_path = tf.name

            try:
                clean_photo_bytes = render_photocard_jpg(
                    image_url=item["image_url"],
                    category=category,
                    headline=pc_headline,
                    highlight_phrase=hl_phrase,
                    output_path=card_path,
                    site_name=site_name,
                    site_domain=site_domain,
                )

                # 3. Upload Clean Featured Image to ImgBB (fallback to clean source URL)
                hosted_img_url = ""
                try:
                    hosted_img_url = upload_image_to_imgbb(clean_photo_bytes)
                except Exception as img_exc:
                    print(f"[main] ImgBB upload skipped/failed ({img_exc}), using clean URL.")
                featured_url = hosted_img_url or item["image_url"]

                # 4. Publish Full Article to Google Blogger
                live_post_url = publish_to_blogger(
                    title=article_title,
                    article_html=article_html,
                    category=category,
                    featured_image_url=featured_url,
                )
                print(f"[blogger] Published [{category}]: {live_post_url}")

                # 5. Post Style 2 Photocard to Facebook Page + 1st Comment Link
                fb_result = publish_photocard_to_facebook(
                    photocard_path=card_path,
                    caption=fb_caption,
                    article_url=live_post_url,
                )
                print(f"[facebook] Result: {fb_result}")

            finally:
                if os.path.exists(card_path):
                    os.remove(card_path)

            # 6. Record published URL so it's never duplicated
            state["published_urls"].append(item["url"])
            state["published_titles"].append(article_title)
            save_state(state)
            published_count += 1

        except Exception as exc:
            print(f"[main] Error processing article '{item['original_title']}': {exc}")

    print(f"\n[main] Completed run. Total published: {published_count}")


if __name__ == "__main__":
    main()
