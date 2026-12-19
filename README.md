# Shorts Studio

A footage-first vertical Shorts renderer alongside the existing React/Vite planning UI. It retrieves moving stock clips from Pexels, creates narration, burns captions into footage, and exports an MP4.

## Python video renderer

Requires Python 3.10+ and internet access.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000. Obtain a free Pexels API key at https://www.pexels.com/api/ and paste it into the form. The key is used only for the current render and is not persisted.

## Rendering notes

- Uses real, moving Pexels stock footage, cropped to 1080x1920 at 30 fps.
- Narration uses the community-maintained `edge-tts` package and Microsoft's Edge online speech endpoint. This is not an official Microsoft developer API; availability and terms may change.
- The script generator is a lightweight template in this MVP, not a connected LLM.
- Music is not bundled. Add music you have rights to use after export.
- Review each clip and verify its license/usage requirements before publishing.

## Deployment

The included `render.yaml` can be used as a Render Blueprint. Free Render services may sleep when idle and have limited CPU, memory, and request duration; a render may time out for longer videos.
