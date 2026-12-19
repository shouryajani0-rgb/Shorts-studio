import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { Clapperboard, WandSparkles, FileText, Mic2, Download, Play, Pause, Plus, Trash2, Copy, Check, Film, Clock3, Sparkles, ChevronDown } from "lucide-react";
import "./style.css";

const starterScenes = [
  { title: "The hook", time: "0–3s", visual: "A surprising close-up or bold visual that creates curiosity.", voice: "Most people think getting better takes years. But they're missing one thing." },
  { title: "Build the idea", time: "3–15s", visual: "Show the problem, then cut to a simple visual example.", voice: "Small improvements compound. A focused ten minutes every day can change what you know over a month." },
  { title: "The payoff", time: "15–27s", visual: "A clean sequence of progress moments, with the key phrase on screen.", voice: "The secret isn't doing everything. It's repeating the right thing consistently." },
  { title: "Close", time: "27–32s", visual: "End on a clear title card and a subtle camera push.", voice: "Pick one skill. Start today. Follow for more practical ideas." }
];

function App() {
  const [topic, setTopic] = useState("The power of learning one skill every day");
  const [audience, setAudience] = useState("Curious students and young creators");
  const [style, setStyle] = useState("Fast-paced documentary");
  const [duration, setDuration] = useState("30");
  const [scenes, setScenes] = useState(starterScenes);
  const [active, setActive] = useState(0);
  const [notice, setNotice] = useState("");
  const [playing, setPlaying] = useState(false);

  const fullScript = useMemo(() => scenes.map(s => s.voice).join(" "), [scenes]);
  const wordCount = fullScript.trim() ? fullScript.trim().split(/\s+/).length : 0;

  function makeDraft() {
    const clean = topic.trim() || "A useful idea";
    const audienceText = audience.trim() || "general viewers";
    setScenes([
      { title: "The hook", time: "0–3s", visual: "Open with a striking image that makes the viewer pause. Use a short on-screen phrase.", voice: `What if ${clean.toLowerCase()} is simpler than you think?` },
      { title: "The context", time: "3–12s", visual: "Show the common misconception or problem with two quick visual cuts.", voice: `Most ${audienceText.toLowerCase()} overlook the small details. They chase big results before building a repeatable process.` },
      { title: "The useful insight", time: "12–24s", visual: "Demonstrate one practical example. Highlight the important words as captions.", voice: `Start small, measure what works, and repeat it. A clear system beats random bursts of effort.` },
      { title: "The close", time: "24–${duration}s", visual: "Finish with a simple summary card and a direct call to action.", voice: `Remember: progress comes from consistent action. Save this idea and put it into practice.` }
    ]);
    setActive(0);
    setNotice("A first-draft structure is ready. Edit the wording to make it accurate and original.");
    window.setTimeout(() => setNotice(""), 4500);
  }

  function updateScene(index, key, value) {
    setScenes(current => current.map((scene, i) => i === index ? { ...scene, [key]: value } : scene));
  }

  function exportText() {
    const text = `SHORTS STUDIO — VIDEO PLAN\nTopic: ${topic}\nStyle: ${style}\nTarget duration: ${duration}s\n\n` +
      scenes.map((s, i) => `${i + 1}. ${s.title} (${s.time})\nVISUAL: ${s.visual}\nVOICEOVER: ${s.voice}\n`).join("\n");
    download("shorts-studio-script.txt", text, "text/plain");
  }

  function exportProject() {
    download("shorts-studio-project.json", JSON.stringify({ topic, audience, style, duration, scenes }, null, 2), "application/json");
  }

  function download(name, content, type) {
    const url = URL.createObjectURL(new Blob([content], { type }));
    const a = document.createElement("a");
    a.href = url; a.download = name; a.click();
    URL.revokeObjectURL(url);
  }

  function speak() {
    if (!("speechSynthesis" in window)) {
      setNotice("Speech preview is not supported in this browser.");
      return;
    }
    if (playing) {
      window.speechSynthesis.cancel(); setPlaying(false); return;
    }
    const utterance = new SpeechSynthesisUtterance(fullScript);
    utterance.rate = 1.02;
    utterance.onend = () => setPlaying(false);
    utterance.onerror = () => setPlaying(false);
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
    setPlaying(true);
  }

  async function copyScript() {
    try {
      await navigator.clipboard.writeText(fullScript);
      setNotice("Voiceover copied to clipboard.");
    } catch {
      setNotice("Clipboard access was blocked. Use Export script instead.");
    }
    window.setTimeout(() => setNotice(""), 3000);
  }

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Clapperboard size={20}/></div><span>shorts<span className="brand-light">studio</span></span></div>
      <div className="workspace-label">WORKSPACE</div>
      <button className="nav-item selected"><Film size={17}/> Video planner</button>
      <button className="nav-item" onClick={() => setNotice("The voiceover preview uses your browser's built-in speech engine.")}><Mic2 size={17}/> Voiceover</button>
      <button className="nav-item" onClick={exportProject}><FileText size={17}/> Project files</button>
      <div className="sidebar-bottom"><div className="free-pill"><Sparkles size={14}/> FREE WORKSPACE</div><p>Build the idea first.<br/>Polish every frame later.</p></div>
    </aside>

    <main className="main">
      <header className="topbar"><div><div className="eyebrow">CREATOR WORKSPACE / NEW PROJECT</div><h1>Video planner</h1></div><div className="top-actions"><span className="save-state"><span className="status-dot"/> Local draft</span><button className="button secondary" onClick={exportProject}><Download size={15}/> Export project</button></div></header>
      <section className="intro"><div><div className="intro-tag"><WandSparkles size={14}/> YOUR NEXT IDEA, STRUCTURED</div><h2>Make every second<br/><em>count.</em></h2><p>Turn a rough idea into a clear short-form video plan. Write, shape and prepare your next  vertical video.</p></div><div className="intro-art"><div className="art-ring ring-one"/><div className="art-ring ring-two"/><div className="art-card"><Play size={27} fill="currentColor"/><span>YOUR STORY<br/>STARTS HERE</span></div><div className="art-caption">9:16&nbsp; / &nbsp;SHORT FORM</div></div></section>

      <div className="content-grid">
        <section className="panel brief-panel">
          <div className="panel-heading"><div><span className="step">01</span><h3>Creative brief</h3></div><span className="tiny-label">PROJECT SETUP</span></div>
          <label>What's your video about?</label>
          <textarea className="topic-input" value={topic} onChange={e=>setTopic(e.target.value)} rows="2" placeholder="e.g. 5 facts that sound fake but are true"/>
          <div className="field-row"><div><label>Target audience</label><input value={audience} onChange={e=>setAudience(e.target.value)} /></div><div><label>Video style</label><div className="select-wrap"><select value={style} onChange={e=>setStyle(e.target.value)}><option>Fast-paced documentary</option><option>Educational explainer</option><option>Storytelling</option><option>Motivational</option><option>Comedy</option><option>Cinematic</option></select><ChevronDown size={14}/></div></div></div>
          <div className="duration-row"><div><label>Target duration</label><div className="duration-options">{["15","30","45","60"].map(d=><button key={d} className={duration===d?"duration active":"duration"} onClick={()=>setDuration(d)}>{d}s</button>)}</div></div><button className="button primary generate" onClick={makeDraft}><WandSparkles size={16}/> Build my outline</button></div>
          <div className="helper">Creates an editable starter outline locally. No paid AI API required.</div>
        </section>

        <section className="panel script-panel">
          <div className="panel-heading"><div><span className="step">02</span><h3>Script & scenes</h3></div><span className="tiny-label">{scenes.length} SCENES</span></div>
          <div className="scene-list">{scenes.map((scene,i)=><button key={i} className={active===i?"scene-tab active":"scene-tab"} onClick={()=>setActive(i)}><span className="scene-number">0{i+1}</span><span className="scene-name">{scene.title}</span><span className="scene-time">{scene.time}</span></button>)}</div>
          {scenes[active] && <div className="scene-editor"><div className="editor-title"><input value={scenes[active].title} onChange={e=>updateScene(active,"title",e.target.value)} aria-label="Scene title"/><span>{scenes[active].time}</span></div><label>VISUAL DIRECTION</label><textarea value={scenes[active].visual} onChange={e=>updateScene(active,"visual",e.target.value)} rows="2"/><label>VOICEOVER</label><textarea className="voice-input" value={scenes[active].voice} onChange={e=>updateScene(active,"voice",e.target.value)} rows="3"/><div className="editor-footer"><button className="text-button" onClick={()=>setScenes(s=>s.filter((_,i)=>i!==active))} disabled={scenes.length===1}><Trash2 size={14}/> Remove scene</button><button className="text-button" onClick={()=>setScenes(s=>[...s,{title:"New scene",time:"Add timing",visual:"Describe what viewers should see.",voice:"Write the voiceover for this scene."}])}><Plus size={14}/> Add scene</button></div></div>}
          <div className="script-footer"><div className="word-count"><FileText size={14}/>{wordCount} words <span>·</span> ~{Math.max(1,Math.round(wordCount/2.5))} sec voiceover</div><div className="script-actions"><button className="button secondary small" onClick={copyScript}><Copy size={14}/> Copy</button><button className="button secondary small" onClick={exportText}><Download size={14}/> Export script</button></div></div>
        </section>

        <section className="panel voice-panel"><div className="panel-heading"><div><span className="step">03</span><h3>Voiceover preview</h3></div><span className="tiny-label">BROWSER AUDIO</span></div><div className="voice-preview"><div className="waveform">{Array.from({length:38},(_,i)=><i key={i} style={{height:`${12+((i*17)%31)}px`}}/>)}</div><div className="voice-meta"><span><Mic2 size={14}/> Browser speech voice</span><span><Clock3 size={14}/> ~{Math.max(1,Math.round(wordCount/2.5))} sec</span></div></div><div className="voice-controls"><button className="play-button" onClick={speak}>{playing?<Pause size={17} fill="currentColor"/>:<Play size={17} fill="currentColor"/>}</button><div><strong>{playing?"Playing preview":"Listen to your script"}</strong><span>Uses the speech engine available on this device.</span></div></div><div className="voice-note">Voice quality and available voices depend on your browser and device. This preview is not an exported audio file.</div></section>
      </div>
      {notice && <div className="toast"><Check size={16}/>{notice}</div>}
      <footer>SHORTS STUDIO <span>·</span> EARLY BUILD 0.1 <span>·</span> MADE FOR CREATORS</footer>
    </main>
  </div>;
}

createRoot(document.getElementById("root")).render(<App />);