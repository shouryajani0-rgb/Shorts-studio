# ClipForge

Standalone video-to-shorts workspace. Upload a video or import a publicly accessible URL, paste a transcript, rank moments, and render vertical MP4 clips with optional SRT subtitle sidecars.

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

URL importing uses yt-dlp and attempts to retrieve English auto-captions where available. Access depends on source availability and platform restrictions. Use only content you own or are permitted to edit. Upload a local file if URL import is unavailable. For uploaded files, provide the transcript manually.

Exports are 9:16 MP4 files. If caption text is entered for a moment, ClipForge also creates a downloadable SRT sidecar; captions are not burned into the MP4 in this version.

The included Dockerfile installs FFmpeg. For public deployment, use a persistent volume, set a strong SECRET_KEY, and add authentication and rate limiting. This starter stores files locally and does not include user accounts.

## Deploy the backend for the Android app

The Android APK is a lightweight client; FFmpeg and video analysis run on the server. Deploy the `clipforge` folder as a Docker web service (for example, from the `clipforge-app` branch on Render):

- Runtime: Docker
- Dockerfile path: `clipforge/Dockerfile`
- Docker context: `clipforge`
- Health-check path: `/health`
- Set `SECRET_KEY` to a long random value.
- Optional: set `GEMINI_API_KEY` for AI-assisted moment ranking. Without it, local transcript ranking is used.
- Set `MAX_UPLOAD_MB` to the upload size you can support.

After deployment, copy the service's HTTPS URL into the Android app. The free hosting tier may sleep when idle and uses temporary storage; uploaded videos and rendered clips are not permanent. This starter has no user accounts, authentication, or multi-user isolation, so do not expose it publicly for sensitive/private videos without adding those controls.

## Private, single-user deployment

The Render Blueprint at the repository root creates a private-by-password backend. It generates `APP_PASSWORD` and `SECRET_KEY` values automatically. After deployment, open the service's Environment page in Render and reveal/copy `APP_PASSWORD`; enter that password on the ClipForge sign-in screen. Keep it private. The APK uses the deployed HTTPS service URL and stores the server address locally; the password is handled by the server's secure session cookie.

The app is intended for one owner, but this is password protection rather than a full user-management system. Do not share the password. The free host may sleep while idle and local container storage may be temporary, so download finished clips promptly. No Gemini key is required; transcript-based local ranking works without one.
