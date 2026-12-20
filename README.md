# YouTube → NotebookLM Research Pipeline

An automated research pipeline that searches YouTube for videos on a topic, feeds them into Google NotebookLM as sources, and generates deliverables such as infographics.

## Pipeline

```
topic  →  YouTube search  →  NotebookLM notebook  →  infographic
```

1. **`yt_research.py`** — searches YouTube and returns structured metadata (title, views, author, duration, URL)
2. **`notebooklm_skill.py`** — creates a notebook, uploads the videos as sources, requests analysis and downloads deliverables
3. **`research_pipeline.py`** — orchestrates both ends to end

## Usage

Search YouTube and save structured results:

```bash
python skills/yt_research.py "SEARCH QUERY" -n 25 -o output/results.json
```

Run the full pipeline:

```bash
python skills/research_pipeline.py "YOUR TOPIC"
```

## Output layout

Each run writes to `output/<topic-slug>/`:

| File | Contents |
|---|---|
| `videos.json` | Structured YouTube search results |
| `pipeline_result.json` | Run metadata and status |
| `infographic.png` / `.html` | NotebookLM-generated deliverable |

Example runs are committed under `output/` — `cat-exam-mba`, `managing-dilr`, `quant-practice`.

## NotebookLM CLI

The pipeline drives the `notebooklm` CLI, which authenticates separately:

```bash
notebooklm login              # run in its own terminal; expires periodically
notebooklm use <notebook-id>
notebooklm generate infographic --wait
notebooklm download infographic <path>
```

> Infographics are always produced by NotebookLM. If it rate-limits, retry later rather than substituting a locally rendered fallback.

## Notes

`CLAUDE.md` documents the skills for use from Claude Code — each skill is callable by name ("use the yt-research skill to find...").
