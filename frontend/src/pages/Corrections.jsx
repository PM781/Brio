import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { inr } from "../format";

const n = (x) => (x == null || x === "" ? "-" : Number(x).toLocaleString("en-IN", { maximumFractionDigits: 2 }));

const KINDS = {
  tickets: {
    label: "Weighbridge tickets", url: "/tickets/", editable: true,
    cols: [["Ticket", (r) => r.ticket_number], ["Direction", (r) => r.direction], ["Party", (r) => r.counterparty_name || "-"],
      ["Net (kg)", (r) => n(r.net_weight)], ["Amount", (r) => inr(r.amount)], ["Payment", (r) => r.payment_status || "-"]],
  },
  expenses: {
    label: "Expenses", url: "/expenses/", editable: true,
    cols: [["Date", (r) => r.date], ["Amount", (r) => inr(r.amount)], ["Remarks", (r) => r.remarks || "-"]],
  },
  production: {
    label: "Production", url: "/production/",
    cols: [["Date", (r) => r.date], ["Shift", (r) => r.shift || "-"], ["Material", (r) => r.material], ["Machine", (r) => r.machine || "-"], ["Tonnes", (r) => n(r.tonnes)]],
  },
  stock: {
    label: "Stock adjustments", url: "/stock/adjustments",
    cols: [["Date", (r) => r.date], ["Material", (r) => r.material], ["Type", (r) => r.kind], ["Tonnes", (r) => n(r.tonnes)]],
  },
  diesel: {
    label: "Diesel entries", url: "/diesel/", pick: (d) => d.recent,
    cols: [["Date", (r) => r.date], ["Type", (r) => r.type], ["Vehicle", (r) => r.vehicle || "-"], ["Litres", (r) => n(r.litres)]],
  },
  fuel: {
    label: "Fuel readings", url: "/diesel/readings", pick: (d) => d.recent,
    cols: [["Date", (r) => r.date], ["Machine", (r) => r.machine], ["Litres", (r) => n(r.litres)], ["Hours", (r) => n(r.total_hr)]],
  },
  labour: {
    label: "Labour payments", url: "/labour/", pick: (d) => d.recent,
    cols: [["Date", (r) => r.date], ["Type", (r) => `${r.labour_type} (${r.pay_type})`], ["Worker", (r) => r.worker_name || "-"], ["Wages", (r) => inr(r.amount)], ["Advance", (r) => inr(r.advance_amount)]],
  },
  "murugan-payments": {
    label: "Murugan payments", url: "/murugan/entries/payments",
    cols: [["Date", (r) => r.date], ["Type", (r) => r.kind], ["Total", (r) => inr(r.total_amount)]],
  },
  "murugan-services": {
    label: "Murugan services", url: "/murugan/entries/services",
    cols: [["Date", (r) => r.date], ["Work", (r) => r.kind], ["Qty", (r) => n(r.quantity)], ["Amount", (r) => inr(r.amount)]],
  },
  "murugan-fuel": {
    label: "Murugan diesel", url: "/murugan/entries/fuel",
    cols: [["Date", (r) => r.date], ["Receiver", (r) => r.receiver || "-"], ["Litres", (r) => n(r.litres)]],
  },
  "murugan-explosives": {
    label: "Murugan explosives", url: "/murugan/entries/explosives",
    cols: [["Date", (r) => r.date], ["Gel", (r) => r.thota_box], ["3 mtr", (r) => r.nonel_3mtr], ["4 mtr", (r) => r.nonel_4mtr]],
  },
  "murugan-labour": {
    label: "Murugan labour", url: "/murugan/entries/labour",
    cols: [["Date", (r) => r.date], ["Total", (r) => inr(r.total_amount)]],
  },
  payments: {
    label: "Payments received", url: "/ledger/payments",
    cols: [["Date", (r) => r.date], ["Party", (r) => r.party], ["Amount", (r) => inr(r.amount)], ["Mode", (r) => r.payment_mode]],
  },
};

export default function Corrections() {
  const [kind, setKind] = useState("tickets");
  const [rows, setRows] = useState([]);
  const [audit, setAudit] = useState([]);
  const [edit, setEdit] = useState(null);
  const [categories, setCategories] = useState([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const k = KINDS[kind];

  const loadRows = () =>
    api
      .get(k.url, { params: { limit: 100 } })
      .then((r) => setRows(k.pick ? k.pick(r.data) : r.data))
      .catch((err) => setError(errorMessage(err)));
  const loadAudit = () => api.get("/corrections/audit").then((r) => setAudit(r.data)).catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    setEdit(null);
    setMsg("");
    setError("");
    loadRows();
  }, [kind]);
  useEffect(() => {
    loadAudit();
    api.get("/lookups/expense-categories").then((r) => setCategories(r.data));
  }, []);

  async function remove(row) {
    const reason = window.prompt("Reason for deleting this record (required):");
    if (!reason || reason.trim().length < 3) return;
    setMsg("");
    setError("");
    try {
      await api.delete(`/corrections/${kind}/${row.id}`, { data: { reason } });
      setMsg("Deleted. The change is in the audit log.");
      await Promise.all([loadRows(), loadAudit()]);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function saveEdit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    const { id, created_at, updated_at, synced, net_weight, ...body } = edit;
    try {
      await api.put(`/corrections/${kind}/${id}`, body);
      setMsg("Saved. The change is in the audit log.");
      setEdit(null);
      await Promise.all([loadRows(), loadAudit()]);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const f = (field) => ({ value: edit[field] ?? "", onChange: (e) => setEdit({ ...edit, [field]: e.target.value }) });

  return (
    <Layout title="Corrections & audit">
      <p className="hint" style={{ marginTop: 0 }}>
        Only administrators can change or delete saved records. Every change asks for a reason and is kept in the audit log below.
      </p>
      {error && <p className="error">{error}</p>}
      {msg && <p className="ok">{msg}</p>}

      <div className="tabs">
        {Object.entries(KINDS).map(([key, v]) => (
          <button key={key} className={key === kind ? "tab active" : "tab"} onClick={() => setKind(key)}>
            {v.label}
          </button>
        ))}
      </div>

      {edit && kind === "tickets" && (
        <form className="card" onSubmit={saveEdit}>
          <h2 style={{ margin: 0 }}>Edit ticket {edit.ticket_number}</h2>
          <label>Ticket number<input {...f("ticket_number")} required /></label>
          <label>Party<input {...f("counterparty_name")} /></label>
          <label>Empty weight (kg)<input type="number" step="any" {...f("empty_weight")} required /></label>
          <label>Loaded weight (kg)<input type="number" step="any" {...f("loaded_weight")} required /></label>
          <label>Rate<input type="number" step="any" {...f("rate")} /></label>
          <label>Amount<input type="number" step="any" {...f("amount")} /></label>
          <label>
            Payment
            <select {...f("payment_status")}>
              <option value="paid">Paid</option>
              <option value="credit">Credit</option>
              <option value="outstanding">Outstanding</option>
            </select>
          </label>
          <label>Reason for change<input {...f("reason")} required minLength={3} /></label>
          <div className="row">
            <button type="submit">Save change</button>
            <button type="button" className="btn-secondary" onClick={() => setEdit(null)}>Cancel</button>
          </div>
        </form>
      )}
      {edit && kind === "expenses" && (
        <form className="card" onSubmit={saveEdit}>
          <h2 style={{ margin: 0 }}>Edit expense</h2>
          <label>Date<input type="date" {...f("date")} required /></label>
          <label>
            Category
            <select value={edit.category_id} onChange={(e) => setEdit({ ...edit, category_id: Number(e.target.value) })}>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </label>
          <label>Amount (₹)<input type="number" step="any" {...f("amount")} required /></label>
          <label>Remarks<input {...f("remarks")} /></label>
          <label>Reason for change<input {...f("reason")} required minLength={3} /></label>
          <div className="row">
            <button type="submit">Save change</button>
            <button type="button" className="btn-secondary" onClick={() => setEdit(null)}>Cancel</button>
          </div>
        </form>
      )}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              {k.cols.map(([h]) => (
                <th key={h}>{h}</th>
              ))}
              <th></th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr><td colSpan={k.cols.length + 1}>Nothing to show.</td></tr>
            )}
            {rows.map((r) => (
              <tr key={r.id}>
                {k.cols.map(([h, get]) => (
                  <td key={h}>{get(r)}</td>
                ))}
                <td className="actions">
                  {k.editable && (
                    <button className="btn-secondary btn-sm" onClick={() => setEdit({ ...r, reason: "" })}>Edit</button>
                  )}{" "}
                  <button className="btn-danger btn-sm" onClick={() => remove(r)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!k.editable && <p className="hint">To fix a mistake here, delete the entry and add it again.</p>}

      <h2>Audit log (edits and deletions)</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>When</th><th>Who</th><th>Action</th><th>Record</th><th>Reason</th></tr>
          </thead>
          <tbody>
            {audit.length === 0 && (
              <tr><td colSpan="5">No changes yet.</td></tr>
            )}
            {audit.map((a) => (
              <tr key={a.id}>
                <td>{new Date(a.when).toLocaleString("en-IN")}</td>
                <td>{a.who}</td>
                <td>{a.action}</td>
                <td>{a.table} #{a.record_id}</td>
                <td>{a.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
