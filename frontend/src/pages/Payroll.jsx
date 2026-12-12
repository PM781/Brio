import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { Stat } from "../components/SummaryView";
import { inr, isoDate } from "../format";
import { GROUPS } from "./Staff";

const num = (x) => Number(x || 0).toLocaleString("en-IN", { maximumFractionDigits: 1 });

export default function Payroll() {
  const [month, setMonth] = useState(isoDate(new Date()).slice(0, 7));
  const [group, setGroup] = useState("");
  const [data, setData] = useState(null);
  const [form, setForm] = useState({ staff_id: "", date: isoDate(new Date()), amount: "", advance_amount: "", payment_mode: "cash" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api.get("/staff/payroll", { params: { month, group: group || undefined } }).then((r) => setData(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => { setError(""); load(); }, [month, group]);

  async function pay(e) {
    e.preventDefault();
    setMsg(""); setError("");
    const person = data.rows.find((r) => String(r.id) === String(form.staff_id));
    // crusher/plant labour keep their own category; anyone else paid through Payroll (office staff
    // like the accountant, drivers, managers, contractor's own team) is filed as "office" rather than
    // being silently lumped into "plant", which would otherwise inflate the plant labour totals.
    const labourType = person?.group === "crusher" ? "crusher" : person?.group === "plant" ? "plant" : "office";
    try {
      await api.post("/labour/", {
        date: form.date, staff_id: Number(form.staff_id), labour_type: labourType, pay_type: "monthly",
        amount: form.amount || "0", advance_amount: form.advance_amount || "0", payment_mode: form.payment_mode,
      });
      setMsg("Recorded."); setForm((f) => ({ ...f, amount: "", advance_amount: "" })); await load();
    } catch (err) { setError(errorMessage(err)); }
  }

  const t = data?.totals;
  const noSalary = (data?.rows || []).filter((r) => !r.salary).length;

  return (
    <Layout title="Payroll">
      {error && <p className="error">{error}</p>}
      <div className="row picker">
        <label className="inline">Month <input type="month" value={month} onChange={(e) => e.target.value && setMonth(e.target.value)} /></label>
        <label className="inline">Group
          <select value={group} onChange={(e) => setGroup(e.target.value)}>
            <option value="">Everyone</option>
            {GROUPS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </label>
      </div>
      <div className="stats">
        <Stat label="Earned this month" value={inr(t?.earned)} />
        <Stat label="Advances given" value={inr(t?.advances)} />
        <Stat label="Wages paid" value={inr(t?.wages_paid)} />
        <Stat label="Balance to pay" value={inr(t?.balance)} hint="earned - advances - wages paid" />
      </div>
      {noSalary > 0 && <p className="hint" style={{ margin: "-10px 0 14px" }}>{noSalary} people have no monthly salary set, so nothing is earned for them. Set it on the Staff page.</p>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Name</th><th>Present</th><th>Half</th><th>Absent</th><th>Marked</th><th>Salary</th><th>Earned</th><th>Advances</th><th>Paid</th><th>Balance</th></tr>
          </thead>
          <tbody>
            {(data?.rows || []).length === 0 && <tr><td colSpan="10">No one to show.</td></tr>}
            {(data?.rows || []).map((r) => (
              <tr key={r.id}>
                <td>{r.name}<div className="muted small">{r.designation || ""}</div></td>
                <td>{r.present}</td><td>{r.half}</td><td>{r.absent}</td>
                <td className={r.marked < data.days_in_month ? "muted" : ""}>{r.marked}/{data.days_in_month}</td>
                <td>{r.salary ? inr(r.salary) : "-"}</td>
                <td>{inr(r.earned)}</td><td>{inr(r.advances)}</td><td>{inr(r.wages_paid)}</td>
                <td className={r.balance < 0 ? "neg" : ""}><strong>{inr(r.balance)}</strong></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">{data?.basis}. A negative balance means more was advanced or paid than was earned so far.</p>

      <h2>Record a salary payment or advance</h2>
      <form className="card" onSubmit={pay}>
        <label>Person
          <select value={form.staff_id} onChange={(e) => setForm({ ...form, staff_id: e.target.value })} required>
            <option value="">Select</option>
            {(data?.rows || []).map((r) => <option key={r.id} value={r.id}>{r.name}{r.designation ? ` (${r.designation})` : ""}</option>)}
          </select>
        </label>
        <label>Date<input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} required /></label>
        <label>Wages paid (₹)<input type="number" step="any" min="0" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} /></label>
        <label>Advance given (₹)<input type="number" step="any" min="0" value={form.advance_amount} onChange={(e) => setForm({ ...form, advance_amount: e.target.value })} /></label>
        <label>Mode<select value={form.payment_mode} onChange={(e) => setForm({ ...form, payment_mode: e.target.value })}><option value="cash">Cash</option><option value="phonepe">PhonePe</option></select></label>
        <button type="submit">Save</button>
        {msg && <p className="ok">{msg}</p>}
      </form>
      <p className="hint">These entries also appear under Labour payments and in the reports' "Labour paid" total, so enter each payment only once.</p>
    </Layout>
  );
}
