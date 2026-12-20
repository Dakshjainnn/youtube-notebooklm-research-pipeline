"""
Unified Research Pipeline — combines YouTube research + NotebookLM in one command.

Usage:
    python skills/research_pipeline.py "CAT EXAM MBA" --num-videos 25 --artifacts infographic slide-deck
"""

import asyncio
import json
import re
import argparse
from pathlib import Path
from datetime import datetime

from yt_research import search_youtube


def _make_slug(query: str) -> str:
    """Convert query to a clean folder-safe slug."""
    slug = re.sub(r"[^\w\s-]", "", query.lower().strip())
    slug = re.sub(r"[\s_]+", "-", slug)
    return slug[:50]


async def run_pipeline(
    query: str,
    num_videos: int = 25,
    artifacts: list[str] | None = None,
    output_dir: str = "output",
    analysis_question: str | None = None,
):
    from notebooklm_skill import full_pipeline

    # Create topic subfolder: output/<topic-slug>/
    slug = _make_slug(query)
    topic_dir = Path(output_dir) / slug
    topic_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print(f"  RESEARCH PIPELINE: '{query}'")
    print(f"  Output folder: {topic_dir}")
    print("=" * 60)

    # Step 1: YouTube Research
    print(f"\nSTEP 1: Searching YouTube for top {num_videos} videos...\n")
    videos = search_youtube(query, max_results=num_videos)

    if not videos:
        print("ERROR: No YouTube results found. Aborting.")
        return

    print(f"Found {len(videos)} videos. Top 5 by views:")
    for i, v in enumerate(videos[:5], 1):
        print(f"  {i}. {v['title']} ({v['views']:,} views)")

    # Save video data
    videos_file = topic_dir / "videos.json"
    with open(videos_file, "w", encoding="utf-8") as f:
        json.dump(videos, f, indent=2, ensure_ascii=False)
    print(f"\nVideo data saved: {videos_file}")

    # Extract URLs
    urls = [v["url"] for v in videos]

    # Step 2: NotebookLM Pipeline
    notebook_name = f"Research: {query}"
    question = analysis_question or (
        f"Analyze all the sources about '{query}'. "
        "What are the top findings, recurring themes, key insights, and most valuable takeaways? "
        "Organize your response with clear sections."
    )

    print(f"\nSTEP 2: Sending {len(urls)} videos to NotebookLM...\n")
    result = await full_pipeline(
        notebook_name=notebook_name,
        youtube_urls=urls,
        analysis_question=question,
        artifacts=artifacts or [],
        output_dir=str(topic_dir),
    )

    # Save full result
    result_file = topic_dir / "pipeline_result.json"
    with open(result_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("  PIPELINE COMPLETE")
    print("=" * 60)
    print(f"  Topic folder: {topic_dir}")
    print(f"  Videos found: {len(videos)}")
    print(f"  Sources added: {sum(1 for s in result.get('sources', []) if s['status'] == 'success')}")
    print(f"  Analysis length: {len(result.get('analysis', ''))} chars")
    if result.get("artifacts"):
        print(f"  Artifacts: {list(result['artifacts'].keys())}")
    print("=" * 60)

    return result


def main():
    parser = argparse.ArgumentParser(description="Unified Research Pipeline")
    parser.add_argument("query", nargs="+", help="Search query")
    parser.add_argument("-n", "--num-videos", type=int, default=25)
    parser.add_argument("--artifacts", nargs="*", default=[],
                        choices=["audio", "video", "quiz", "flashcards", "slide-deck", "infographic", "mind-map", "data-table"])
    parser.add_argument("--question", default=None, help="Custom analysis question")
    parser.add_argument("-o", "--output-dir", default="output")
    args = parser.parse_args()

    query = " ".join(args.query)
    asyncio.run(run_pipeline(
        query=query,
        num_videos=args.num_videos,
        artifacts=args.artifacts,
        output_dir=args.output_dir,
        analysis_question=args.question,
    ))


if __name__ == "__main__":
    main()
