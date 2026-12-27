"""Multi-source Bengali news fetcher (Jugantor, Star News, NPB, Dhaka Post, Asia Post)
with strict 2-layer exclusion of exclusive investigations, opinions, editorials, and columns.
"""

import html
import re
import xml.etree.ElementTree as ET
import feedparser
import requests
from bs4 import BeautifulSoup

# 5 Approved Sources (Prothom Alo & BBC Bangla removed)
NEWS_SOURCES = [
    {
        "name": "Asia Post",
        "type": "rss",
        "url": "https://asia-post.com/feed",
    },
    {
        "name": "Star News",
        "type": "news_sitemap",
        "url": "https://starnews.com.bd/news-sitemap.xml",
    },
    {
        "name": "NPB News",
        "type": "news_sitemap",
        "url": "https://npbnews.com/news-sitemap.xml",
    },
    {
        "name": "Jugantor",
        "type": "rss_with_fallback",
        "url": "https://www.jugantor.com/feed/rss.xml",
        "fallback_url": "https://news.google.com/rss/search?q=site:jugantor.com+when:1d&hl=bn&gl=BD&ceid=BD:bn",
    },
    {
        "name": "Dhaka Post",
        "type": "rss_with_fallback",
        "url": "https://www.dhakapost.com/rss.xml",
        "fallback_url": "https://news.google.com/rss/search?q=site:dhakapost.com+when:1d&hl=bn&gl=BD&ceid=BD:bn",
    },
]

# Layer 1: Blocked URL path segments (opinions, columns, investigations, exclusives, interviews)
BLOCKED_URL_SEGMENTS = [
    "/opinion",
    "/opinions",
    "/editorial",
    "/sub-editorial",
    "/column",
    "/columns",
    "/investigation",
    "/investigative",
    "/special",
    "/special-report",
    "/exclusive",
    "/interview",
    "/feature",
    "/features",
    "/blog",
    "/muktomot",
    "/motamot",
    "/sampadokiyo",
    "/open-page",
    "/fact-check",
    "/factcheck",
    "/analysis",
    "/chinta",
    "/kalam",
    "/perspective",
    "/views",
    "মতামত",
    "কলাম",
    "সম্পাদকীয়",
    "উপসম্পাদকীয়",
    "অনুসন্ধান",
    "বিশেষ-প্রতিবেদন",
    "সাক্ষাৎকার",
    "ফিচার",
]

# Layer 2: Blocked Bengali & English keywords in title, tags, or lead/byline
BLOCKED_KEYWORDS = [
    "মতামত",
    "সম্পাদকীয়",
    "উপসম্পাদকীয়",
    "মুক্তমত",
    "অভিমত",
    "কলাম",
    "নিজস্ব অনুসন্ধান",
    "অনুসন্ধানী প্রতিবেদন",
    "বিশেষ প্রতিবেদন",
    "এক্সক্লুসিভ",
    "সাক্ষাৎকার",
    "একান্ত সাক্ষাৎকার",
    "বিশ্লেষণ",
    "পর্যালোচনা",
    "ফিচার",
    "ফ্যাক্ট-চেক",
    "ফ্যাক্টচেক",
    "নিজস্ব কনটেন্ট",
    "যুগান্তর অনুসন্ধান",
    "যুগান্তর প্রতিবেদন",
    "ঢাকা পোস্ট অনুসন্ধান",
    "ঢাকা পোস্টের অনুসন্ধান",
    "স্টার নিউজ অনুসন্ধান",
    "এনপিবি অনুসন্ধান",
    "এশিয়া পোস্ট অনুসন্ধান",
    "opinion",
    "editorial",
    "column",
    "exclusive",
    "investigation",
    "investigative",
    "interview",
    "fact check",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "bn-BD,bn;q=0.9,en-US;q=0.8,en;q=0.7",
}


def is_excluded_content(url: str, title: str, extra_text: str = "") -> tuple[bool, str]:
    """Return (True, reason) if URL, title, or metadata indicates opinion/column/exclusive/investigation."""
    url_low = (url or "").lower()
    for seg in BLOCKED_URL_SEGMENTS:
        if seg in url_low:
            return True, f"blocked_url:{seg}"

    combined = f"{title} {extra_text}".lower()
    for kw in BLOCKED_KEYWORDS:
        if kw.lower() in combined:
            return True, f"blocked_keyword:{kw}"

    return False, ""


def extract_clean_article_image(soup: BeautifulSoup, page_url: str) -> str:
    """Prefer clean unbranded in-article photo over og:image (which often has competitor banners)."""
    from urllib.parse import urljoin

    skip_tokens = (
        "logo", "icon", "avatar", "banner", "og-image", "og_image", "share",
        "watermark", "placeholder", "default", "ads", "advert", "pixel",
        "gravatar", "emoji", "sprite", "svg", "gif", "1x1", "badge",
    )

    containers = (
        soup.select("article img, figure img, .featured-image img, .news-image img, .details-image img, .post-thumbnail img, main img")
        or soup.find_all("img")
    )
    for img in containers:
        src = (
            img.get("data-src")
            or img.get("data-lazy-src")
            or img.get("data-original")
            or img.get("src")
            or ""
        ).strip()
        if not src or src.startswith("data:"):
            continue
        full_src = urljoin(page_url, html.unescape(src))
        low = full_src.lower()
        if any(tok in low for tok in skip_tokens):
            continue
        w = img.get("width")
        if w and str(w).isdigit() and int(w) < 350:
            continue
        if any(ext in low for ext in (".jpg", ".jpeg", ".png", ".webp")):
            return full_src

    meta_img = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
    if meta_img and meta_img.get("content"):
        return html.unescape(meta_img["content"]).strip()
    return ""


def extract_article_details(url: str) -> dict:
    """Fetch article text, clean unbranded photo, and section/tag metadata from the source page."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20, allow_redirects=True)
        resp.raise_for_status()
        final_url = resp.url
        soup = BeautifulSoup(resp.text, "html.parser")

        clean_img = extract_clean_article_image(soup, final_url)

        meta_section = ""
        for prop in ("article:section", "article:tag", "news_keywords"):
            tag = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
            if tag and tag.get("content"):
                meta_section += " " + tag["content"]

        paragraphs = []
        for p in soup.find_all("p"):
            txt = p.get_text(" ", strip=True)
            if len(txt) >= 45:
                paragraphs.append(txt)

        body_text = "\n\n".join(paragraphs[:18])
        return {
            "final_url": final_url,
            "image_url": clean_img,
            "body_text": body_text,
            "meta_section": meta_section.strip(),
        }
    except Exception as exc:
        print(f"[sources] Failed extracting {url}: {exc}")
        return {"final_url": url, "image_url": "", "body_text": "", "meta_section": ""}


def parse_news_sitemap(sitemap_url: str, max_items: int = 12) -> list[dict]:
    """Parse Google News Sitemap XML (used by Star News & NPB News)."""
    items = []
    resp = requests.get(sitemap_url, headers=HEADERS, timeout=18)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    ns = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "news": "http://www.google.com/schemas/sitemap-news/0.9",
    }
    for url_el in root.findall("sm:url", ns)[:max_items]:
        loc_el = url_el.find("sm:loc", ns)
        title_el = url_el.find("news:news/news:title", ns)
        kw_el = url_el.find("news:news/news:keywords", ns)
        link = loc_el.text.strip() if (loc_el is not None and loc_el.text) else ""
        title = html.unescape(title_el.text.strip()) if (title_el is not None and title_el.text) else ""
        keywords = kw_el.text.strip() if (kw_el is not None and kw_el.text) else ""
        if link and title:
            items.append({"link": link, "title": title, "extra": keywords})
    return items


def parse_rss_entries(rss_url: str, max_items: int = 12) -> list[dict]:
    """Parse standard RSS/Atom feed entries."""
    resp = requests.get(rss_url, headers=HEADERS, timeout=18)
    resp.raise_for_status()
    feed = feedparser.parse(resp.content)
    items = []
    for entry in feed.entries[:max_items]:
        link = getattr(entry, "link", "").strip()
        title = html.unescape(getattr(entry, "title", "")).strip()
        # Strip trailing source suffix from Google News titles (e.g. " - Jugantor")
        title = re.sub(r"\s*[-–|]\s*(Jugantor|যুগান্তর|Dhaka Post|ঢাকা পোস্ট)\s*$", "", title, flags=re.IGNORECASE)
        cats = " ".join(t.get("term", "") for t in getattr(entry, "tags", []) if isinstance(t, dict))
        summary = BeautifulSoup(getattr(entry, "summary", ""), "html.parser").get_text(" ", strip=True)
        if link and title:
            items.append({"link": link, "title": title, "extra": cats, "summary": summary})
    return items


def fetch_fresh_candidates(published_urls: set, limit: int = 8) -> list[dict]:
    """Collect fresh, general factual news items from the 5 approved Bangladeshi portals."""
    candidates = []
    for src in NEWS_SOURCES:
        raw_items = []
        try:
            if src["type"] == "news_sitemap":
                raw_items = parse_news_sitemap(src["url"], max_items=12)
            elif src["type"] == "rss":
                raw_items = parse_rss_entries(src["url"], max_items=12)
            elif src["type"] == "rss_with_fallback":
                try:
                    raw_items = parse_rss_entries(src["url"], max_items=12)
                except Exception:
                    raw_items = parse_rss_entries(src["fallback_url"], max_items=12)
        except Exception as exc:
            print(f"[sources] Error fetching {src['name']}: {exc}")
            continue

        for entry in raw_items:
            link = entry["link"]
            title = entry["title"]
            extra = entry.get("extra", "")

            if link in published_urls:
                continue

            # Pre-fetch filter (URL + Title + RSS Tags)
            excluded, reason = is_excluded_content(link, title, extra)
            if excluded:
                print(f"[filter] Skipped ({src['name']}) [{reason}]: {title}")
                continue

            details = extract_article_details(link)
            final_url = details["final_url"]
            if final_url in published_urls:
                continue

            # Post-fetch filter (Final URL + Page section/tags + First 250 chars of lead)
            lead_snippet = (details["body_text"] or "")[:250]
            excluded2, reason2 = is_excluded_content(
                final_url, title, f"{extra} {details['meta_section']} {lead_snippet}"
            )
            if excluded2:
                print(f"[filter] Skipped after inspect ({src['name']}) [{reason2}]: {title}")
                continue

            image_url = details["image_url"]
            body_text = details["body_text"] or entry.get("summary", "")

            if not image_url or len(body_text) < 180:
                continue

            candidates.append(
                {
                    "source": src["name"],
                    "url": final_url,
                    "original_title": title,
                    "source_text": body_text[:4500],
                    "image_url": image_url,
                }
            )
            if len(candidates) >= limit:
                return candidates

    return candidates
