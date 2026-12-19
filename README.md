# Shorts Studio

A free-first short-form video planning workspace.

## Current MVP
- Create an editable four-part short-video outline from a topic and audience.
- Edit scene titles, visual directions, and voiceover copy.
- Preview the script with the device/browser speech synthesis engine.
- Export a plain-text script or JSON project file.

## Run locally
```bash
npm install
npm run dev
```

## Build
```bash
npm run build
```

## Important limitations
The outline builder is a local template-based drafting aid, not a connected generative-AI model. Voice preview uses the browser's speech engine and does not create a downloadable voice track. Video rendering, stock-media retrieval, and external AI integrations are not included yet.

## Stack
React + Vite + Lucide React.