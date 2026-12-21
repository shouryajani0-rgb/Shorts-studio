# Shorts Studio

**A footage-first toolkit for producing vertical short-form videos.**

Shorts Studio combines stock-footage retrieval, narration, captions, and MP4 rendering in a small Python web application. The repository also contains the project's planning UI.

> **Project status:** early-stage MVP. The script generator is template-based; it is not currently connected to an LLM.

## Current capabilities

- Retrieves moving stock footage through the Pexels API.
- Builds vertical videos at 1080 × 1920 and 30 fps.
- Generates narration with the community-maintained `edge-tts` package.
- Burns captions into the rendered footage.
- Exports an MP4 file.
- Provides a lightweight browser interface for starting a render.

## Requirements

- Python 3.10 or newer
- Internet access
- A free Pexels API key
- FFmpeg support provided through the project's dependencies

## Run locally

```bash
git clone https://github.com/shouryajani0-rgb/Shorts-studio.git
cd Shorts-studio

python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open [http://localhost:5000](http://localhost:5000), then provide a Pexels API key in the render form. The key is used for the current render and is not intended to be persisted by the application.

## How a render works

1. The user supplies the video topic and render inputs.
2. The MVP creates a draft script using local templates.
3. The renderer retrieves relevant stock footage from Pexels.
4. Narration and captions are generated and assembled with the footage.
5. The application exports a vertical MP4 for review.

Implementation details may change as the project develops.

## Important limitations

- Script generation is template-based; no LLM provider is integrated at present.
- Narration uses `edge-tts`, a community-maintained package that accesses Microsoft's online speech service. It is not an official Microsoft developer API, and availability or terms may change.
- Music is not bundled. Only add audio that you have permission to use.
- Check the license and usage requirements for every stock clip before publishing.
- Free hosting tiers may sleep when idle and impose CPU, memory, and request-duration limits. Longer renders may time out.

## Configuration and secrets

Do not commit API keys, access tokens, passwords, or private environment files. Use local environment variables or the hosting provider's secret-management interface for any future server-side credentials.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution workflow. The project roadmap is tracked through GitHub Issues; proposed work should be clearly distinguished from implemented functionality.

## License

No license has been added yet. Until a license is selected, all rights remain with the respective copyright holders and reuse should not be assumed.
