import { useEffect, useRef, useState } from "react";
import api, { errorMessage } from "../api/client";
import { inr } from "../format";

const SUGGESTIONS = [
  "Forecast dispatch and sales for next week",
  "Will we reach last month's sales by month end?",
  "Which expenses should I look at first?",
  "Summarise this month for my professor in 5 lines",
];

function Bars({ values }) {
  const max = Math.max(...values, 1);
  return (
    <div className="bars" aria-label="Next 7 days, tonnes per day">
      {values.map((v, i) => (
        <div key={i} className="bar-col" title={`Day ${i + 1}: ${v.toLocaleString("en-IN")} t`}>
          <div className="bar" style={{ height: `${Math.max(4, (v / max) * 100)}%` }} />
          <span>{i + 1}</span>
        </div>
      ))}
    </div>
  );
}

export default function AssistantPanel({ onClose }) {
  const [outlook, setOutlook] = useState(null);
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const end = useRef(null);

  useEffect(() => {
    api.get("/assistant/outlook").then((r) => setOutlook(r.data)).catch((e) => setError(errorMessage(e)));
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, busy]);

  async function send(q) {
    const content = (q ?? text).trim();
    if (!content || busy) return;
    const next = [...msgs, { role: "user", content }];
    setMsgs(next); setText(""); setBusy(true); setError("");
    try {
      const { data } = await api.post("/assistant/chat", { messages: next.map(({ role, content }) => ({ role, content })).slice(-10) }, { timeout: 60000 });
      setMsgs([...next, { role: "assistant", content: data.reply, note: data.note, ai: data.ai_used }]);
    } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }

  const f = outlook?.forecast;
  const m = f?.metrics;
  return (
    <aside className="ai-panel" role="complementary" aria-label="Brio Assistant">
      <div className="ai-head">
        <div>
          <strong>Brio Assistant</strong>
          <small>{outlook ? (outlook.ai_configured ? "AI analysis on" : "Offline: numbers only") : "Loading"}</small>
        </div>
        <button className="btn btn-outline btn-sm" onClick={onClose}>Close</button>
      </div>

      <div className="ai-body">
        {m && (
          <div className="ai-outlook">
            <div className="ai-title">Outlook, next 7 days</div>
            <div className="ai-nums">
              <div><span>Dispatch</span><strong>{m.tonnes_out.next7_total.toLocaleString("en-IN", { maximumFractionDigits: 0 })} t</strong></div>
              <div><span>Sales</span><strong>{inr(m.sales.next7_total)}</strong></div>
            </div>
            <Bars values={m.tonnes_out.next7_daily} />
            <div className="ai-foot">
              Month-end estimate: {m.tonnes_out.month_end_projection.toLocaleString("en-IN", { maximumFractionDigits: 0 })} t · {inr(m.sales.month_end_projection)}.
              Confidence <b>{f.confidence}</b> ({f.active_days} active days of data). Estimates from recent trends, not guarantees.
            </div>
          </div>
        )}

        {msgs.length === 0 && (
          <div className="ai-suggest">
            <div className="ai-title">Try asking</div>
            {SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => send(s)}>{s}</button>)}
          </div>
        )}

        {msgs.map((x, i) => (
          <div key={i} className={x.role === "user" ? "bubble user" : "bubble bot"}>
            <div style={{ whiteSpace: "pre-wrap" }}>{x.content}</div>
            {x.note && <div className="bubble-note">{x.note}</div>}
          </div>
        ))}
        {busy && <div className="bubble bot muted">Analysing your data...</div>}
        {error && <p className="error">{error}</p>}
        <div ref={end} />
      </div>

      <form className="ai-input" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask about production, sales, expenses..." maxLength={500} />
        <button type="submit" disabled={busy || !text.trim()}>Send</button>
      </form>
    </aside>
  );
}
