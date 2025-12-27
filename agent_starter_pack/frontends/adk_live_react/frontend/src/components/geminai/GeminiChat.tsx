import React, { useState, useRef, useEffect } from 'react';
import './GeminiChat.scss';

type Message = {
  id: number;
  author: 'user' | 'assistant' | 'system';
  text: string;
  ts?: string;
};

const STORAGE_KEY = 'helpful_assistant_history_v1';

function timeNow() {
  return new Date().toLocaleString();
}

export default function GeminiChat() {
  const [messages, setMessages] = useState<Message[]>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [tool, setTool] = useState<'weather' | 'time' | 'echo'>('echo');
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
    } catch {}
  }, [messages]);

  const addMessage = (m: Message) => setMessages((s) => [...s, { ...m, ts: m.ts || timeNow() }]);

  const send = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const text = input.trim();
    if (!text) return;
    const id = Date.now();
    addMessage({ id, author: 'user', text });
    setInput('');
    setLoading(true);

    try {
      if (tool === 'knowledge') {
        const fd = new FormData();
        fd.append('q', text);
        fd.append('k', '5');
        const res = await fetch('/ask', { method: 'POST', body: fd });
        const data = await res.json();
        const reply = data.answer ?? data.error ?? 'No response';
        addMessage({ id: id + 1, author: 'assistant', text: String(reply) });
      } else {
        const fd = new FormData();
        fd.append('tool', tool);
        fd.append('arg', text);
        const res = await fetch('/call', { method: 'POST', body: fd });
        const data = await res.json();
        const reply = data.result ?? data.error ?? 'No response';
        addMessage({ id: id + 1, author: 'assistant', text: String(reply) });
      }
    } catch (err) {
      addMessage({ id: id + 1, author: 'assistant', text: String(err) });
    } finally {
      setLoading(false);
    }
  };

  const clear = () => {
    setMessages([]);
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {}
  };

  const save = () => {
    const blob = new Blob([JSON.stringify(messages, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'helpful_assistant_conversation.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  const examples = [
    { label: 'What is the weather in San Francisco?', tool: 'weather' },
    { label: 'What is the current time in SF?', tool: 'time' },
    { label: 'Say hello to the agent', tool: 'echo' },
    { label: 'Search the knowledge base for X-ray docs', tool: 'knowledge' },
  ];

  const [agentName, setAgentName] = useState<string>('helpful_assistant');
  const [agentDesc, setAgentDesc] = useState<string>('Concise, helpful assistant. Choose a tool or ask freely.');

  useEffect(() => {
    // fetch agent metadata from backend
    (async () => {
      try {
        const res = await fetch('/agent');
        const data = await res.json();
        if (data.name) setAgentName(data.name);
        if (data.description) setAgentDesc(data.description);
      } catch (e) {
        // ignore
      }
    })();
  }, []);

  const avatar = agentName ? agentName.split(/\s|_/).map(s => s[0]?.toUpperCase()).slice(0,2).join('') : 'HA';

  return (
    <div className="geminiChat enhanced">
      <div className="top">
        <div className="title">
          <div className="avatar">{avatar}</div>
          <div>
            <div className="name">{agentName}</div>
            <div className="desc">{agentDesc}</div>
          </div>
        </div>
        <div className="controls">
          <select value={tool} onChange={(e) => setTool(e.target.value as any)}>
            <option value="weather">Weather</option>
            <option value="time">Time</option>
            <option value="echo">Echo</option>
            <option value="knowledge">Knowledge</option>
          </select>
          <button onClick={clear} title="Clear conversation">Clear</button>
          <button onClick={save} title="Save conversation">Save</button>
          <label className="uploadLabel">
            <input type="file" style={{display:'none'}} id="docfile" onChange={async (e) => {
              const f = (e.target as HTMLInputElement).files?.[0];
              if (!f) return;
              const fd = new FormData();
              fd.append('file', f);
              try {
                const res = await fetch('/documents/upload', { method: 'POST', body: fd });
                const data = await res.json();
                addMessage({ id: Date.now()+1, author: 'system', text: `Uploaded ${data.filename}` });
              } catch (err) {
                addMessage({ id: Date.now()+1, author: 'system', text: `Upload failed: ${String(err)}` });
              }
            }} />
            <button title="Upload doc">Upload</button>
          </label>
        </div>
      </div>

      <div className="body">
        <aside className="examples">
          <div className="exTitle">Examples</div>
          {examples.map((ex, i) => (
            <button
              key={i}
              className="example"
              onClick={() => {
                setTool(ex.tool as any);
                setInput(ex.label);
              }}
            >
              {ex.label}
            </button>
          ))}
        </aside>

        <main className="chatArea">
          <div className="messages">
            {messages.map((m) => (
              <div key={m.id} className={`msg ${m.author}`}>
                <div className="meta">
                  <span className="who">{m.author === 'user' ? 'You' : m.author === 'assistant' ? 'Assistant' : 'System'}</span>
                  <span className="ts">{m.ts}</span>
                </div>
                <div className="bubble">{m.text}</div>
              </div>
            ))}
            <div ref={endRef} />
          </div>

          <form className="composer" onSubmit={send}>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={loading ? 'Waiting for assistant...' : 'Ask me, or choose an example'}
              disabled={loading}
            />
            <button type="submit" disabled={loading || !input.trim()}>{loading ? '...': 'Send'}</button>
          </form>
        </main>
      </div>
    </div>
  );
}
