# Loki — ASCII & Colorful Micro-Dot Recreation

Real-time Python scripts that recreate the iconic **Loki Holding the Multiverse** scene (`00:47` – `00:56`) using **colorful micro-dots**, **Unicode Braille dots**, **calibrated ASCII density shading**, and a **9:16 Reels split-screen generator** with live-typing syntax-highlighted Python code.

> **Note:** No video or audio files are included in this repository. Supply your own local `.mp4` clip (for example, `clip_47_56.mp4` placed in the project root, or pass a video path as an argument).

---

## Features

- **Live Colorful Micro-Dot Player (`play_dots.py`)**
  - **Terminal modes:** `dots`, `braille` (`2×4` micro-dots per cell), `halfblock` (true-color `▀` micro-pixels), and `density` (62-char calibrated ramp)
  - **Live OpenCV GUI (`--gui`):** Real-time `1280×672` colorful dotted window with LAB CLAHE enhancement, unsharp masking, and vectorized circular dot masks
- **Calibrated Density-Shading Terminal Player (`play_terminal.py`)**
  - Uses a 62-character ink-coverage-calibrated ramp measured from Consolas for smooth monochrome, color, emerald, or amber tonal shading
- **Colorful Dot & Halftone MP4 Renderer (`render_dots.py`)**
  - Vectorized NumPy rendering for both uniform LED micro-dots (`step=5`) and variable-radius halftone density dots (`step=6`)
- **9:16 Reels Split-Screen Generators**
  - `render_clean_reel.py` — Minimal 50/50 split (`1080×1920 @ 30fps`): zoomed colorful micro-dots on top + fast-typing syntax-highlighted Python code on the bottom
  - `render_reel.py` — Styled VS Code Dark+ Reel layout with header badge and dynamic hook captions
- **Plain-Text ASCII Snapshot (`loki_key_frames_ascii.txt`)**
  - Four key frames (`00:47.5`, `00:50.0`, `00:52.2`, `00:54.5`) pre-rendered with the 62-level density ramp
- **Interactive HTML Player Template (`index_template.html`)**
  - Browser-based canvas player with live dot spacing, dot fill, saturation, brightness, speed, PNG snapshot, `.webm` recording, and custom video upload (`Load Video`)

---

## Project Structure

```text
Loki-ascii-recreation/
├── play_dots.py                # Live terminal + OpenCV GUI colorful micro-dot player
├── play_terminal.py            # Pure 62-char density-shading terminal player
├── render_dots.py              # Colorful LED & halftone dot MP4 renderer
├── render_clean_reel.py        # Minimal 50/50 split 9:16 Reel generator
├── render_reel.py              # Styled VS Code 9:16 Reel generator
├── build_all.py                # Density-shading MP4, text art & HTML builder
├── index_template.html         # Interactive browser player template (no embedded video)
├── loki_key_frames_ascii.txt   # Pure text density-shaded ASCII snapshots
├── requirements.txt            # Python dependencies
└── .gitignore                  # Excludes media files & generated standalone HTML
```

---

## Setup

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Requirements for MP4 rendering scripts
- **FFmpeg** installed and available on `PATH` (for `render_dots.py`, `render_clean_reel.py`, `render_reel.py`, and `build_all.py`)
- A local input clip named `clip_47_56.mp4` in the project directory (or pass any video path directly to `play_dots.py` / `play_terminal.py`)

---

## Usage

### Live Colorful Micro-Dots (Terminal)

```bash
python play_dots.py path/to/video.mp4 --mode dots
python play_dots.py path/to/video.mp4 --mode braille
python play_dots.py path/to/video.mp4 --mode halfblock
python play_dots.py path/to/video.mp4 --mode density
```

### Live Colorful Dotted Window (OpenCV GUI)

```bash
python play_dots.py path/to/video.mp4 --gui --step 5
```
Press `Q` or `Esc` to exit.

### Density-Shading Terminal Player

```bash
python play_terminal.py path/to/video.mp4 --mode mono
python play_terminal.py path/to/video.mp4 --mode color --cols 140
python play_terminal.py path/to/video.mp4 --mode emerald
python play_terminal.py path/to/video.mp4 --mode amber --no-loop
```

### Render 9:16 Split-Screen Reel

```bash
# Place clip_47_56.mp4 in the project folder first
python render_clean_reel.py
```

---

## Credits

- **Scene Inspiration:** *Loki* Season 2 (Marvel Studios) — *Holding the Multiverse* (`00:47` – `00:56`)
- **Tech Stack:** Python, OpenCV, NumPy, Pillow, FFmpeg, HTML5 Canvas
