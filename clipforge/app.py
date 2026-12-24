import json, os, re, shutil, subprocess, uuid
from pathlib import Path
import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_from_directory, session, redirect, url_for
from werkzeug.utils import secure_filename

load_dotenv()
ROOT=Path(__file__).resolve().parent
UPLOADS=ROOT/"data"/"uploads"; OUTPUTS=ROOT/"data"/"clips"
for p in (UPLOADS,OUTPUTS): p.mkdir(parents=True,exist_ok=True)
app=Flask(__name__); app.secret_key=os.getenv("SECRET_KEY","local-dev-only")
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE","1")=="1")
APP_PASSWORD=os.getenv("APP_PASSWORD","")
LOGIN_ATTEMPTS={}
app.config["MAX_CONTENT_LENGTH"]=int(os.getenv("MAX_UPLOAD_MB","500"))*1024*1024
jobs={}; ALLOWED={".mp4",".mov",".mkv",".webm",".m4v"}
HOOK={"secret","mistake","shocking","surprising","never","why","how","truth","finally","insane","important","nobody","actually","instead","fastest","worst","best","changed"}

def run(cmd, timeout=900):
 try:
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
 except subprocess.TimeoutExpired:
  raise RuntimeError("Processing timed out. Try a shorter video or clip.")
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
 rows.sort(key=lambda x:x["start"])
 for i,x in enumerate(rows):
  x["start"]=max(0,min(float(x["start"]),max(0,dur-1)))
  x["end"]=min(dur,max(x["start"]+3,rows[i+1]["start"] if i+1<len(rows) else x["start"]+9))
 return rows
def local_rank(rows,dur):
 # Build overlapping, context-rich windows instead of selecting isolated transcript lines.
 out=[]; seen=set()
 for i,row in enumerate(rows):
  start=max(0,row["start"]-3)
  for j in range(i,min(len(rows),i+12)):
   end=min(dur,rows[j]["end"]+2)
   length=end-start
   if length<15: continue
   if length>55: break
   group=rows[i:j+1]
   text=" ".join(x["text"] for x in group)
   words=re.findall(r"[a-z']+",text.lower())
   if len(words)<12: continue
   hooks=sum(w in HOOK for w in words)
   questions=text.count("?"); emphasis=text.count("!")
   # Favor complete, self-contained moments with a strong opening and useful context.
   score=4.2+min(hooks*.55,2.2)+min(questions*.35,.7)+min(emphasis*.2,.4)
   score+=min(len(set(words))/35,1.0)+min(len(words)/95,.8)
   score=round(min(9.8,score),1)
   key=(round(start/8),round(end/8))
   if key in seen: continue
   seen.add(key)
   out.append({"id":str(i)+"-"+str(j),"start":round(start,2),"end":round(end,2),
    "duration":round(length,1),"score":score,
    "reason":"Strong hook, emphasis and enough surrounding context" if hooks or questions else "Context-rich transcript segment",
    "text":text[:500]})
 # Remove near-duplicate overlapping windows, keeping the stronger candidate.
 out.sort(key=lambda x:x["score"],reverse=True); selected=[]
 for item in out:
  overlap=False
  for chosen in selected:
   intersection=max(0,min(item["end"],chosen["end"])-max(item["start"],chosen["start"]))
   union=max(item["end"],chosen["end"])-min(item["start"],chosen["start"])
   if union and intersection/union>.65: overlap=True; break
  if not overlap:selected.append(item)
  if len(selected)==8:break
 return selected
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

@app.get("/health")
def health():return jsonify(status="ok",service="clipforge")

@app.before_request
def require_personal_login():
 if request.endpoint in ("health","login","login_post","static") or request.path.startswith("/static/"):
  return None
 if not APP_PASSWORD:
  if request.path.startswith("/api/"):return jsonify(error="Server owner must configure APP_PASSWORD."),503
  return "Server setup incomplete: configure APP_PASSWORD.",503
 if not session.get("authenticated"):
  if request.path.startswith("/api/"):return jsonify(error="Please sign in to your private ClipForge server."),401
  return redirect(url_for("login"))
 return None

@app.get("/login")
def login():return render_template("login.html")

@app.post("/login")
def login_post():
 ip=request.headers.get("X-Forwarded-For",request.remote_addr or "unknown").split(",")[0].strip()
 count,until=LOGIN_ATTEMPTS.get(ip,(0,0))
 import time
 now=time.time()
 if now<until:return jsonify(error="Too many attempts. Wait a few minutes and retry."),429
 supplied=(request.form.get("password") or ((request.get_json(silent=True) or {}).get("password","")))
 import hmac
 if not hmac.compare_digest(supplied,APP_PASSWORD):
  count+=1; LOGIN_ATTEMPTS[ip]=(count,now+300 if count>=8 else 0)
  return jsonify(error="Incorrect password."),401
 LOGIN_ATTEMPTS.pop(ip,None); session.clear(); session["authenticated"]=True
 return jsonify(ok=True)

@app.post("/logout")
def logout():session.clear();return redirect(url_for("login"))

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
 if len(url)>2048 or not re.match(r"^https?://",url):return jsonify(error="Enter a valid http(s) URL under 2,048 characters."),400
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
  vf="crop='min(iw,ih*9/16)':ih:(iw-ow)/2:0,scale=1080:1920"
  run(["ffmpeg","-y","-ss",str(a),"-i",str(job["path"]),"-t",str(b-a),"-vf",vf,"-c:v","libx264","-preset","veryfast","-crf","23","-threads","2","-c:a","aac","-b:a","128k","-movflags","+faststart",str(out)],timeout=600)
  sub=OUTPUTS/("clip_"+token+".srt"); caption=str(data.get("caption","")).strip()
  if caption:sub.write_text("1\n"+srt_time(0)+" --> "+srt_time(b-a)+"\n"+caption+"\n",encoding="utf-8")
  return jsonify(video="/download/"+out.name,subtitle="/download/"+sub.name if sub.exists() else None)
 except Exception as e:return jsonify(error="Render failed: "+str(e)),500
@app.get("/download/<path:name>")
def download(name):return send_from_directory(OUTPUTS,name,as_attachment=True)
@app.errorhandler(413)
def too_large(_):return jsonify(error="Upload exceeds configured size limit."),413
if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.getenv("PORT","5000")),debug=False)
