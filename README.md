# D&D 5e (2024) AI DM Agent

A Streamlit-based AI assistant for Dungeon Masters running D&D 5e (2024-style games).

## Features
- Session recap + structured memory extraction
- Persistent campaign memory (SQLite)
- Encounter generation with difficulty tuning
- Token & cost dashboard
- Pause/resume safety to prevent accidental API usage

## Tech Stack
- Python
- Streamlit
- OpenAI API
- SQLite
- JSON Schema + Pydantic-style validation

## Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

## Environment Variables

This project requires an OpenAI API key.

Set the following environment variable:

### macOS / Linux
```bash
export OPENAI_API_KEY="your-api-key-here"

### Windows  (PowerShell)
$env:OPENAI_API_KEY="your-api-key-here"

