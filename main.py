import feedparser, requests, json, sys, os
from datetime import datetime, timedelta, timezone

# YOUR SETTINGS
FEEDS = [
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://cointelegraph.com/rss",
    "https://decrypt.co/feed",
    "https://www.theblock.co/rss.xml",
    "https://blog.huma.finance/rss.xml",
    "https://huma.finance/blog/",
    "https://coinmarketcap.com/cmc-ai/huma-finance/latest-updates/",
    "https://www.coingecko.com/en/coins/huma-finance",
    "https://www.coinlore.com/coin/huma-finance/news",
    "https://coinpaprika.com/coin/huma-finance",
    "https://x.com/humafinance",
    "https://x.com/HumaFdn",
]
KEYWORDS = ["huma", "huma finance", "humafinance"]
CUTOFF_HOURS = 48

# 1. FETCH AND FILTER
def fetch_articles():
    articles = []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=CUTOFF_HOURS)
    for url in FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                text = f"{entry.title} {entry.get('summary','')}".lower()
                if any(kw in text for kw in KEYWORDS):
                    published = entry.get("published_parsed")
                    if published:
                        pub_dt = datetime.fromtimestamp(published[0], tz=timezone.utc)
                        if pub_dt >= cutoff:
                            articles.append({
                                "title": entry.title,
                                "source": feed.feed.get("title", url),
                                "link": entry.link,
                                "summary": entry.get("summary", "")[:500],
                            })
        except Exception as e:
            print(f"  Warning: {url}: {e}", file=sys.stderr)
    # Remove duplicates
    seen, unique = set(), []
    for a in articles:
        key = a["title"].lower()[:80]
        if key not in seen:
            seen.add(key)
            unique.append(a)
    return unique

# 2. SUMMARIZE WITH GEMINI (FREE)
def summarize(articles):
    if not articles:
        return "No HUMA-related news found in the last 48 hours."

    from google import genai
    client = genai.Client()

    prompt = f"""You are a crypto news analyst. Summarize these Huma Finance (HUMA) news items.
Format: 3-5 bullet points. Each bullet: what happened - why it matters. End with the source URL.
If the same story appears multiple times, merge them.

Articles:
{json.dumps(articles, indent=2)}"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text

# 3. SEND TO TELEGRAM
def send_telegram(text):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text[:4000], "parse_mode": "Markdown"},
        timeout=10,
    )

# MAIN
if __name__ == "__main__":
    print("Fetching feeds...")
    articles = fetch_articles()
    print(f"Found {len(articles)} relevant articles.")

    if articles:
        print("Summarizing with Gemini...")
        digest = summarize(articles)
    else:
        digest = "No HUMA-related news in the last 48h."

    print("Sending to Telegram...")
    send_telegram(f"HUMA Digest - {datetime.now().strftime('%Y-%m-%d')}\n\n{digest}")
    print("Done.")
