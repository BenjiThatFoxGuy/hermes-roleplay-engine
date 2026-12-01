#!/usr/bin/env python3
"""
Character Distiller — Research Module v2.1
Purpose: Search + scrape + video subtitles + save structured materials. Does not generate character cards.

Usage:
  python3 distill.py "character_name" "work_name"
  python3 distill.py "character_name" "work_name" --lang zh
  python3 distill.py "character_name" "work_name" --type game

Output:
  ~/.hermes/characters/_research/<character_name>/
    ├── wiki.md       # Basic profile
    ├── quotes.md     # Dialogue and behaviour
    ├── analysis.md   # Community analysis
    └── meta.json     # Research metadata
"""
import sys
import os
import json
import subprocess
import argparse
import shutil
import urllib.request
import urllib.parse
import re
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── Dependency loading (fault-tolerant) ──
_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR)

HAS_TAVILY = False
try:
    from tavily_client import tavily_search, tavily_extract
    HAS_TAVILY = True
except (ImportError, RuntimeError):
    pass

if not HAS_TAVILY:
    print("⚠ Tavily not configured — falling back to DuckDuckGo free search (lower quality).", file=sys.stderr)
    print("  Setup: copy tavily_keys.example.py → tavily_keys.py and fill in your key", file=sys.stderr)
    print("  Get a key: https://tavily.com/\n", file=sys.stderr)

SMART_CRAWL = os.path.join(_DIR, "smart_crawl.py")
RESEARCH_DIR = Path(os.path.expanduser("~/.hermes/characters/_research"))

BLACKLIST = ["wiki.fandom.com/f/", "pinterest.com"]
YTDLP = shutil.which("yt-dlp") or os.path.expanduser("~/.local/bin/yt-dlp")
HAS_YTDLP = os.path.isfile(YTDLP) and os.access(YTDLP, os.X_OK)


# ═══════════════════════════════════════════════════════════
# DuckDuckGo free search (zero-config fallback)
# ═══════════════════════════════════════════════════════════

def _duckduckgo_search(query, max_results=5):
    """DuckDuckGo HTML search (no API key required)"""
    try:
        url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        results = []
        # Extract search results
        for match in re.finditer(r'<a rel="nofollow" class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?<a class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL):
            href, title, snippet = match.groups()
            # DuckDuckGo hrefs need decoding
            if "uddg=" in href:
                href = urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
            title = re.sub(r'<[^>]+>', '', title).strip()
            snippet = re.sub(r'<[^>]+>', '', snippet).strip()
            if href and snippet:
                results.append({"url": href, "content": f"{title}. {snippet}"})
            if len(results) >= max_results:
                break
        return results
    except Exception:
        return []


# ═══════════════════════════════════════════════════════════
# Search query templates (by character type)
# ═══════════════════════════════════════════════════════════

def _queries_wiki(char, work, lang, media_type):
    """Agent A search queries"""
    if lang == "en":
        base = [
            f"{char} {work} character profile biography",
            f"{char} {work} fandom wiki",
            f"{char} {work} TV Tropes character",
        ]
        if media_type == "game":
            base += [f"{char} {work} site:gamefaqs.gamespot.com", f"{char} {work} game lore wiki"]
        elif media_type == "anime":
            base += [f"{char} {work} site:myanimelist.net", f"{char} {work} anime character"]
        elif media_type == "novel":
            base += [f'"{char}" "{work}" character profile site:reddit.com']
        elif media_type == "film":
            base += [f"{char} {work} character analysis film review"]
    else:
        base = [
            f"{char} {work} wiki character profile",
            f"{char} {work} fandom",
            f"{char} character biography {work}",
        ]
        if media_type == "game":
            base += [f"{char} {work} site:gamefaqs.gamespot.com"]
        elif media_type == "anime":
            base += [f"{char} {work} myanimelist character"]
    return base


def _queries_quotes(char, work, lang, media_type):
    """Agent B search queries"""
    if lang == "en":
        base = [
            f"{char} famous quotes lines {work}",
            f"{char} memorable scenes moments {work}",
            f"{char} {work} dialogue scenes",
        ]
        if media_type == "game":
            base += [f"{char} {work} all voice lines", f"{char} {work} voice lines script"]
        elif media_type == "anime":
            base += [f"{char} {work} iconic lines best moments"]
        elif media_type == "novel":
            base += [f'"{char}" "{work}" "said" OR "replied"', f"{char} {work} best passages excerpts"]
    else:
        base = [
            f"{char} quotes {work}",
            f"{char} {work} memorable dialogue",
            f"{char} {work} best scenes",
        ]
        if media_type == "game":
            base += [f"{char} {work} all voice lines", f"{work} script site:gamefaqs.gamespot.com"]
        elif media_type == "anime":
            base += [f"{char} {work} iconic lines"]
    return base


def _queries_analysis(char, work, lang, media_type):
    """Agent C search queries"""
    if lang == "en":
        base = [
            f"{char} character analysis breakdown {work}",
            f"{char} controversy why people love {work}",
            f"{char} {work} personality deep dive",
        ]
        if media_type in ("game", "anime"):
            base += [f"{char} {work} site:reddit.com OR site:gamefaqs.gamespot.com"]
        elif media_type == "novel":
            base += [f"{char} {work} book review character analysis site:goodreads.com"]
        elif media_type == "film":
            base += [f"{char} {work} film review character analysis"]
    else:
        base = [
            f"{char} character analysis {work}",
            f"{char} {work} reddit discussion analysis",
            f"{char} {work} controversial OR underrated",
        ]
    return base


# ═══════════════════════════════════════════════════════════
# Search and scrape (three-tier fallback)
# ═══════════════════════════════════════════════════════════

def _is_blacklisted(url):
    return any(b in url for b in BLACKLIST)


def _tavily_search(query, max_results=5):
    if not HAS_TAVILY:
        return None
    try:
        result = tavily_search(query, max_results=max_results)
        return result.get("results", [])
    except Exception:
        return None


def _playwright_search(query):
    try:
        r = subprocess.run(
            ["python3", SMART_CRAWL, "search", query],
            capture_output=True, text=True, timeout=45
        )
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout).get("results", [])
    except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception):
        pass
    return None


def search_with_fallback(query, max_results=5):
    """Search: Tavily → DuckDuckGo → Playwright → empty"""
    # Tier 1: Tavily
    results = _tavily_search(query, max_results)
    if results is not None and len(results) > 0:
        return results
    # Tier 2: DuckDuckGo (zero-config)
    results = _duckduckgo_search(query, max_results)
    if results:
        return results
    # Tier 3: Playwright
    results = _playwright_search(query)
    if results is not None:
        return results
    return []


def fetch_url(url):
    """Fetch URL: Tavily → smart_crawl → urllib fallback"""
    # Tavily extract
    if HAS_TAVILY:
        try:
            result = tavily_extract([url])
            results = result.get("results", [])
            if results and len(results[0].get("raw_content", "")) > 100:
                return results[0]["raw_content"]
        except Exception:
            pass
    # smart_crawl (if available)
    if os.path.isfile(SMART_CRAWL):
        try:
            r = subprocess.run(
                ["python3", SMART_CRAWL, url], capture_output=True, text=True, timeout=60
            )
            if r.returncode == 0 and len(r.stdout.strip()) > 100:
                return r.stdout.strip()
        except Exception:
            pass
    # Simple urllib fallback
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        # Rough body text extraction
        text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) > 100:
            return text[:8000]
    except Exception:
        pass
    return ""


# ═══════════════════════════════════════════════════════════
# Fandom subpage proactive crawling
# ═══════════════════════════════════════════════════════════

def _try_fandom_subpages(search_results):
    """Find fandom URLs from search results and proactively crawl /Quotes subpages (time-limited)"""
    extra_texts = []
    for r in search_results:
        url = r.get("url", "")
        if "fandom.com" not in url:
            continue
        base_url = url.rstrip("/")
        # Only crawl /Quotes (most valuable), limit total time
        for suffix in ["/Quotes"]:
            sub_url = base_url + suffix
            content = fetch_url(sub_url)
            if content and len(content) > 200:
                extra_texts.append({"url": sub_url, "text": content[:5000], "full": True})
        break
    return extra_texts


# ═══════════════════════════════════════════════════════════
# yt-dlp video subtitle extraction
# ═══════════════════════════════════════════════════════════

def _ytdlp_search_and_extract(char, work, lang):
    """Search YouTube/Bilibili videos and extract subtitles"""
    if not HAS_YTDLP:
        return []

    # Search for video URLs
    if lang == "en":
        video_query = f"{char} {work} all voice lines OR all dialogue compilation"
    else:
        video_query = f"{char} {work} all voice lines OR all dialogue"

    results = search_with_fallback(video_query, max_results=3)
    video_urls = [
        r["url"] for r in results
        if any(v in r.get("url", "") for v in ["youtube.com", "youtu.be", "bilibili.com"])
    ]

    if not video_urls:
        return []

    texts = []
    for url in video_urls[:2]:  # Process at most 2 videos
        try:
            r = subprocess.run(
                [YTDLP, "--write-sub", "--write-auto-sub", "--skip-download",
                 "--sub-lang", "en,zh-Hans,zh", "--sub-format", "srt/vtt/best",
                 "-o", "/tmp/ytdlp_sub_%(id)s", url],
                capture_output=True, text=True, timeout=30
            )
            # Read generated subtitle files
            import glob
            sub_files = glob.glob("/tmp/ytdlp_sub_*")
            for sf in sub_files:
                content = Path(sf).read_text(encoding="utf-8", errors="ignore")
                if len(content) > 100:
                    texts.append({"url": url, "text": content[:4000], "full": True})
                os.remove(sf)
        except (subprocess.TimeoutExpired, Exception):
            continue

    return texts


# ═══════════════════════════════════════════════════════════
# Agent main logic
# ═══════════════════════════════════════════════════════════

def collect_texts(search_results, max_fetch=3):
    """Collect texts from search results; fetch full content for high-value URLs"""
    texts = []
    fetched = 0
    seen = set()

    for r in search_results:
        url = r.get("url", "")
        if url in seen or _is_blacklisted(url):
            continue
        seen.add(url)

        content = r.get("content", "")
        if content:
            texts.append({"url": url, "text": content, "full": False})

        if fetched < max_fetch and any(k in url for k in ["wiki", "fandom", "tvtropes", "myanimelist"]):
            full = fetch_url(url)
            if full and len(full) > len(content) * 2:
                texts.append({"url": url, "text": full[:6000], "full": True})
                fetched += 1

    return texts


def agent_a(char, work, lang, media_type):
    """Agent A: Basic profile"""
    queries = _queries_wiki(char, work, lang, media_type)
    all_results = []
    for q in queries:
        all_results.extend(search_with_fallback(q, max_results=4))

    texts = collect_texts(all_results, max_fetch=3)
    return texts


def agent_b(char, work, lang, media_type):
    """Agent B: Dialogue and behaviour"""
    queries = _queries_quotes(char, work, lang, media_type)
    all_results = []
    for q in queries:
        all_results.extend(search_with_fallback(q, max_results=4))

    texts = collect_texts(all_results, max_fetch=2)

    # Proactively crawl fandom /Quotes subpages
    fandom_quotes = _try_fandom_subpages(all_results)
    texts.extend(fandom_quotes)

    # yt-dlp video subtitles
    if HAS_YTDLP and media_type in ("game", "anime"):
        video_texts = _ytdlp_search_and_extract(char, work, lang)
        texts.extend(video_texts)

    return texts


def agent_c(char, work, lang, media_type):
    """Agent C: Community analysis"""
    queries = _queries_analysis(char, work, lang, media_type)
    all_results = []
    for q in queries:
        all_results.extend(search_with_fallback(q, max_results=4))

    texts = collect_texts(all_results, max_fetch=2)
    return texts


# ═══════════════════════════════════════════════════════════
# Main flow
# ═══════════════════════════════════════════════════════════

def format_texts(texts):
    parts = []
    for t in texts:
        tag = "[Full text]" if t["full"] else "[Snippet]"
        parts.append(f"### {tag} {t['url']}\n\n{t['text']}")
    return "\n\n---\n\n".join(parts) if parts else "(No valid information)"


def run_research(char_name, work_name, lang="en", media_type="auto"):
    print(f"\nResearching {char_name} ({work_name})...")
    if HAS_YTDLP:
        print(f"  yt-dlp: ✓ available")
    else:
        print(f"  yt-dlp: ✗ not installed (recommended for game/anime characters to extract video dialogue)")
    print()

    results = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            pool.submit(agent_a, char_name, work_name, lang, media_type): "wiki",
            pool.submit(agent_b, char_name, work_name, lang, media_type): "quotes",
            pool.submit(agent_c, char_name, work_name, lang, media_type): "analysis",
        }
        for future in as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
            except Exception as e:
                print(f"  ✗ {key} error: {e}", file=sys.stderr)
                results[key] = []

    wiki_texts = results.get("wiki", [])
    quotes_texts = results.get("quotes", [])
    analysis_texts = results.get("analysis", [])

    counts = {
        "wiki": len(wiki_texts),
        "quotes": len(quotes_texts),
        "analysis": len(analysis_texts),
    }
    total = sum(counts.values())

    def q(n):
        return "✓" if n >= 5 else "△" if n >= 2 else "✗"

    print(f"  ✓ Profile — {counts['wiki']} items")
    print(f"  ✓ Quotes — {counts['quotes']} items")
    print(f"  ✓ Analysis — {counts['analysis']} items")
    print(f"\n─── Research complete ────────────────────────────")
    print(f"Character profile  {q(counts['wiki'])}  {counts['wiki']} items")
    print(f"Quotes/behaviour   {q(counts['quotes'])}  {counts['quotes']} records")
    print(f"Community analysis {q(counts['analysis'])}  {counts['analysis']} analyses")
    print(f"────────────────────────────────────────")
    print(f"Total: {total} valid items")

    if total < 3:
        print("\n⚠ Very little public information found. Consider telling the agent 'I'll provide materials' and supplying them manually.")
    elif total < 8:
        print("\n△ Limited materials — a character card can be generated but may lack depth. Manual supplementation can improve quality.")

    return {
        "wiki": format_texts(wiki_texts),
        "quotes": format_texts(quotes_texts),
        "analysis": format_texts(analysis_texts),
        "counts": counts,
        "total": total,
    }


def save_research(char_name, work_name, data, media_type):
    out_dir = RESEARCH_DIR / char_name
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "wiki.md").write_text(
        f"# {char_name} — Basic Profile\n\n{data['wiki']}", encoding="utf-8"
    )
    (out_dir / "quotes.md").write_text(
        f"# {char_name} — Dialogue and Behaviour\n\n{data['quotes']}", encoding="utf-8"
    )
    (out_dir / "analysis.md").write_text(
        f"# {char_name} — Community Analysis\n\n{data['analysis']}", encoding="utf-8"
    )
    (out_dir / "meta.json").write_text(json.dumps({
        "char_name": char_name,
        "work_name": work_name,
        "media_type": media_type,
        "researched_at": datetime.now().isoformat(),
        "has_ytdlp": HAS_YTDLP,
        "counts": data["counts"],
        "total": data["total"],
        "quality": "sufficient" if data["total"] >= 8 else "limited" if data["total"] >= 3 else "insufficient",
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n✓ Materials saved to: {out_dir}/")
    return out_dir


def main():
    parser = argparse.ArgumentParser(description="Character Distiller — Research Module v2.1")
    parser.add_argument("char_name", help="Character name")
    parser.add_argument("work_name", nargs="?", default="", help="Work/series name")
    parser.add_argument("--lang", default="en", choices=["zh", "en"], help="Search language")
    parser.add_argument("--type", default="auto", dest="media_type",
                        choices=["auto", "game", "anime", "novel", "film"],
                        help="Character type (affects search strategy)")
    args = parser.parse_args()

    data = run_research(args.char_name, args.work_name, args.lang, args.media_type)
    save_research(args.char_name, args.work_name, data, args.media_type)


if __name__ == "__main__":
    main()
