# ClipForge Android shell

This Android project packages the ClipForge web interface in a lightweight Android WebView. It supports the Android file picker so users can select a video from the phone.

## Important architecture note

This is a client app, not an offline video editor. Video analysis and FFmpeg rendering still run on the ClipForge Flask server. The first launch asks for the server's HTTPS address. The server must be deployed separately before the app can process videos.

## Build

The GitHub Actions workflow at `.github/workflows/clipforge-android.yml` builds a debug APK when manually dispatched or when Android project files change. Download `app-debug.apk` from the workflow run's Artifacts section.

## Device compatibility

Minimum Android version: 6.0 (API 23). Designed to run on Android 13 devices. Actual performance depends mainly on the server and network because video processing is server-side.

## Current limitations

- No offline rendering.
- No Play Store signing/release bundle yet; CI produces a debug APK for testing.
- Server URL must be HTTPS and reachable from the phone.
- The Flask server currently stores jobs and files locally/in memory; production deployment needs persistent storage, job cleanup, authentication and upload limits.
