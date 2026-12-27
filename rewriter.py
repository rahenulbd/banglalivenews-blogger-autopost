"""Gemini AI Bengali newsroom rewriter with strict Layer-3 Editorial Gate
(rejects outlet-exclusive investigations, opinions, editorials, columns, and interviews).
"""

import json
import os
from google import genai
from google.genai import types

ALLOWED_CATEGORIES = [
    "জাতীয়",
    "রাজনীতি",
    "আন্তর্জাতিক",
    "অর্থনীতি",
    "খেলাধুলা",
    "বিনোদন",
    "শিক্ষা",
    "স্বাস্থ্য",
]


def rewrite_news_article(original_title: str, source_text: str) -> dict:
    """Validate general news eligibility and rewrite into an original editorial article + photocard metadata."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing.")

    client = genai.Client(api_key=api_key)

    prompt = f"""আপনি 'বাংলা লাইভ নিউজ' (banglalivenews.com)-এর সিনিয়র নিউজ এডিটর।

প্রথমে যাচাই করুন নিচের কনটেন্টটি কি সাধারণ ফ্যাক্ট-ভিত্তিক সংবাদ (general breaking/daily news), নাকি এটি কোনো পত্রিকার নিজস্ব অনুসন্ধানী প্রতিবেদন, এক্সক্লুসিভ কনটেন্ট, মতামত (Opinion), কলাম (Column), সম্পাদকীয় (Editorial), বা একান্ত সাক্ষাৎকার?

মূল শিরোনাম: {original_title}
মূল তথ্য:
{source_text}

কঠোর ফিল্টারিং নিয়ম:
- যদি এটি কোনো পত্রিকার নিজস্ব অনুসন্ধান (exclusive investigation), মতামত, কলাম, সম্পাদকীয়, বিশ্লেষণধর্মী ব্যক্তিগত লেখা, ফ্যাক্ট-চেক বা একান্ত সাক্ষাৎকার হয়, তাহলে অবশ্যই:
  "is_general_news": false এবং "skip_reason": "সংক্ষিপ্ত কারণ" রিটার্ন করবেন।
- কেবল সাধারণ জাতীয়, রাজনীতি, আন্তর্জাতিক, অর্থনীতি, খেলাধুলা, বিনোদন, শিক্ষা, স্বাস্থ্য বা দৈনন্দিন ঘটনার সংবাদ হলেই "is_general_news": true করবেন এবং নিচের সব ফিল্ড পূরণ করবেন:

1. is_general_news: true অথবা false
2. skip_reason: যদি false হয় তবে কারণ (true হলে "")
3. article_title: আকর্ষণীয় ও পেশাদার বাংলা সংবাদ শিরোনাম (সর্বোচ্চ ৯৫ অক্ষর)।
4. photocard_headline: ফটোকার্ডের জন্য সংক্ষিপ্ত, শক্তিশালী শিরোনাম (সর্বোচ্চ ৮৫ অক্ষর)।
5. highlight_phrase: photocard_headline-এর ভেতর থাকা ২-৪ শব্দের সবচেয়ে গুরুত্বপূর্ণ অংশ (যা লাল রঙে হাইলাইট হবে, অবশ্যই photocard_headline-এর ভেতর হুবহু থাকতে হবে)।
6. category: অবশ্যই নিচের তালিকা থেকে ঠিক ১টি নির্বাচন করুন: {", ".join(ALLOWED_CATEGORIES)}
7. article_html: ৪৫০-৬৫০ শব্দের বিস্তারিত, সুগঠিত ও ১০০% মৌলিক বাংলা প্রতিবেদন। এতে কেবল <p> এবং ২-৩টি <h2> সাব-হেডিং থাকবে। কোনো উৎস পত্রিকার নাম (যেমন যুগান্তর, ঢাকা পোস্ট, স্টার নিউজ, এনপিবি, এশিয়া পোস্ট) উল্লেখ করবেন না।
8. fb_caption: ফেসবুক পেজে ফটোকার্ডের সাথে দেওয়ার জন্য ২-৩ লাইনের আকর্ষণীয় বাংলা ক্যাপশন এবং ৩-৪টি প্রাসঙ্গিক বাংলা হ্যাশট্যাগ। শেষে লিখবেন: "বিস্তারিত পড়ুন কমেন্টের লিংকে 👇"

শুধুমাত্র বৈধ JSON রিটার্ন করুন।"""

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.4,
        ),
    )

    data = json.loads(response.text)
    if data.get("is_general_news") is not True:
        return {
            "is_general_news": False,
            "skip_reason": data.get("skip_reason", "Non-general/exclusive/opinion content"),
        }

    if data.get("category") not in ALLOWED_CATEGORIES:
        data["category"] = "জাতীয়"
    return data
