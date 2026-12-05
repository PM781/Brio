import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { Stat } from "../components/SummaryView";
import { inr, isoDate, tonnes } from "../format";

const num = (x) => Number(x || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const thisMonth = () => isoDate(new Date()).slice(0, 7);
const SERVICE_KINDS = [["machine_hours", "Excavator hours"], ["shifting", "Shifting loads"], ["drilling", "Drilling"], ["other", "Other"]];
const kindLabel = (k) => (SERVICE_KINDS.find(([key]) => key === k) || [k, k])[1];

const ENTRY_TABS = {
  explosives: {
    label: "Explosives",
    fields: [["thota_box", "Gel / thota box"], ["booster", "Booster / connector"], ["nonel_3mtr", "Nonel 3 mtr"], ["nonel_4mtr", "Nonel 4 mtr"], ["no_ed", "No ED"], ["solar_ed", "Solar ED"]].map(([k, l]) => ({ key: k, label: l, type: "number", step: "1", init: "" })),
    cols: [["Date", (r) => r.date], ["Gel", (r) => r.thota_box], ["Booster", (r) => r.booster], ["3 mtr", (r) => r.nonel_3mtr], ["4 mtr", (r) => r.nonel_4mtr], ["No ED", (r) => r.no_ed], ["Solar ED", (r) => r.solar_ed]],
    note: "Quantities ordered for the murugan. They are charged to the murugan's account at the rates in Setup.",
  },
  fuel: {
    label: "Diesel",
    fields: [{ key: "issuer", label: "Issued by", type: "text", init: "" }, { key: "receiver", label: "Received by", type: "text", init: "" }, { key: "litres", label: "Litres", type: "number", step: "any", init: "", required: true }, { key: "rate", label: "Rate per litre (₹)", type: "number", step: "any", init: "" }],
    cols: [["Date", (r) => r.date], ["Issued by", (r) => r.issuer || "-"], ["Received by", (r) => r.receiver || "-"], ["Litres", (r) => num(r.litres)], ["Rate", (r) => (r.rate ? "₹" + Number(r.rate).toFixed(2) : "-")]],
    note: "Diesel is charged to the murugan at the diesel rate in Setup, which can differ from the purchase rate noted here.",
  },
  payments: {
    label: "Payments",
    fields: [{ key: "cash_amount", label: "Cash (₹)", type: "number", step: "any", init: "" }, { key: "phonepe_amount", label: "PhonePe (₹)", type: "number", step: "any", init: "" },
      { key: "kind", label: "Type", type: "select", init: "payment", options: [["payment", "Payment to murugan"], ["gst", "GST payment (RTGS), kept separate"]] }, { key: "remarks", label: "Remarks", type: "text", init: "" }],
    cols: [["Date", (r) => r.date], ["Type", (r) => (r.kind === "gst" ? "GST" : "Payment")], ["Cash", (r) => inr(r.cash_amount)], ["PhonePe", (r) => inr(r.phonepe_amount)], ["Total", (r) => inr(r.total_amount)], ["Remarks", (r) => r.remarks || "-"]],
    note: "GST payments are listed here but do not enter the monthly balance.",
  },
  services: {
    label: "Services",
    fields: [{ key: "kind", label: "Work", type: "select", init: "machine_hours", options: SERVICE_KINDS }, { key: "quantity", label: "Hours / loads / units", type: "number", step: "any", init: "", required: true },
      { key: "rate", label: "Rate (₹)", type: "number", step: "any", init: "", required: true }, { key: "remarks", label: "Remarks", type: "text", init: "" }],
    cols: [["Date", (r) => r.date], ["Work", (r) => kindLabel(r.kind)], ["Qty", (r) => num(r.quantity)], ["Rate", (r) => inr(r.rate)], ["Amount", (r) => inr(r.amount)], ["Remarks", (r) => r.remarks || "-"]],
    note: "Work the murugan did for us and is paid for. It adds to what we owe them.",
  },
  labour: {
    label: "Labour (Tupil)",
    fields: [{ key: "cash_amount", label: "Cash (₹)", type: "number", step: "any", init: "" }, { key: "phonepe_amount", label: "PhonePe (₹)", type: "number", step: "any", init: "" }],
    cols: [["Date", (r) => r.date], ["Cash", (r) => inr(r.cash_amount)], ["PhonePe", (r) => inr(r.phonepe_amount)], ["Total", (r) => inr(r.total_amount)]],
    note: "Payments to the new labour (Tupil sheet). Tracked separately and not part of the monthly balance.",
    deletable: true,
  },
};

function EntryTab({ kind, month }) {
  const cfg = ENTRY_TABS[kind];
  const blank = () => Object.fromEntries([["date", isoDate(new Date())], ...cfg.fields.map((f) => [f.key, f.init])]);
  const [rows, setRows] = useState([]);
  const [form, setForm] = useState(blank());
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api.get(`/murugan/entries/${kind}`, { params: { month } }).then((r) => setRows(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => {
    setForm(blank());
    setMsg("");
    setError("");
    load();
  }, [kind, month]);

  async function submit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    const body = { date: form.date };
    cfg.fields.forEach((f) => {
      const v = form[f.key];
      if (v === "" || v == null) return;
      body[f.key] = f.type === "number" && f.step === "1" ? Number(v) : v;
    });
    try {
      await api.post(`/murugan/entries/${kind}`, body);
      setMsg("Saved.");
      setForm(blank());
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <>
      <p className="hint" style={{ marginTop: 0 }}>{cfg.note}</p>
      {error && <p className="error">{error}</p>}
      <div className="table-wrap">
        <table>
          <thead><tr>{cfg.cols.map(([h]) => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>
            {rows.length === 0 && <tr><td colSpan={cfg.cols.length}>No entries this month.</td></tr>}
            {rows.map((r) => (
              <tr key={r.id}>{cfg.cols.map(([h, get]) => <td key={h}>{get(r)}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Add an entry</h2>
      <form className="card" onSubmit={submit}>
        <label>Date<input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} required /></label>
        {cfg.fields.map((f) => (
          <label key={f.key}>
            {f.label}
            {f.type === "select" ? (
              <select value={form[f.key]} onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}>
                {f.options.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
              </select>
            ) : (
              <input type={f.type} step={f.step} min={f.type === "number" ? "0" : undefined} value={form[f.key]} required={f.required}
                onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} />
            )}
          </label>
        ))}
        <button type="submit">Save entry</button>
        {msg && <p className="ok">{msg}</p>}
      </form>
    </>
  );
}

function StatementTab({ month }) {
  const [s, setS] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setError("");
    api.get("/murugan/statement", { params: { month } }).then((r) => setS(r.data)).catch((e) => setError(errorMessage(e)));
  }, [month]);
  if (error) return <p className="error">{error}</p>;
  if (!s) return null;
  const owes = s.closing >= 0;
  return (
    <>
      {s.note && <p className="hint" style={{ marginTop: 0 }}>{s.note}</p>}
      {s.missing_rates.length > 0 && (
        <p className="error">Rates missing for: {s.missing_rates.join(", ")}. Set them in Setup, or the amounts below will be too low.</p>
      )}
      <div className="stats">
        <Stat label="Opening balance" value={inr(s.opening)} hint={s.opening >= 0 ? "We owed the murugan" : "The murugan owed us"} />
        <Stat label="Boulders supplied" value={`${tonnes(s.tonnes)} t`} hint={`${s.tickets} ticket${s.tickets === 1 ? "" : "s"} · ${inr(s.boulders_amount)}`} />
        <Stat label="Closing balance" value={inr(Math.abs(s.closing))} hint={owes ? "We owe the murugan" : "The murugan owes us"} />
      </div>

      <h2>Statement</h2>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Particulars</th><th>Quantity</th><th>Rate</th><th>Amount</th></tr></thead>
          <tbody>
            <tr><td>Opening balance</td><td></td><td></td><td>{inr(s.opening)}</td></tr>
            <tr><td>Boulders supplied (tonnes)</td><td>{num(s.tonnes)}</td><td>{inr(s.boulder_rate)}</td><td>{inr(s.boulders_amount)}</td></tr>
            {s.services.map((v) => (
              <tr key={v.kind}><td>Services: {kindLabel(v.kind)}</td><td>{num(v.quantity)}</td><td></td><td>{inr(v.amount)}</td></tr>
            ))}
            {s.supplies.filter((x) => x.quantity > 0).map((x) => (
              <tr key={x.item}><td>Less: {x.item} supplied</td><td>{num(x.quantity)}</td><td>{inr(x.rate)}</td><td>-{inr(x.amount)}</td></tr>
            ))}
            <tr><td>Less: payments (cash {inr(s.payments.cash)}, PhonePe {inr(s.payments.phonepe)})</td><td></td><td></td><td>-{inr(s.payments.total)}</td></tr>
            <tr className="total"><td>Closing balance ({owes ? "we owe the murugan" : "the murugan owes us"})</td><td></td><td></td><td>{inr(s.closing)}</td></tr>
          </tbody>
        </table>
      </div>
      <p className="hint">
        Closing = opening + boulders + services - supplies - payments. Boulder tonnage comes from weighbridge tickets entered as
        incoming, whose party name matches the murugan.
      </p>
    </>
  );
}

function SetupTab() {
  const [data, setData] = useState(null);
  const [rate, setRate] = useState({ item: "boulders", effective_from: isoDate(new Date()).slice(0, 7) + "-01", rate: "" });
  const [open, setOpen] = useState({ month: thisMonth(), amount: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const load = () => api.get("/murugan/rates").then((r) => setData(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => { load(); }, []);

  async function post(url, body, done) {
    setMsg(""); setError("");
    try { await api.post(url, body); setMsg(done); await load(); } catch (e) { setError(errorMessage(e)); }
  }
  const labels = Object.fromEntries((data?.items || []).map((i) => [i.key, i.label]));
  const current = {};
  (data?.rates || []).forEach((r) => { if (!current[r.item]) current[r.item] = r; });

  return (
    <>
      {error && <p className="error">{error}</p>}
      {msg && <p className="ok">{msg}</p>}
      <h2 style={{ marginTop: 0 }}>Rates</h2>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Item</th><th>Current rate</th><th>Effective from</th></tr></thead>
          <tbody>
            {(data?.items || []).map((i) => (
              <tr key={i.key}><td>{i.label}</td><td>{current[i.key] ? inr(current[i.key].rate) : <span className="neg">Not set</span>}</td><td>{current[i.key]?.effective_from || "-"}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <form className="card" onSubmit={(e) => { e.preventDefault(); post("/murugan/rates", rate, "Rate saved."); }}>
        <label>Item<select value={rate.item} onChange={(e) => setRate({ ...rate, item: e.target.value })}>{(data?.items || []).map((i) => <option key={i.key} value={i.key}>{i.label}</option>)}</select></label>
        <label>Applies from (first day of month)<input type="date" value={rate.effective_from} onChange={(e) => setRate({ ...rate, effective_from: e.target.value })} required /></label>
        <label>Rate (₹)<input type="number" step="any" min="0" value={rate.rate} onChange={(e) => setRate({ ...rate, rate: e.target.value })} required /></label>
        <button type="submit">Save rate</button>
      </form>
      <p className="hint">A new rate applies from its month onward and leaves earlier months unchanged. To change a rate, add a new one with a later date.</p>

      <h2>Opening balance</h2>
      <p className="hint" style={{ marginTop: 0 }}>
        {data?.opening ? `Current: ${inr(data.opening.amount)} at the start of ${data.opening.month_start}.` : "Not set yet."} Use a positive figure if we owed the murugan, negative if the murugan owed us.
      </p>
      <form className="card" onSubmit={(e) => { e.preventDefault(); post("/murugan/opening", open, "Opening balance saved."); }}>
        <label>Balance at the start of<input type="month" value={open.month} onChange={(e) => setOpen({ ...open, month: e.target.value })} required /></label>
        <label>Amount (₹)<input type="number" step="any" value={open.amount} onChange={(e) => setOpen({ ...open, amount: e.target.value })} required /></label>
        <button type="submit">Save opening balance</button>
      </form>
    </>
  );
}

export default function Murugan() {
  const [tab, setTab] = useState("statement");
  const [month, setMonth] = useState(thisMonth());
  const tabs = [["statement", "Statement"], ...Object.entries(ENTRY_TABS).map(([k, v]) => [k, v.label]), ["setup", "Setup"]];
  return (
    <Layout title="Murugan account">
      <div className="tabs">
        {tabs.map(([k, l]) => (
          <button key={k} className={k === tab ? "tab active" : "tab"} onClick={() => setTab(k)}>{l}</button>
        ))}
      </div>
      {tab !== "setup" && (
        <div className="row picker">
          <label className="inline">Month <input type="month" value={month} onChange={(e) => e.target.value && setMonth(e.target.value)} /></label>
        </div>
      )}
      {tab === "statement" && <StatementTab month={month} />}
      {ENTRY_TABS[tab] && <EntryTab kind={tab} month={month} />}
      {tab === "setup" && <SetupTab />}
    </Layout>
  );
}
