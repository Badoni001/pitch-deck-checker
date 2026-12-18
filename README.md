# Pitch Deck Checker

**Tech Stack:** Python, `pypdf`, FastAPI, Uvicorn

A lightweight Python + FastAPI tool that extracts key metrics (**revenue**, **users**, **funding ask**) from PDF pitch decks, normalizes values (`$`, commas, `K`/`M`/`B`/`Lakh`/`Crore` suffixes), and flags relative discrepancies above a tolerance threshold.

## Project Structure

- `analyser.py` — PDF text extraction (`pypdf`), regex metric matching, noise/currency filtering, and inconsistency detection.
- `api.py` — Minimal FastAPI backend exposing `POST /analyze`.
- `requirements.txt` — Python dependencies.

## Setup & Run

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m uvicorn api:app --reload
