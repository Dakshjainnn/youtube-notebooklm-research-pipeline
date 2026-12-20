"""
YouTube Research Skill — scrapes metadata via yt-dlp based on a search query.
Returns structured JSON with title, views, author, duration, upload date, and URL.
"""

import json
import sys
import argparse
import os
import yt_dlp

# Fix Windows console encoding
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def search_youtube(query: str, max_results: int = 25) -> list[dict]:
    """Search YouTube and return video metadata."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
        "skip_download": True,
        "ignoreerrors": True,
        "default_search": "ytsearch",
    }

    search_term = f"ytsearch{max_results}:{query}"
    results = []

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(search_term, download=False)
        if not info or "entries" not in info:
            return results

        for entry in info["entries"]:
            if entry is None:
                continue
            results.append({
                "title": entry.get("title", "N/A"),
                "url": entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry.get('id', '')}",
                "views": entry.get("view_count", 0),
                "author": entry.get("uploader") or entry.get("channel", "Unknown"),
                "duration_seconds": entry.get("duration", 0),
                "duration_human": _format_duration(entry.get("duration", 0)),
                "upload_date": entry.get("upload_date", "Unknown"),
                "description": (entry.get("description") or "")[:200],
            })

    # Sort by views descending (trending heuristic)
    results.sort(key=lambda x: x.get("views", 0), reverse=True)
    return results


def _format_duration(seconds: int) -> str:
    if not seconds:
        return "Unknown"
    h, remainder = divmod(seconds, 3600)
    m, s = divmod(remainder, 60)
    if h:
        return f"{h}h {m}m {s}s"
    return f"{m}m {s}s"


def _make_slug(query: str) -> str:
    """Convert query to a clean folder-safe slug."""
    import re
    slug = re.sub(r"[^\w\s-]", "", query.lower().strip())
    slug = re.sub(r"[\s_]+", "-", slug)
    return slug[:50]


def main():
    parser = argparse.ArgumentParser(description="YouTube Research Tool")
    parser.add_argument("query", nargs="+", help="Search query (e.g., 'CAT EXAM MBA')")
    parser.add_argument("-n", "--num-results", type=int, default=25, help="Number of results (default: 25)")
    parser.add_argument("-o", "--output", type=str, default=None, help="Output JSON file path")
    args = parser.parse_args()

    query = " ".join(args.query)
    print(f"Searching YouTube for: '{query}' (top {args.num_results} results)...\n")

    results = search_youtube(query, max_results=args.num_results)

    if not results:
        print("No results found.")
        sys.exit(1)

    print(f"Found {len(results)} videos:\n")
    for i, vid in enumerate(results, 1):
        print(f"  {i:>2}. {vid['title']}")
        print(f"      Author: {vid['author']} | Views: {vid['views']:,} | Duration: {vid['duration_human']}")
        print(f"      URL: {vid['url']}\n")

    if args.output:
        from pathlib import Path
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Results saved to {args.output}")
    else:
        # Auto-save to output/<topic-slug>/videos.json
        from pathlib import Path
        slug = _make_slug(query)
        topic_dir = Path("output") / slug
        topic_dir.mkdir(parents=True, exist_ok=True)
        out_path = topic_dir / "videos.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Results saved to {out_path}")

    return results


if __name__ == "__main__":
    main()
