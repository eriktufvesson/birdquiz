# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Swedish bird identification quiz game ("Fågelquiz") with a retro/arcade aesthetic. Users are shown images of birds and must identify them through multiple choice or free-text input.

## Commands

```bash
make install       # Create virtual environment and install dependencies
make serve         # Start local web server at http://localhost:8000
make admin         # Start admin server at http://localhost:5000
make fetch-images  # Fetch multiple image URLs for birds missing images
make clean         # Remove virtual environment
```

Alternatively, open `index.html` directly in a browser (no server required).

## Architecture

### Frontend (Static HTML/JS/CSS)
- `index.html` - Single-page app with three screens: start menu, quiz, results
- `quiz.js` - Game logic: question generation, scoring, timer, highscore persistence (localStorage)
- `styles.css` - Retro CRT/arcade styling with VT323 and Silkscreen fonts

### Data
- `birds.json` - Bird database with name, difficulty (easy/medium/hard), confusionSpecies (for multiple choice), and images (Wikimedia URLs)

### Admin Interface
- `admin.html` - Web UI for managing birds database
- `admin_api.py` - Flask REST API backend for admin operations

### Python Utilities
- `fetch_bird_images.py` - Fetches up to 5 image URLs per bird from Swedish Wikipedia

## Key Game Mechanics

- **Scoring**: Base 100 points + time bonus, multiplied by difficulty (1x/1.5x/2x for easy/medium/hard)
- **Answer matching**: Free-text uses fuzzy matching with Levenshtein distance (30% error tolerance) and Swedish character normalization (å→a, ä→a, ö→o)
- **Question selection**: Filters birds by difficulty setting, requires image availability
- **Confusion species**: Multiple choice options prioritize `confusionSpecies` from bird data for realistic alternatives

## Data Structure (birds.json)

```json
{
  "name": "Talgoxe",
  "difficulty": "easy",
  "confusionSpecies": ["Blåmes", "Svartmes", "Tofsmes"],
  "images": ["https://upload.wikimedia.org/..."]
}
```
