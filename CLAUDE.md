# Researcher Project

Automated research pipeline connecting YouTube research to Google NotebookLM.

## Skills

### yt-research — YouTube Research
Searches YouTube for videos and returns structured metadata (title, views, author, duration, URL).

**Usage from Claude Code:**
```bash
python skills/yt_research.py "SEARCH QUERY" -n 25 -o output/results.json
```

**When the user says** "use the yt-research skill to find..." or "search YouTube for...", run the yt_research.py script with their query.

**IMPORTANT:** If the user gives a research command without specifying a topic, ASK them what topic they want to research before proceeding.

### notebooklm — NotebookLM Integration
Creates notebooks, uploads sources, requests analysis, and generates deliverables.

**Commands:**
```bash
# Create a notebook
python skills/notebooklm_skill.py create "Notebook Name"

# Add YouTube URLs as sources
python skills/notebooklm_skill.py add-sources NOTEBOOK_ID url1 url2 ...

# Ask a question
python skills/notebooklm_skill.py ask NOTEBOOK_ID "What are the key themes?"

# Generate artifacts (audio, video, quiz, flashcards, slide-deck, infographic, mind-map, data-table)
python skills/notebooklm_skill.py generate NOTEBOOK_ID infographic -o output/infographic.png
```

### Full Pipeline (yt-research + notebooklm combined)
```bash
python skills/research_pipeline.py "QUERY" -n 25 --artifacts infographic slide-deck -o output/
```

## Workflow

1. **YouTube Research** → Scrape top N videos for a query using yt-dlp
2. **NotebookLM Upload** → Create a notebook, upload video URLs as sources
3. **Analysis** → Ask NotebookLM to analyze the sources
4. **Deliverables** → Generate infographics, slide decks, flashcards, etc.

## Authentication

NotebookLM requires Google authentication. Run in a **separate terminal**:
```bash
notebooklm login
```
This opens a browser for Google sign-in. Must be done once before using the notebooklm skill.

## Output Directory
All results are organized by topic in subfolders:
```
output/
  cat-exam-mba/
    videos.json           <- YouTube video metadata
    pipeline_result.json  <- full pipeline result + analysis
    infographic.png       <- generated artifacts
    slide-deck.pdf
    ...
  another-topic/
    videos.json
    pipeline_result.json
    ...
```
Each research run creates `output/<topic-slug>/` with all files inside.
