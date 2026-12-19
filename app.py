import asyncio
import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

import edge_tts
import requests
from flask import Flask, request, render_template_string, send_file, flash, redirect, url_for
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "shorts-studio-local-dev")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PEXELS_API = "https://api.pexels.com/videos/search"

PAGE = """
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Shorts Studio</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b0d12;color:#f4f5f7;font:15px Inter,system-ui,sans-serif}
main{max-width:850px;margin:36px auto;padding:0 18px}.top{display:flex;align-items:center;gap:12px;margin-bottom:26px}
.logo{width:42px;height:42px;border-radius:13px;background:#c6ff52;color:#111;display:grid;place-items:center;font-weight:900;font-size:20px}
h1{font-size:25px;margin:0}p{color:#9ba3b4;line-height:1.55}.panel{background:#141821;border:1px solid #252c39;border-radius:18px;padding:22px;margin:16px 0}
label{display:block;font-weight:650;margin:16px 0 7px}input,select,textarea{width:100%;background:#0d1119;color:#f4f5f7;border:1px solid #343d4c;border-radius:10px;padding:12px;font:inherit}
textarea{min-height:90px;resize:vertical}.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.btn{margin-top:20px;background:#c6ff52;color:#10130a;border:0;border-radius:11px;padding:14px 19px;font-weight:800;font-size:15px;width:100%;cursor:pointer}
.note{font-size:13px;color:#8993a5}.error{background:#422025;color:#ffd6dc;padding:12px;border-radius:10px}.success{background:#1b3526;color:#caffd7;padding:12px;border-radius:10px}a{color:#c6ff52}
@media(max-width:600px){.grid{grid-template-columns:1fr}main{margin:22px auto}.panel{padding:17px}}
</style></head><body><main><div class="top"><div class="logo">S</div><div><h1>Shorts Studio</h1><div class="note">Footage-first video builder · vertical MP4</div></div></div>
<p>Create a narrated Short from real stock footage. This renderer cuts moving video clips to the voiceover and burns captions into the final MP4.</p>
{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="error">{{m}}</div>{% endfor %}{% endwith %}
<form class="panel" action="/render" method="post">
<label>Video topic</label><input name="topic" value="Why your brain resists starting" maxlength="120" required>
<div class="grid"><div><label>Length</label><select name="duration"><option value="30">30 seconds</option><option value="45" selected>45 seconds</option><option value="60">60 seconds</option></select></div>
<div><label>Narrator voice</label><select name="voice"><option value="en-US-GuyNeural">Guy · US</option><option value="en-US-JennyNeural">Jenny · US</option><option value="en-GB-RyanNeural">Ryan · UK</option><option value="en-IN-NeerjaNeural">Neerja · India</option></select></div></div>
<label>Pexels API key</label><input type="password" name="pexels_key" placeholder="Paste your free Pexels API key" required>
<div class="note">Get a free key from <a href="https://www.pexels.com/api/" target="_blank" rel="noreferrer">Pexels API</a>. Your key is used for this render only and is not saved.</div>
<label>Optional background music (MP3/WAV)</label><input type="file" name="music" accept="audio/*" form="renderform" disabled>
<p class="note">Music is intentionally omitted in this first renderer to avoid adding unlicensed tracks. Add your own licensed music in your video editor after export.</p>
<button class="btn" type="submit">Render my Short</button></form>
<p class="note">Voice uses the community-maintained edge-tts package and Microsoft's Edge online speech endpoint; it is not an official Microsoft developer API and availability can change. Pexels footage remains subject to its license and API terms. Review footage before publishing.</p>
</main></body></html>
"""

def make_script(topic, duration):
    clean = re.sub(r"[^\w\s'-]", "", topic).strip()
    # Short, narration-ready documentary structure. The footage is selected from Pexels per scene.
    words = max(55, int(duration * 2.35))
    title = clean[:1].upper() + clean[1:]
    beats = [
        ("The hook", f"Here's something most people miss about {clean.lower()}. It isn't usually a lack of ability. The real problem is what happens in the moments before you begin."),
        ("The explanation", "Your brain is built to conserve effort. When a task feels vague or enormous, it can treat the uncertainty like a reason to delay. So you plan, scroll, and wait to feel ready."),
        ("The shift", "Make the next action smaller and more specific. Instead of promising to finish everything, decide what you can do in the next five minutes. Open the document. Write one line. Take the first step."),
        ("The takeaway", "Starting creates information and momentum. You do not need a perfect mood to begin. You need a clear next action. Make it small, start now, and let the next step become obvious.")
    ]
    text = " ".join(x[1] for x in beats)
    tokens = text.split()
    target = min(len(tokens), words)
    text = " ".join(tokens[:target]).rstrip(" ,;:")
    if not text.endswith((".", "!", "?")):
        text += "."
    return title, text

def split_scenes(script, count=4):
    sentences = re.split(r"(?<=[.!?])\s+", script)
    groups = [[] for _ in range(count)]
    for i, sentence in enumerate(sentences):
        groups[min(count-1, i*count//max(1,len(sentences)))].append(sentence)
    queries = ["person thinking at desk cinematic", "busy city people walking cinematic", "hands writing notebook close up", "person walking sunrise cinematic"]
    return [{"text":" ".join(g), "query":queries[i]} for i,g in enumerate(groups) if g]

def pexels_video(key, query):
    r = requests.get(PEXELS_API, headers={"Authorization": key}, params={"query":query,"per_page":8,"orientation":"portrait"}, timeout=25)
    r.raise_for_status()
    videos = r.json().get("videos", [])
    if not videos:
        raise RuntimeError("Pexels returned no footage for: " + query)
    # Prefer portrait files and reasonable resolution, avoid tiny previews.
    for video in videos:
        files = sorted(video.get("video_files", []), key=lambda f: (f.get("width",0)*f.get("height",0)), reverse=True)
        candidates = [f for f in files if f.get("file_type") == "video/mp4" and f.get("width",0) >= 480]
        if candidates:
            return candidates[0]["link"]
    raise RuntimeError("No usable MP4 footage found for: " + query)

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-1800:])

def audio_duration(path):
    # imageio-ffmpeg ships ffmpeg; use ffmpeg's -i duration output as a portable fallback.
    p = subprocess.run([FFMPEG, "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        raise RuntimeError("Could not determine narration duration.")
    return int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))

def caption_png(text, path):
    im = Image.new("RGBA", (1080, 1920), (0,0,0,0))
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 58)
    except OSError:
        font = ImageFont.load_default()
    lines = textwrap.wrap(text, width=25)[:3]
    y = 1430
    for line in lines:
        box = draw.textbbox((0,0), line, font=font, stroke_width=2)
        x = (1080-(box[2]-box[0]))//2
        draw.text((x,y), line, font=font, fill="white", stroke_width=3, stroke_fill="#101010")
        y += 78
    im.save(path)

@app.route("/", methods=["GET"])
def home():
    return render_template_string(PAGE)

@app.route("/render", methods=["POST"])
def render():
    topic = request.form.get("topic","").strip()
    key = request.form.get("pexels_key","").strip()
    duration_target = int(request.form.get("duration","45"))
    voice = request.form.get("voice","en-US-GuyNeural")
    if not topic or not key:
        flash("Enter a topic and a Pexels API key.")
        return redirect(url_for("home"))
    work = Path(tempfile.mkdtemp(prefix="shorts_"))
    try:
        title, script = make_script(topic, duration_target)
        voice_path = work/"voice.mp3"
        asyncio.run(edge_tts.Communicate(script, voice).save(str(voice_path)))
        total = audio_duration(voice_path)
        scenes = split_scenes(script, 4)
        segments = []
        for i, scene in enumerate(scenes):
            url = pexels_video(key, scene["query"])
            raw = work/f"raw_{i}.mp4"
            resp = requests.get(url, timeout=60)
            resp.raise_for_status()
            raw.write_bytes(resp.content)
            # Equal-length moving footage segments, cropped to fill a 9:16 canvas.
            seg = work/f"seg_{i}.mp4"
            segdur = total/len(scenes)
            run([FFMPEG,"-y","-stream_loop","-1","-i",str(raw),"-t",str(segdur),"-an","-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(seg)])
            cap = work/f"cap_{i}.png"
            caption_png(scene["text"], cap)
            out = work/f"captioned_{i}.mp4"
            run([FFMPEG,"-y","-i",str(seg),"-loop","1","-i",str(cap),"-t",str(segdur),"-filter_complex","[0:v][1:v]overlay=0:0:format=auto[v]","-map","[v]","-an","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(out)])
            segments.append(out)
        concat_file = work/"concat.txt"
        concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in segments))
        joined = work/"joined.mp4"
        run([FFMPEG,"-y","-f","concat","-safe","0","-i",str(concat_file),"-c","copy",str(joined)])
        final = work/"shorts-studio-export.mp4"
        run([FFMPEG,"-y","-i",str(joined),"-i",str(voice_path),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(final)])
        return send_file(final, as_attachment=True, download_name="shorts-studio-short.mp4", mimetype="video/mp4")
    except Exception as exc:
        flash("Render failed: " + str(exc)[:700])
        return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
