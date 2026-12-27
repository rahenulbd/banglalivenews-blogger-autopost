# বাংলা লাইভ নিউজ — ফ্রি GitHub Actions অটো-পোস্টার (Blogger + Style 2 Photocard + Facebook)

কোনো VPS বা ড্রপলেট খরচ ছাড়াই **১০০% ফ্রি GitHub Actions** দিয়ে প্রতি ঘণ্টায় স্বয়ংক্রিয়ভাবে:
1. **যুগান্তর (Jugantor), স্টার নিউজ (Star News), এনপিবি (NPB News), ঢাকা পোস্ট (Dhaka Post) ও এশিয়া পোস্ট (Asia Post)** থেকে নতুন সাধারণ সংবাদ সংগ্রহ করবে।
   - **৩-স্তরের কন্টেন্ট ফিল্টার:** কোনো পত্রিকার **নিজস্ব অনুসন্ধানী প্রতিবেদন, এক্সক্লুসিভ কনটেন্ট, মতামত (Opinion), কলাম (Column), সম্পাদকীয় বা সাক্ষাৎকার** স্বয়ংক্রিয়ভাবে বাদ দেবে — কেবল সাধারণ ফ্যাক্ট-ভিত্তিক সংবাদ নেবে।
2. Gemini AI দিয়ে ৪৫০–৬৫০ শব্দের ইউনিক বাংলা সংবাদ লিখবে।
3. **Style 2 (Minimal White Editorial)** ১০৮০×১০৮০ প্রফেশনাল ফটোকার্ড তৈরি করবে।
4. **Google Blogger**-এ সঠিক বাংলা ক্যাটাগরি লেবেলসহ (`জাতীয়`, `রাজনীতি`, `আন্তর্জাতিক`, `অর্থনীতি`, `খেলাধুলা`, `বিনোদন`, `শিক্ষা`, `স্বাস্থ্য`) পাবলিশ করবে।
5. **Facebook Page**-এ ফটোকার্ডটি ক্যাপশনসহ পোস্ট করবে এবং **প্রথম কমেন্টে নিউজ লিংক** দিয়ে দেবে।

---

## সেটআপ গাইড (৫ মিনিট)

### ধাপ ১: GitHub রিপোজিটরি তৈরি ও ফাইল আপলোড
1. GitHub-এ নতুন একটি **Private** রিপোজিটরি তৈরি করুন (যেমন: `banglalivenews-blogger-autopost`)।
2. এই ফোল্ডারের সব ফাইল (`.github/workflows/autopost.yml` সহ) রিপোজিটরিতে আপলোড/পুশ করুন।

### ধাপ ২: GitHub Secrets যোগ করুন
রিপোজিটরির **Settings → Secrets and variables → Actions → New repository secret**-এ গিয়ে নিচের Secret গুলো যোগ করুন:

| Secret Name | কোথা থেকে পাবেন |
| :--- | :--- |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) (ফ্রি) |
| `BLOGGER_BLOG_ID` | Blogger ড্যাশবোর্ডের URL থেকে (`blogID=...`) |
| `BLOGGER_CLIENT_ID` | Google Cloud Console → Blogger API v3 → OAuth Desktop Client |
| `BLOGGER_CLIENT_SECRET` | Google Cloud Console → OAuth Desktop Client |
| `BLOGGER_REFRESH_TOKEN` | আপনার পিসিতে `python get_blogger_token.py` রান করলেই পাওয়া যাবে |
| `FB_PAGE_ID` | আপনার Facebook Page-এর ID |
| `FB_PAGE_ACCESS_TOKEN` | Meta Graph API Explorer থেকে Long-Lived Page Access Token |
| `IMGBB_API_KEY` | [api.imgbb.com](https://api.imgbb.com/) থেকে ফ্রি API Key (ঐচ্ছিক, কিন্তু রেকমেন্ডেড) |

### ধাপ ৩: টেস্ট রান
রিপোজিটরির **Actions → Bangla Live News — Blogger & Facebook AutoPost → Run workflow** বাটনে ক্লিক করলেই প্রথম নিউজটি ব্লগার ও ফেসবুকে লাইভ হয়ে যাবে! এরপর থেকে প্রতি ঘণ্টায় স্বয়ংক্রিয়ভাবে চলবে।
