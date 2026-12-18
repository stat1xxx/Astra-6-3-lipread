# ASTRA 6.3 — Lip Reconstruction

Give it a silent clip of two people talking. ASTRA 6.3 tracks both faces frame by frame, cuts out both mouths, builds a live lip mesh for each speaker, and puts the conversation on screen as live subtitles.

First case: Obama and Trump at Jimmy Carter's funeral, January 9, 2025. No mic caught a word. Eight days later, on January 17, 2025, $TRUMP launched.

## What's on screen

**Left: the footage**
- face tracking on both speakers
- a mouth marker on each face
- live subtitles with the speaker's name

**Right: the HUD**
- `01 / MOUTH TRACK`: live mouth crops pulled straight from the clip
- `02 / LIP MESH · DUAL`: two lip meshes, one per speaker, the active one lit up
- `03 / ORIGINAL AUDIO`: "not available", visual only
- `04 / KEYWORD DETECT`: keywords light up the moment they're spoken
- a confidence meter

**Final card:** `8 DAYS LATER — $TRUMP LAUNCHED · JAN 17, 2025`

## How it works

| Step | What happens | Tool |
|---|---|---|
| 1. Crop | The two speakers are cut out of the broadcast frame (logos and lower thirds removed) and fitted to the left panel | ffmpeg |
| 2. Track | Both faces are detected on every frame. Detections are gated so a box never jumps to a hand or a booklet, then smoothed | OpenCV Haar (frontal + both profiles) |
| 3. Render | The page is stepped frame by frame at 30 fps: video seek, then HUD draw, then a screenshot | Playwright + `index.html` |
| 4. Mux | Frames are encoded to H.264 and the original audio goes back underneath | ffmpeg |

## Files

| File | What it is |
|---|---|
| `index.html` | The whole visual: footage panel, HUD, subtitles, keywords, final card. No build, no dependencies |
| `render.py` | Face tracking and the frame-by-frame renderer |
| `build.sh` | The full pipeline in one command |
| `requirements.txt` | Python packages |

## Run it

```bash
pip install -r requirements.txt
playwright install chromium
./build.sh source.mp4 3 astra_lipread.mp4
```

- `3` is the second in the source clip where the scene starts.
- If your clip is framed differently, set `CROP=W:H:X:Y` before the command.
- If the names end up on the wrong faces, add `--swap`.

### Live mode (screen recording)

1. Open `index.html` and drag a video onto the page.
2. Drag the boxes onto the faces.
3. Press `H` to hide the setup, `F` for fullscreen and `Space` to play.

## Edit the conversation

Everything is in the `CONFIG` block at the top of the script in `index.html`:

- `LINES`: the subtitles, with timing and speaker
- `KEYWORDS`: what lights up and when
- `NAMES`: speaker names
- `FINAL_AT`, `TOTAL`: when the final card appears and how long the video runs

---

<sub>For entertainment only. The demo is staged. No lip-reading model is involved: the subtitles come from the `LINES` config and are fictional. Nobody knows what was actually said. Source footage belongs to its respective owners.</sub>
