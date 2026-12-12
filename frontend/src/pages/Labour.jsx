import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { inr, isoDate } from "../format";
import { Stat } from "../components/SummaryView";

const TYPES = [["crusher", "Crusher labour"], ["plant", "Plant labour"], ["driller", "Drillers"], ["office", "Accountant"]];
const typeLabel = (k) => (TYPES.find(([key]) => key === k) || [k, k])[1];

function monthStart() {
  const d = new Date();
  return isoDate(new Date(d.getFullYear(), d.getMonth(), 1));
}

export default function Labour() {
  const [start, setStart] = useState(monthStart());
  const [end, setEnd] = useState(isoDate(new Date()));
  const [data, setData] = useState(null);
  const [form, setForm] = useState({ date: isoDate(new Date()), labour_type: "crusher", pay_type: "weekly", worker_name: "", amount: "", advance_amount: "", payment_mode: "cash", remarks: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api
      .get("/labour/", { params: { start, end } })
      .then((r) => setData(r.data))
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
  }, [start, end]);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function submit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/labour/", { ...form, amount: form.amount || "0", advance_amount: form.advance_amount || "0" });
      setMsg("Saved.");
      setForm((f) => ({ ...f, worker_name: "", amount: "", advance_amount: "", remarks: "" }));
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const t = data?.totals;

  return (
    <Layout title="Labour payments">
      {error && <p className="error">{error}</p>}
      <div className="row picker">
        <label className="inline">
          From <input type="date" value={start} onChange={(e) => e.target.value && setStart(e.target.value)} />
        </label>
        <label className="inline">
          To <input type="date" value={end} onChange={(e) => e.target.value && setEnd(e.target.value)} />
        </label>
      </div>

      <div className="stats">
        <Stat label="Total paid out" value={inr(t?.total)} hint={`${t?.entries ?? 0} entries`} />
        <Stat label="Wages" value={inr(t?.wages)} />
        <Stat label="Advances" value={inr(t?.advances)} />
      </div>

      <h2>By labour type</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Labour</th><th>Paid</th><th>Entries</th><th>Wages</th><th>Advances</th></tr>
          </thead>
          <tbody>
            {(data?.summary || []).length === 0 && (
              <tr><td colSpan="5">No payments in this period.</td></tr>
            )}
            {(data?.summary || []).map((s) => (
              <tr key={s.labour_type + s.pay_type}>
                <td>{typeLabel(s.labour_type)}</td>
                <td>{s.pay_type}</td>
                <td>{s.entries}</td>
                <td>{inr(s.wages)}</td>
                <td>{inr(s.advances)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Record a payment</h2>
      <form className="card" onSubmit={submit}>
        <label>Date<input type="date" value={form.date} onChange={set("date")} required /></label>
        <label>
          Labour type
          <select value={form.labour_type} onChange={set("labour_type")}>
            {TYPES.map(([k, l]) => (
              <option key={k} value={k}>{l}</option>
            ))}
          </select>
        </label>
        <label>
          Paid
          <select value={form.pay_type} onChange={set("pay_type")}>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
          </select>
        </label>
        <label>Worker name (optional)<input value={form.worker_name} onChange={set("worker_name")} /></label>
        <label>Wages paid (₹)<input type="number" step="any" min="0" value={form.amount} onChange={set("amount")} /></label>
        <label>Advance given (₹)<input type="number" step="any" min="0" value={form.advance_amount} onChange={set("advance_amount")} /></label>
        <label>
          Mode
          <select value={form.payment_mode} onChange={set("payment_mode")}>
            <option value="cash">Cash</option>
            <option value="phonepe">PhonePe</option>
          </select>
        </label>
        <label>Remarks<input value={form.remarks} onChange={set("remarks")} /></label>
        <button type="submit">Save payment</button>
        {msg && <p className="ok">{msg}</p>}
      </form>
      <p className="hint">Enter labour pay here only. Don't also enter it as an expense, or it will be counted twice in reports.</p>

      <h2>Payments in this period</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Date</th><th>Labour</th><th>Paid</th><th>Worker</th><th>Wages</th><th>Advance</th><th>Mode</th></tr>
          </thead>
          <tbody>
            {(data?.recent || []).length === 0 && (
              <tr><td colSpan="7">Nothing yet.</td></tr>
            )}
            {(data?.recent || []).map((r) => (
              <tr key={r.id}>
                <td>{r.date}</td>
                <td>{typeLabel(r.labour_type)}</td>
                <td>{r.pay_type}</td>
                <td>{r.worker_name || "-"}</td>
                <td>{inr(r.amount)}</td>
                <td>{inr(r.advance_amount)}</td>
                <td>{r.payment_mode}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
