# ClipForge

Standalone video-to-shorts workspace. Upload a video or import a publicly accessible URL, paste a transcript, rank moments, and render vertical MP4 clips.

## Requirements
Python 3.10+, FFmpeg and FFprobe on PATH.

## Run
```bash
cd clipforge
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```
Open http://127.0.0.1:5000.

Set GEMINI_API_KEY in .env for AI-assisted moment ranking. Without it, a local heuristic ranks transcript segments. Never commit API keys.

Transcript format: one thought per line. Optional timestamps: [00:01:12] The surprising part is nobody expected this.

URL importing uses yt-dlp and depends on source availability and platform restrictions. Use only content you own or are permitted to edit. Upload a local file if URL import is unavailable.

The included Dockerfile installs FFmpeg. For public deployment, use a persistent volume, set a strong SECRET_KEY, and add authentication and rate limiting. This starter stores files locally and does not include user accounts.
