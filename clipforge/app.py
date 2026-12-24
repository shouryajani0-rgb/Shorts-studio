import json, os, re, shutil, subprocess, uuid
from pathlib import Path
import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

load_dotenv()
ROOT=Path(__file__).resolve().parent
UPLOADS=ROOT/"data"/"uploads"; OUTPUTS=ROOT/"data"/"clips"
for p in (UPLOADS,OUTPUTS): p.mkdir(parents=True,exist_ok=True)
app=Flask(__name__); app.secret_key=os.getenv("SECRET_KEY","local-dev-only")
app.config["MAX_CONTENT_LENGTH"]=int(os.getenv("MAX_UPLOAD_MB","500"))*1024*1024
jobs={}; ALLOWED={".mp4",".mov",".mkv",".webm",".m4v"}
HOOK={"secret","mistake","shocking","surprising","never","why","how","truth","finally","insane","important","nobody","actually","instead","fastest","worst","best","changed"}

def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True)
 if r.returncode: raise RuntimeError((r.stderr or r.stdout or "Command failed")[-1400:])
 return r.stdout.strip()
def duration(path):
 return float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)]))
def seconds(s):
 try:
  n=0
  for x in s.replace(",",".").split(":"): n=n*60+float(x)
  return n
 except ValueError: return None
def parse_transcript(raw,dur):
 rows=[]
 for line in raw.splitlines():
  line=line.strip()
  if not line: continue
  m=re.match(r"^\[?(\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?)\]?\s*[-–:]?\s*(.*)$",line)
  rows.append({"start":seconds(m.group(1)) if m and m.group(2).strip() else None,"text":m.group(2).strip() if m and m.group(2).strip() else line})
 if not rows:return []
 known=[(i,x["start"]) for i,x in enumerate(rows) if x["start"] is not None]
 if not known:
  for i,x in enumerate(rows): x["start"]=i*dur/len(rows) if dur else i*8
 else:
  for i,x in enumerate(rows):
   if x["start"] is None:
    before=[z for z in known if z[0]<i]; after=[z for z in known if z[0]>i]
    if before and after:
     j,t=before[-1]; k,u=after[0]; x["start"]=t+(u-t)*(i-j)/(k-j)
    elif before:x["start"]=before[-1][1]+5
    else:x["start"]=max(0,known[0][1]-5)
 for i,x in enumerate(rows):
  x["start"]=max(0,min(float(x["start"]),max(0,dur-1)))
  x["end"]=min(dur,max(x["start"]+3,rows[i+1]["start"] if i+1<len(rows) else x["start"]+9))
 return rows
def local_rank(rows,dur):
 out=[]
 for i,x in enumerate(rows):
  words=re.findall(r"[a-z']+",x["text"].lower())
  if not words:continue
  hooks=sum(w in HOOK for w in words)
  score=min(10,round(4+hooks*.7+(1.2 if "?" in x["text"] else 0)+(.7 if "!" in x["text"] else 0)+min(len(words)/18,1.4),1))
  a=max(0,x["start"]-2); b=min(dur,max(x["end"]+2,a+12))
  if b-a>58:b=a+58
  out.append({"id":str(i),"start":round(a,2),"end":round(b,2),"duration":round(b-a,1),"score":score,"reason":"Strong hook or emphasis" if hooks or "?" in x["text"] else "Self-contained transcript segment","text":x["text"]})
 return sorted(out,key=lambda x:x["score"],reverse=True)[:12]
def ai_rank(rows,dur):
 key=os.getenv("GEMINI_API_KEY")
 if not key:return None
 model=os.getenv("GEMINI_MODEL","gemini-2.0-flash")
 prompt="Return ONLY a JSON array of up to 8 compelling video moments. Each object: start and end in seconds, score 1-10, reason, text. Keep clips 15-55 seconds and within duration. Do not invent dialogue. Prefer strong hooks, surprising claims, useful insights and standalone context. Duration "+str(dur)+". Transcript: "+json.dumps(rows,ensure_ascii=False)
 r=requests.post("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",params={"key":key},json={"contents":[{"parts":[{"text":prompt}]}]},timeout=45); r.raise_for_status()
 txt=r.json()["candidates"][0]["content"]["parts"][0]["text"]; match=re.search(r"\[.*\]",txt,re.S)
 if not match:raise ValueError("Unexpected Gemini response")
 items=json.loads(match.group(0)); out=[]
 for i,x in enumerate(items[:8]):
  a=max(0,float(x["start"])); b=min(dur,float(x["end"]))
  if b>a+2:out.append({"id":str(i),"start":round(a,2),"end":round(b,2),"duration":round(b-a,1),"score":max(1,min(10,float(x.get("score",7)))),"reason":str(x.get("reason","AI selected"))[:200],"text":str(x.get("text",""))[:400]})
 return sorted(out,key=lambda x:x["score"],reverse=True)
def captions(path):
 if not path:return ""
 lines=[]
 for line in path.read_text(encoding="utf-8",errors="ignore").splitlines():
  line=line.strip()
  if not line or line=="WEBVTT" or "-->" in line or line.isdigit():continue
  line=re.sub(r"<[^>]+>","",line)
  if line and (not lines or lines[-1]!=line):lines.append(line)
 return "\n".join(lines)

@app.get("/")
def home():return render_template("index.html")
@app.post("/api/upload")
def upload():
 f=request.files.get("video")
 if not f or not f.filename:return jsonify(error="Choose a video file."),400
 name=secure_filename(f.filename)
 if Path(name).suffix.lower() not in ALLOWED:return jsonify(error="Use MP4, MOV, MKV, WebM or M4V."),400
 token=uuid.uuid4().hex; path=UPLOADS/(token+"_"+name); f.save(path)
 try:d=duration(path)
 except Exception as e:path.unlink(missing_ok=True); return jsonify(error="Could not read video. Check FFmpeg. "+str(e)),400
 jobs[token]={"path":path,"duration":d}
 return jsonify(id=token,name=name,duration=round(d,2))
@app.post("/api/import-url")
def import_url():
 url=(request.json or {}).get("url","").strip()
 if not re.match(r"^https?://",url):return jsonify(error="Enter a valid http(s) URL."),400
 token=uuid.uuid4().hex; folder=UPLOADS/token; folder.mkdir()
 try:
  run(["yt-dlp","--no-playlist","-f","bv*[height<=1080]+ba/b[height<=1080]/best","--merge-output-format","mp4","-o",str(folder/"video.%(ext)s"),url])
  vids=[p for p in folder.iterdir() if p.suffix.lower() in ALLOWED]
  if not vids:raise RuntimeError("No supported video downloaded")
  path=vids[0]; d=duration(path)
  subprocess.run(["yt-dlp","--skip-download","--write-auto-subs","--write-subs","--sub-langs","en.*,en","--sub-format","vtt","-o",str(folder/"captions.%(ext)s"),url],capture_output=True,text=True,timeout=90)
  subs=list(folder.glob("*.vtt")); transcript=captions(subs[0]) if subs else ""
  jobs[token]={"path":path,"duration":d}
  return jsonify(id=token,name=path.name,duration=round(d,2),transcript=transcript)
 except Exception as e:
  shutil.rmtree(folder,ignore_errors=True)
  return jsonify(error="Import failed: "+str(e)[-800:]+". Try a permitted upload or paste a transcript."),400
@app.post("/api/analyze")
def analyze():
 data=request.json or {}; job=jobs.get(data.get("id"))
 if not job:return jsonify(error="Video session expired. Upload it again."),404
 rows=parse_transcript(data.get("transcript",""),job["duration"])
 if not rows:return jsonify(error="Paste a transcript, one thought per line. Optional timestamp: [00:01:12]."),400
 try:
  result=ai_rank(rows,job["duration"]); mode="Gemini AI" if result is not None else "Local ranking"
  return jsonify(moments=result if result is not None else local_rank(rows,job["duration"]),mode=mode)
 except Exception as e:return jsonify(error="Gemini ranking failed: "+str(e)+". Check your API key or remove it for local ranking."),502
def srt_time(sec):
 ms=int(max(0,sec)*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
 return f"{h:02}:{m:02}:{s:02},{ms:03}"
@app.post("/api/render")
def render_clip():
 data=request.json or {}; job=jobs.get(data.get("id"))
 if not job:return jsonify(error="Video session expired. Upload it again."),404
 try:
  a,b=float(data["start"]),float(data["end"]); dur=job["duration"]
  if a<0 or b<=a or b>dur+.5 or b-a>90:return jsonify(error="Invalid clip range (maximum 90 seconds)."),400
  token=uuid.uuid4().hex[:12]; out=OUTPUTS/("clip_"+token+".mp4")
  vf="crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
  run(["ffmpeg","-y","-ss",str(a),"-i",str(job["path"]),"-t",str(b-a),"-vf",vf,"-c:v","libx264","-preset","veryfast","-crf","23","-c:a","aac","-b:a","128k","-movflags","+faststart",str(out)])
  sub=OUTPUTS/("clip_"+token+".srt"); caption=str(data.get("caption","")).strip()
  if caption:sub.write_text("1\n"+srt_time(0)+" --> "+srt_time(b-a)+"\n"+caption+"\n",encoding="utf-8")
  return jsonify(video="/download/"+out.name,subtitle="/download/"+sub.name if sub.exists() else None)
 except Exception as e:return jsonify(error="Render failed: "+str(e)),500
@app.get("/download/<path:name>")
def download(name):return send_from_directory(OUTPUTS,name,as_attachment=True)
@app.errorhandler(413)
def too_large(_):return jsonify(error="Upload exceeds configured size limit."),413
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.getenv("PORT","5000")),debug=False)
