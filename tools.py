"""
tools.py — Core tool functions shared by mcp_server.py and agent.py
"""
import json
import re
import urllib.parse
from datetime import datetime

import feedparser
import yfinance as yf


# ── Tool 1: Fetch Industry News ─────────────────────────────────────────────

def fetch_industry_news(industry: str, num_articles: int = 10) -> str:
    """Fetch latest news for an industry from Google News RSS (fallback: Reuters)."""
    try:
        num_articles = min(max(1, num_articles), 20)
        query = urllib.parse.quote(f"{industry} industry stock investment market")

        sources = [
            f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en",
            f"https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
            "https://feeds.reuters.com/reuters/businessNews",
        ]

        articles = []
        for url in sources:
            feed = feedparser.parse(url)
            if feed.entries:
                for entry in feed.entries[:num_articles]:
                    summary = re.sub(r"<[^>]+>", "", entry.get("summary", entry.get("description", "")))[:400]
                    articles.append({
                        "title": entry.get("title", "No title"),
                        "summary": summary.strip(),
                        "published": entry.get("published", "Unknown date"),
                        "link": entry.get("link", ""),
                        "source": entry.get("source", {}).get("title", feed.feed.get("title", "Unknown")),
                    })
                break  # Stop at first successful source

        if not articles:
            return json.dumps({"error": "No articles found. Check your network connection.", "industry": industry})

        return json.dumps({
            "industry": industry,
            "article_count": len(articles),
            "articles": articles,
            "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }, ensure_ascii=False, indent=2)

    except Exception as e:
        return json.dumps({"error": str(e), "industry": industry})


# ── Tool 2: Get Stock Data ───────────────────────────────────────────────────

def get_stock_data(symbols: list) -> str:
    """Get real-time stock price, change%, and key metrics via yfinance."""
    try:
        results = {}
        for symbol in symbols[:10]:
            symbol = symbol.strip().upper()
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                hist = ticker.history(period="5d")

                if not hist.empty and len(hist) >= 2:
                    current = float(hist["Close"].iloc[-1])
                    prev = float(hist["Close"].iloc[-2])
                    change_pct = round((current - prev) / prev * 100, 2)
                else:
                    current = float(info.get("currentPrice", info.get("regularMarketPrice", 0)) or 0)
                    change_pct = round(float(info.get("regularMarketChangePercent", 0) or 0), 2)

                market_cap = info.get("marketCap")
                if market_cap and market_cap > 1e12:
                    cap_str = f"${market_cap/1e12:.2f}T"
                elif market_cap and market_cap > 1e9:
                    cap_str = f"${market_cap/1e9:.2f}B"
                elif market_cap:
                    cap_str = f"${market_cap/1e6:.0f}M"
                else:
                    cap_str = "N/A"

                results[symbol] = {
                    "name": info.get("longName", info.get("shortName", symbol)),
                    "current_price": f"${current:.2f}",
                    "change_percent": f"{'+' if change_pct >= 0 else ''}{change_pct}%",
                    "market_cap": cap_str,
                    "pe_ratio": round(float(info["trailingPE"]), 2) if info.get("trailingPE") else "N/A",
                    "52w_high": f"${info['fiftyTwoWeekHigh']:.2f}" if info.get("fiftyTwoWeekHigh") else "N/A",
                    "52w_low": f"${info['fiftyTwoWeekLow']:.2f}" if info.get("fiftyTwoWeekLow") else "N/A",
                    "sector": info.get("sector", "N/A"),
                    "analyst_recommendation": info.get("recommendationKey", "N/A").upper(),
                    "analyst_target_price": f"${info['targetMeanPrice']:.2f}" if info.get("targetMeanPrice") else "N/A",
                }
            except Exception as e:
                results[symbol] = {"error": f"Could not fetch data: {str(e)}"}

        return json.dumps({
            "stocks": results,
            "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }, ensure_ascii=False, indent=2)

    except Exception as e:
        return json.dumps({"error": str(e)})
