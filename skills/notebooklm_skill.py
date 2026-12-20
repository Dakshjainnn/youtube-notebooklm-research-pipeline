"""
NotebookLM Skill — creates notebooks, uploads YouTube URLs as sources,
requests analysis and generates deliverables (infographics, slides, flashcards, etc.).
Uses the notebooklm-py async API.
"""

import asyncio
import json
import sys
import argparse
from pathlib import Path


async def create_notebook(name: str) -> dict:
    """Create a new NotebookLM notebook and return its details."""
    from notebooklm import NotebookLMClient

    async with await NotebookLMClient.from_storage() as client:
        nb = await client.notebooks.create(name)
        print(f"Created notebook: '{name}' (ID: {nb.id})")
        return {"id": nb.id, "name": name}


async def add_youtube_sources(notebook_id: str, urls: list[str]) -> list[dict]:
    """Add YouTube URLs as sources to a notebook."""
    from notebooklm import NotebookLMClient

    added = []
    async with await NotebookLMClient.from_storage() as client:
        for i, url in enumerate(urls, 1):
            try:
                print(f"  [{i}/{len(urls)}] Adding: {url}")
                await client.sources.add_url(notebook_id, url, wait=True)
                added.append({"url": url, "status": "success"})
            except Exception as e:
                print(f"    WARNING: Failed to add {url}: {e}")
                added.append({"url": url, "status": "failed", "error": str(e)})

    print(f"\nAdded {sum(1 for a in added if a['status'] == 'success')}/{len(urls)} sources.")
    return added


async def ask_notebook(notebook_id: str, question: str) -> str:
    """Ask a question against notebook sources."""
    from notebooklm import NotebookLMClient

    async with await NotebookLMClient.from_storage() as client:
        result = await client.chat.ask(notebook_id, question)
        return result.answer


async def generate_artifact(notebook_id: str, artifact_type: str, output_path: str, **kwargs) -> str:
    """
    Generate and download an artifact from NotebookLM.

    Supported artifact_type values:
      audio, video, quiz, flashcards, slide-deck, infographic, mind-map, data-table
    """
    from notebooklm import NotebookLMClient

    async with await NotebookLMClient.from_storage() as client:
        artifacts = client.artifacts
        gen_map = {
            "audio": ("generate_audio", "download_audio"),
            "video": ("generate_video", "download_video"),
            "quiz": ("generate_quiz", "download_quiz"),
            "flashcards": ("generate_flashcards", "download_flashcards"),
            "slide-deck": ("generate_slide_deck", "download_slide_deck"),
            "infographic": ("generate_infographic", "download_infographic"),
            "mind-map": ("generate_mind_map", "download_mind_map"),
            "data-table": ("generate_data_table", "download_data_table"),
        }

        if artifact_type not in gen_map:
            raise ValueError(f"Unknown artifact type: {artifact_type}. Supported: {list(gen_map.keys())}")

        gen_method_name, dl_method_name = gen_map[artifact_type]
        gen_method = getattr(artifacts, gen_method_name)
        dl_method = getattr(artifacts, dl_method_name)

        print(f"Generating {artifact_type}...")
        status = await gen_method(notebook_id, **kwargs)

        if hasattr(status, "task_id"):
            print(f"Waiting for generation to complete (task: {status.task_id})...")
            await artifacts.wait_for_completion(notebook_id, status.task_id)

        print(f"Downloading {artifact_type} to {output_path}...")
        await dl_method(notebook_id, output_path)
        print(f"Saved: {output_path}")
        return output_path


async def full_pipeline(
    notebook_name: str,
    youtube_urls: list[str],
    analysis_question: str = "What are the top findings, key themes, and most important insights from these sources?",
    artifacts: list[str] | None = None,
    output_dir: str = "output",
) -> dict:
    """
    Full research pipeline:
    1. Create notebook
    2. Add YouTube URLs as sources
    3. Ask for analysis
    4. Generate requested artifacts
    """
    from notebooklm import NotebookLMClient

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    result = {}

    async with await NotebookLMClient.from_storage() as client:
        # 1. Create notebook
        nb = await client.notebooks.create(notebook_name)
        result["notebook_id"] = nb.id
        print(f"1. Created notebook: '{notebook_name}' (ID: {nb.id})\n")

        # 2. Add sources
        print("2. Adding YouTube sources...")
        added = []
        for i, url in enumerate(youtube_urls, 1):
            try:
                print(f"   [{i}/{len(youtube_urls)}] {url}")
                await client.sources.add_url(nb.id, url, wait=True)
                added.append({"url": url, "status": "success"})
            except Exception as e:
                print(f"   WARNING: Failed — {e}")
                added.append({"url": url, "status": "failed", "error": str(e)})
        result["sources"] = added
        ok = sum(1 for a in added if a["status"] == "success")
        print(f"   Added {ok}/{len(youtube_urls)} sources.\n")

        # 3. Analysis
        print("3. Requesting analysis...")
        analysis = await client.chat.ask(nb.id, analysis_question)
        result["analysis"] = analysis.answer
        print(f"   Analysis complete ({len(analysis.answer)} chars).\n")

        # 4. Artifacts
        if artifacts:
            result["artifacts"] = {}
            ext_map = {
                "audio": "mp3", "video": "mp4", "quiz": "json",
                "flashcards": "json", "slide-deck": "pdf",
                "infographic": "png", "mind-map": "json", "data-table": "csv",
            }
            for art in artifacts:
                ext = ext_map.get(art, "bin")
                out_path = str(Path(output_dir) / f"{art}.{ext}")
                print(f"4. Generating {art}...")
                try:
                    gen_map = {
                        "audio": "generate_audio", "video": "generate_video",
                        "quiz": "generate_quiz", "flashcards": "generate_flashcards",
                        "slide-deck": "generate_slide_deck", "infographic": "generate_infographic",
                        "mind-map": "generate_mind_map", "data-table": "generate_data_table",
                    }
                    dl_map = {
                        "audio": "download_audio", "video": "download_video",
                        "quiz": "download_quiz", "flashcards": "download_flashcards",
                        "slide-deck": "download_slide_deck", "infographic": "download_infographic",
                        "mind-map": "download_mind_map", "data-table": "download_data_table",
                    }
                    gen_fn = getattr(client.artifacts, gen_map[art])
                    dl_fn = getattr(client.artifacts, dl_map[art])

                    status = await gen_fn(nb.id)
                    if hasattr(status, "task_id"):
                        await client.artifacts.wait_for_completion(nb.id, status.task_id)
                    await dl_fn(nb.id, out_path)
                    result["artifacts"][art] = out_path
                    print(f"   Saved: {out_path}")
                except Exception as e:
                    print(f"   WARNING: {art} generation failed — {e}")
                    result["artifacts"][art] = f"FAILED: {e}"

    return result


def main():
    parser = argparse.ArgumentParser(description="NotebookLM Skill")
    sub = parser.add_subparsers(dest="command")

    # create
    c = sub.add_parser("create", help="Create a new notebook")
    c.add_argument("name", help="Notebook name")

    # add-sources
    a = sub.add_parser("add-sources", help="Add YouTube URLs to a notebook")
    a.add_argument("notebook_id", help="Notebook ID")
    a.add_argument("urls", nargs="+", help="YouTube URLs")

    # ask
    q = sub.add_parser("ask", help="Ask a question")
    q.add_argument("notebook_id", help="Notebook ID")
    q.add_argument("question", help="Your question")

    # generate
    g = sub.add_parser("generate", help="Generate an artifact")
    g.add_argument("notebook_id", help="Notebook ID")
    g.add_argument("type", choices=["audio", "video", "quiz", "flashcards", "slide-deck", "infographic", "mind-map", "data-table"])
    g.add_argument("-o", "--output", required=True, help="Output file path")

    # pipeline
    p = sub.add_parser("pipeline", help="Run the full research pipeline")
    p.add_argument("--name", required=True, help="Notebook name")
    p.add_argument("--urls-file", required=True, help="JSON file with YouTube URLs array")
    p.add_argument("--question", default=None, help="Analysis question")
    p.add_argument("--artifacts", nargs="*", default=[], help="Artifacts to generate")
    p.add_argument("--output-dir", default="output", help="Output directory")

    args = parser.parse_args()

    if args.command == "create":
        asyncio.run(create_notebook(args.name))
    elif args.command == "add-sources":
        asyncio.run(add_youtube_sources(args.notebook_id, args.urls))
    elif args.command == "ask":
        answer = asyncio.run(ask_notebook(args.notebook_id, args.question))
        print(f"\nAnswer:\n{answer}")
    elif args.command == "generate":
        asyncio.run(generate_artifact(args.notebook_id, args.type, args.output))
    elif args.command == "pipeline":
        with open(args.urls_file, "r") as f:
            urls = json.load(f)
        result = asyncio.run(full_pipeline(
            notebook_name=args.name,
            youtube_urls=urls,
            analysis_question=args.question or "What are the top findings, key themes, and most important insights from these sources?",
            artifacts=args.artifacts,
            output_dir=args.output_dir,
        ))
        print("\n--- PIPELINE RESULT ---")
        print(json.dumps(result, indent=2, default=str))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
