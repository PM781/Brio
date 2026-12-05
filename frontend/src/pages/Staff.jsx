import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { inr } from "../format";

export const GROUPS = [["staff", "Staff & operators"], ["plant", "Plant labour"], ["crusher", "Crusher labour"], ["murugan", "Murugan's team"]];
const groupLabel = (g) => (GROUPS.find(([k]) => k === g) || [g, g])[1];

export default function Staff() {
  const [rows, setRows] = useState([]);
  const [group, setGroup] = useState("");
  const [edit, setEdit] = useState(null);
  const [adding, setAdding] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api.get("/staff/", { params: { include_inactive: true } }).then((r) => setRows(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => { load(); }, []);

  async function save(e) {
    e.preventDefault();
    setMsg(""); setError("");
    try {
      if (adding) {
        await api.post("/staff/", { name: edit.name, designation: edit.designation, group: edit.group, phone: edit.phone, monthly_salary: edit.monthly_salary === "" ? null : edit.monthly_salary });
      } else {
        await api.patch(`/staff/${edit.id}`, { name: edit.name, designation: edit.designation, phone: edit.phone || "", monthly_salary: edit.monthly_salary === "" || edit.monthly_salary == null ? undefined : edit.monthly_salary });
      }
      setMsg("Saved.");
      setEdit(null); setAdding(false);
      await load();
    } catch (err) { setError(errorMessage(err)); }
  }

  async function toggle(s) {
    setMsg(""); setError("");
    try { await api.patch(`/staff/${s.id}`, { active: !s.active }); await load(); } catch (e) { setError(errorMessage(e)); }
  }

  async function makeLogin(s) {
    const pw = window.prompt(`Temporary password for ${s.name} (at least 8 characters). They log in with ${s.phone}:`);
    if (!pw) return;
    setMsg(""); setError("");
    try { await api.post(`/staff/${s.id}/login`, { password: pw }); setMsg(`Login created for ${s.name} as ${s.role}.`); await load(); } catch (e) { setError(errorMessage(e)); }
  }

  const shown = rows.filter((r) => !group || r.group === group);
  const f = (k) => ({ value: edit[k] ?? "", onChange: (e) => setEdit({ ...edit, [k]: e.target.value }) });

  return (
    <Layout title="Staff register">
      {error && <p className="error">{error}</p>}
      {msg && <p className="ok">{msg}</p>}
      <div className="row picker">
        <label className="inline">
          Show
          <select value={group} onChange={(e) => setGroup(e.target.value)}>
            <option value="">Everyone ({rows.length})</option>
            {GROUPS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </label>
        <button className="btn-sm" onClick={() => { setAdding(true); setEdit({ name: "", designation: "", group: "plant", phone: "", monthly_salary: "" }); }}>Add person</button>
      </div>

      {edit && (
        <form className="card" onSubmit={save}>
          <h2 style={{ margin: 0 }}>{adding ? "Add a person" : `Edit ${edit.name}`}</h2>
          <label>Name<input {...f("name")} required /></label>
          <label>Designation<input {...f("designation")} /></label>
          {adding && (
            <label>Group<select {...f("group")}>{GROUPS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
          )}
          <label>Phone (needed for a login)<input {...f("phone")} inputMode="numeric" /></label>
          <label>Monthly salary (₹)<input type="number" step="any" min="0" {...f("monthly_salary")} /></label>
          <div className="row">
            <button type="submit">Save</button>
            <button type="button" className="btn-secondary" onClick={() => { setEdit(null); setAdding(false); }}>Cancel</button>
          </div>
        </form>
      )}

      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>No.</th><th>Name</th><th>Designation</th><th>Group</th><th>Salary / month</th><th>Phone</th><th>Login</th><th></th></tr>
          </thead>
          <tbody>
            {shown.length === 0 && <tr><td colSpan="8">No one here yet. Run seed_staff.py to load the list.</td></tr>}
            {shown.map((s) => (
              <tr key={s.id} style={s.active ? undefined : { opacity: 0.55 }}>
                <td>{s.sl_no}</td>
                <td>{s.name}</td>
                <td>{s.designation || "-"}</td>
                <td>{groupLabel(s.group)}</td>
                <td>{s.monthly_salary ? inr(s.monthly_salary) : <span className="neg">Not set</span>}</td>
                <td>{s.phone || "-"}</td>
                <td>{s.has_login ? s.role : s.phone ? <button className="btn-secondary btn-sm" onClick={() => makeLogin(s)}>Create login</button> : "-"}</td>
                <td className="actions">
                  <button className="btn-secondary btn-sm" onClick={() => { setAdding(false); setEdit({ ...s }); window.scrollTo({ top: 0, behavior: "smooth" }); }}>Edit</button>{" "}
                  <button className={s.active ? "btn-danger btn-sm" : "btn-secondary btn-sm"} onClick={() => toggle(s)}>{s.active ? "Deactivate" : "Activate"}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">
        Accountants get the accountant role when a login is created. Everyone else is a labourer. Labourers can only see their own attendance and
        salary. Deactivate someone who leaves instead of deleting them, so their history stays.
      </p>
    </Layout>
  );
}
