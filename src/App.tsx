import { useEffect, useState } from "react";
import {
  Activity, Bot, Box, Braces, ChevronDown, CircleHelp, Command,
  Cpu, FolderKanban, Gauge, Github, Layers3, MessageSquare, Plus,
  Send, Settings2, ShieldCheck, Sparkles, TerminalSquare, Wifi,
  WifiOff, Workflow
} from "lucide-react";

type Health = { ollama: boolean; model: string | null; studio: boolean };

const API = "http://127.0.0.1:8765";

export default function App() {
  const [health, setHealth] = useState<Health>({ ollama: false, model: null, studio: false });
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<{ role: "assistant" | "user"; text: string }[]>([
    { role: "assistant", text: "RoScript is ready. Connect your local model to start building. I can help plan systems, write Luau, inspect project structure and explain changes before they are applied." }
  ]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const check = async () => {
      try {
        const res = await fetch(`${API}/api/health`, { signal: AbortSignal.timeout(1800) });
        if (res.ok) setHealth(await res.json());
      } catch {
        setHealth({ ollama: false, model: null, studio: false });
      }
    };
    void check();
    const timer = window.setInterval(check, 8000);
    return () => window.clearInterval(timer);
  }, []);

  async function send() {
    const text = message.trim();
    if (!text || busy) return;
    setMessages(old => [...old, { role: "user", text }]);
    setMessage("");
    setBusy(true);
    try {
      const res = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text })
      });
      if (!res.ok) throw new Error("Backend request failed");
      const data = await res.json();
      setMessages(old => [...old, { role: "assistant", text: data.reply ?? "No response received." }]);
    } catch {
      setMessages(old => [...old, { role: "assistant", text: "The local backend is not running yet. The interface is in place; the next step is connecting Ollama through the local API." }]);
    } finally {
      setBusy(false);
    }
  }

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Braces size={21}/></div><div><b>RoScript</b><span>AI WORKSPACE</span></div></div>
      <button className="new-chat"><Plus size={16}/> New session <kbd>⌘ K</kbd></button>
      <div className="nav-label">WORKSPACE</div>
      <nav>
        <a className="active"><MessageSquare size={17}/> Assistant</a>
        <a><FolderKanban size={17}/> Projects</a>
        <a><Layers3 size={17}/> Roblox assets</a>
        <a><Workflow size={17}/> Workflows <span className="soon">SOON</span></a>
      </nav>
      <div className="nav-label tools-label">DEVELOPMENT</div>
      <nav>
        <a><TerminalSquare size={17}/> Script editor</a>
        <a><Box size={17}/> Studio bridge <span className={health.studio ? "dot online" : "dot"}/></a>
        <a><ShieldCheck size={17}/> Safety & permissions</a>
      </nav>
      <div className="sidebar-bottom">
        <div className="local-card"><div className="local-icon"><Cpu size={17}/></div><div><b>Local-first AI</b><span>Your data stays on device</span></div><span className="secure-dot"/></div>
        <button className="profile"><div className="avatar">R</div><div><b>RoScript workspace</b><span>Personal instance</span></div><Settings2 size={17}/></button>
      </div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>Assistant</b></div><div className="top-actions"><div className="connection"><span className={health.ollama ? "dot online" : "dot"}/>{health.ollama ? "Ollama connected" : "Ollama offline"}</div><button className="icon-btn" title="Help"><CircleHelp size={18}/></button><button className="icon-btn" title="Settings"><Settings2 size={18}/></button></div></header>
      <section className="content">
        <div className="welcome"><div className="eyebrow"><Sparkles size={14}/> YOUR ROBLOX DEVELOPMENT PARTNER</div><h1>Build something<br/><em>extraordinary.</em></h1><p>From the first idea to a working Roblox experience.<br/>Your local AI workspace for Luau, systems and Studio.</p></div>
        <div className="status-grid">
          <div className="status-card"><div className="status-head"><Cpu size={16}/> LOCAL MODEL <span className={health.ollama ? "state good" : "state"}>{health.ollama ? "ONLINE" : "OFFLINE"}</span></div><b>{health.model || "Waiting for Ollama"}</b><small>{health.ollama ? "Model runtime detected" : "Start the local RoScript service"}</small></div>
          <div className="status-card"><div className="status-head"><Wifi size={16}/> STUDIO BRIDGE <span className={health.studio ? "state good" : "state"}>{health.studio ? "CONNECTED" : "NOT LINKED"}</span></div><b>Roblox Studio</b><small>Local MCP connection</small></div>
          <div className="status-card"><div className="status-head"><Gauge size={16}/> RUNTIME <span className="state">LOCAL</span></div><b>On-device processing</b><small>No paid AI API required</small></div>
        </div>
        <div className="section-title"><div><span className="eyebrow">ASSISTANT</span><h2>Start a conversation</h2></div><button className="model-select"><Bot size={16}/>{health.model || "Select local model"}<ChevronDown size={15}/></button></div>
        <div className="chat-panel">
          <div className="chat-stream">{messages.map((m, i) => <div className={`message ${m.role}`} key={i}><div className="message-avatar">{m.role === "assistant" ? <Braces size={17}/> : "M"}</div><div><div className="message-name">{m.role === "assistant" ? "RoScript AI" : "You"} <span>{m.role === "assistant" ? "ASSISTANT" : "YOU"}</span></div><p>{m.text}</p></div></div>)}</div>
          <div className="composer"><textarea value={message} onChange={e => setMessage(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(); } }} placeholder="Describe what you want to build in Roblox…" rows={2}/><div className="composer-foot"><span><Command size={13}/> Enter to send · Shift + Enter for new line</span><button onClick={() => void send()} disabled={!message.trim() || busy}><Send size={15}/>{busy ? "Working…" : "Send"}</button></div></div>
        </div>
        <div className="suggestions"><button onClick={() => setMessage("Help me design a modular Roblox game architecture.")}><Braces size={15}/> Design a game architecture <span>→</span></button><button onClick={() => setMessage("Help me write and structure a clean Luau module.")}><CodeIcon/> Write a Luau module <span>→</span></button><button onClick={() => setMessage("Explain how to connect Roblox Studio to RoScript AI.")}><Activity size={15}/> Connect Roblox Studio <span>→</span></button></div>
        <footer><span>ROSCRIPT AI <i>0.1.0</i></span><span><ShieldCheck size={13}/> LOCAL BY DESIGN</span></footer>
      </section>
    </main>
  </div>;
}

function CodeIcon() { return <Braces size={15}/>; }
