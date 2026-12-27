"""Style 2: Minimal White Editorial 1080x1080 Photocard Renderer (Playwright Chromium)."""

import base64
import datetime
import html
import os
import tempfile
import requests
from playwright.sync_api import sync_playwright

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
BN_MONTHS = [
    "", "জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন",
    "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"
}


def bengali_today_bd() -> str:
    """Return today's date in Asia/Dhaka (UTC+6) in Bengali."""
    bd_tz = datetime.timezone(datetime.timedelta(hours=6))
    now = datetime.datetime.now(bd_tz)
    day = str(now.day).translate(BN_DIGITS)
    month = BN_MONTHS[now.month]
    year = str(now.year).translate(BN_DIGITS)
    return f"{day} {month} {year}"


def download_image_as_data_uri(image_url: str) -> tuple[str, bytes]:
    """Download clean source photo and return (base64 data URI, raw bytes)."""
    resp = requests.get(image_url, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "image/jpeg").split(";")[0].strip()
    if not content_type.startswith("image/"):
        content_type = "image/jpeg"
    b64 = base64.b64encode(resp.content).decode("ascii")
    return f"data:{content_type};base64,{b64}", resp.content


def build_style2_html(
    photo_data_uri: str,
    category: str,
    headline: str,
    highlight_phrase: str = "",
    site_name: str = "বাংলা লাইভ নিউজ",
    site_domain: str = "banglalivenews.com",
) -> str:
    """Build exact Style 2 (Minimal White Newspaper Editorial) 1080x1080 HTML."""
    safe_cat = html.escape(category or "জাতীয়")
    safe_headline = html.escape(headline)
    safe_hl = html.escape(highlight_phrase.strip()) if highlight_phrase else ""

    if safe_hl and safe_hl in safe_headline:
        headline_html = safe_headline.replace(safe_hl, f'<span class="hl">{safe_hl}</span>', 1)
    else:
        headline_html = safe_headline

    # Auto-scale font size cleanly for longer headlines
    h_len = len(headline)
    if h_len <= 55:
        font_size = 54
    elif h_len <= 78:
        font_size = 48
    else:
        font_size = 42

    today_bn = bengali_today_bd()

    return f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&family=Noto+Serif+Bengali:wght@600;700;800&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px;
    height: 1080px;
    overflow: hidden;
    font-family: 'Hind Siliguri', 'Noto Sans Bengali', sans-serif;
    background: #ffffff;
  }}
  .card {{
    width: 1080px;
    height: 1080px;
    display: flex;
    flex-direction: column;
    background: #ffffff;
    border-top: 10px solid #c8102e;
  }}
  .photo-area {{
    position: relative;
    width: 100%;
    height: 590px;
    overflow: hidden;
    background: #f3f4f6;
  }}
  .photo-area img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 22%;
  }}
  .cat-tag {{
    position: absolute;
    left: 54px;
    bottom: 0;
    background: #c8102e;
    color: #ffffff;
    font-size: 24px;
    font-weight: 700;
    padding: 8px 24px;
  }}
  .body-area {{
    flex: 1;
    padding: 38px 54px 38px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .headline {{
    font-family: 'Noto Serif Bengali', 'Noto Serif', serif;
    font-size: {font_size}px;
    font-weight: 700;
    line-height: 1.35;
    color: #111111;
  }}
  .headline .hl {{
    color: #c8102e;
  }}
  .footer-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-top: 22px;
    border-top: 2px solid #e5e7eb;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .brand-mark {{
    width: 8px;
    height: 36px;
    background: #c8102e;
  }}
  .brand-text {{
    display: flex;
    flex-direction: column;
  }}
  .brand-name {{
    font-family: 'Noto Serif Bengali', serif;
    font-size: 28px;
    font-weight: 700;
    color: #111111;
    line-height: 1.1;
  }}
  .brand-meta {{
    font-size: 19px;
    color: #6b7280;
    margin-top: 3px;
  }}
  .cta {{
    font-size: 21px;
    font-weight: 700;
    color: #111111;
    border: 2px solid #111111;
    padding: 8px 20px;
    border-radius: 3px;
  }}
</style>
</head>
<body>
  <div class="card">
    <div class="photo-area">
      <img src="{photo_data_uri}" alt="">
      <div class="cat-tag">{safe_cat}</div>
    </div>
    <div class="body-area">
      <h1 class="headline">{headline_html}</h1>
      <div class="footer-bar">
        <div class="brand">
          <span class="brand-mark"></span>
          <div class="brand-text">
            <span class="brand-name">{html.escape(site_name)}</span>
            <span class="brand-meta">{today_bn} &bull; {html.escape(site_domain)}</span>
          </div>
        </div>
        <div class="cta">বিস্তারিত কমেন্টে &rarr;</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def render_photocard_jpg(
    image_url: str,
    category: str,
    headline: str,
    highlight_phrase: str,
    output_path: str,
    site_name: str = "বাংলা লাইভ নিউজ",
    site_domain: str = "banglalivenews.com",
) -> bytes:
    """Render Style 2 1080x1080 photocard to JPG and also return the raw clean source photo bytes."""
    photo_uri, raw_photo_bytes = download_image_as_data_uri(image_url)
    html_doc = build_style2_html(
        photo_data_uri=photo_uri,
        category=category,
        headline=headline,
        highlight_phrase=highlight_phrase,
        site_name=site_name,
        site_domain=site_domain,
    )

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_doc)
        tmp_html = tf.name

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1080, "height": 1080}, device_scale_factor=1)
            page.goto(f"file://{os.path.abspath(tmp_html)}", wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=output_path, type="jpeg", quality=92)
            browser.close()
    finally:
        if os.path.exists(tmp_html):
            os.remove(tmp_html)

    return raw_photo_bytes
