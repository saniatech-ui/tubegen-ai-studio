import re
import urllib.parse
import xml.etree.ElementTree as ET
import requests


class YouTubeTracker:
    def __init__(self, youtube_api_key: str = ""):
        self.youtube_api_key = (youtube_api_key or "").strip()
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    def fetch_live_internet_trends(self, niche_or_keyword: str, limit: int = 8) -> list:
        """Fetch real-time trending headlines & viral topics from live Google News & YouTube RSS (No API Key needed)."""
        query = (niche_or_keyword or "viral trending stories").strip()
        encoded_q = urllib.parse.quote(query)
        live_items = []
        seen_titles = set()

        gn_url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-US&gl=US&ceid=US:en"
        try:
            resp = requests.get(gn_url, headers=self.headers, timeout=10)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[: limit * 2]:
                    raw_title = (item.findtext("title") or "").strip()
                    pub_date = (item.findtext("pubDate") or "Today").strip()
                    clean_title = re.sub(r"\s+-\s+[^-]+$", "", raw_title).strip()
                    if clean_title and clean_title.lower() not in seen_titles:
                        seen_titles.add(clean_title.lower())
                        live_items.append({
                            "title": clean_title,
                            "published": pub_date[:16],
                            "source": "Live Google Trends / News",
                        })
                    if len(live_items) >= limit:
                        break
        except Exception:
            pass

        if self.youtube_api_key and len(live_items) < limit:
            yt_url = (
                f"https://www.googleapis.com/youtube/v3/search?part=snippet"
                f"&q={encoded_q}&type=video&order=viewCount&maxResults={limit}&key={self.youtube_api_key}"
            )
            try:
                data = requests.get(yt_url, timeout=10).json()
                for it in data.get("items", []):
                    t = it.get("snippet", {}).get("title", "").strip()
                    if t and t.lower() not in seen_titles:
                        seen_titles.add(t.lower())
                        live_items.append({
                            "title": t,
                            "published": "Trending on YouTube",
                            "source": "YouTube Live Search API",
                        })
            except Exception:
                pass

        return live_items[:limit]

    def fetch_channel_stats(self, handle: str) -> dict:
        clean_handle = (handle or "@DarkAura_HQ").strip()
        if not clean_handle.startswith("@"):
            clean_handle = "@" + clean_handle

        url = f"https://www.youtube.com/{clean_handle}"
        stats = {
            "handle": clean_handle,
            "channel_name": clean_handle.replace("@", ""),
            "subscribers": 0,
            "total_views": 0,
            "video_count": 0,
        }
        try:
            r = requests.get(url, headers=self.headers, timeout=12)
            html = r.text
            title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            if title_m:
                stats["channel_name"] = title_m.group(1)

            sub_m = re.search(r'"subscriberCountText":\{"simpleText":"([\d.,]+)\s*([KMB]?)\s*subscribers?"', html, re.I)
            if sub_m:
                num = float(sub_m.group(1).replace(",", ""))
                mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(sub_m.group(2).upper(), 1)
                stats["subscribers"] = int(num * mult)

            vid_m = re.search(r'"videosCountText":\{"runs":\[\{"text":"([\d,]+)"\}', html)
            if vid_m:
                stats["video_count"] = int(vid_m.group(1).replace(",", ""))
        except Exception:
            pass
        return stats

    def diagnose_viral_strategy(self, stats: dict, current_topic: str = "") -> dict:
        subs = stats.get("subscribers", 0)
        stage = "Early Growth (0–1K Monetization Sprint)" if subs < 1000 else "Monetized / Scaling Partner"
        return {
            "stage": stage,
            "estimated_rpm": "$2.50 – $8.50 (US/UK Tier-1 Audience)",
            "missing_fixes": [
                "First 3 Seconds Hook: Start with a bold pattern-interrupt statement—never say 'Hello guys'.",
                "Visual Pacing: Change scene clips every 3–4 seconds to keep retention above 75%.",
                "Pinned Comment Loop: Ask a polarizing question in the pinned comment to double comment velocity.",
                "Title + Thumbnail Contrast: Keep thumbnail text under 3 uppercase words matching curiosity gap.",
            ],
            "best_times_pkt": "7:30 PM – 10:30 PM PKT",
            "best_times_us_uk": "10:00 AM – 1:00 PM EST / 3:00 PM – 6:00 PM GMT",
            "audience_magnet_formula": (
                f"**Hook (0–3s)** -> **Curiosity Tension (3–15s)** -> "
                f"**3 Punchy Insights ({current_topic or 'Your Niche'})** -> **Loop Ending**"
            ),
        }