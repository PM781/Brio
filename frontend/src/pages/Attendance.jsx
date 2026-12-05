import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { isoDate } from "../format";
import { GROUPS } from "./Staff";

const OPTIONS = [["P", "Present"], ["H", "Half day"], ["A", "Absent"]];

export default function Attendance() {
  const [date, setDate] = useState(isoDate(new Date()));
  const [group, setGroup] = useState("plant");
  const [staff, setStaff] = useState([]);
  const [marks, setMarks] = useState({});
  const [saved, setSaved] = useState({});
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => { api.get("/staff/").then((r) => setStaff(r.data)).catch((e) => setError(errorMessage(e))); }, []);
  useEffect(() => {
    setMsg(""); setError("");
    api.get("/staff/attendance", { params: { date } })
      .then((r) => { setMarks(r.data.marks || {}); setSaved(r.data.marks || {}); })
      .catch((e) => setError(errorMessage(e)));
  }, [date]);

  const list = staff.filter((s) => s.group === group);
  const set = (id, v) => setMarks((m) => ({ ...m, [id]: v }));
  const counts = { P: 0, H: 0, A: 0, none: 0 };
  list.forEach((s) => { counts[marks[s.id] || "none"] += 1; });

  async function save() {
    setMsg(""); setError("");
    const body = { date, marks: list.filter((s) => marks[s.id]).map((s) => ({ staff_id: s.id, status: marks[s.id] })) };
    try {
      const { data } = await api.post("/staff/attendance", body);
      setMsg(`Saved. ${data.saved} change${data.saved === 1 ? "" : "s"} recorded.`);
      setSaved({ ...saved, ...Object.fromEntries(body.marks.map((m) => [m.staff_id, m.status])) });
    } catch (e) { setError(errorMessage(e)); }
  }

  return (
    <Layout title="Attendance">
      {error && <p className="error">{error}</p>}
      <div className="row picker">
        <label className="inline">Date <input type="date" value={date} max={isoDate(new Date())} onChange={(e) => e.target.value && setDate(e.target.value)} /></label>
        <label className="inline">Group
          <select value={group} onChange={(e) => setGroup(e.target.value)}>{GROUPS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
        </label>
        <button className="btn-secondary btn-sm" onClick={() => setMarks((m) => ({ ...m, ...Object.fromEntries(list.map((s) => [s.id, "P"])) }))}>Mark everyone present</button>
      </div>
      <p className="hint" style={{ margin: "0 0 12px" }}>
        {counts.P} present · {counts.H} half day · {counts.A} absent · {counts.none} not marked
      </p>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Name</th><th>Designation</th><th>Attendance</th></tr></thead>
          <tbody>
            {list.length === 0 && <tr><td colSpan="3">No one in this group.</td></tr>}
            {list.map((s) => (
              <tr key={s.id}>
                <td>{s.name}</td>
                <td>{s.designation || "-"}</td>
                <td>
                  <span className="seg">
                    {OPTIONS.map(([k, l]) => (
                      <button key={k} type="button" className={(marks[s.id] === k ? "seg-btn on " + k : "seg-btn")} onClick={() => set(s.id, k)}>{l}</button>
                    ))}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <button onClick={save} disabled={list.length === 0}>Save attendance</button>
      {msg && <span className="ok" style={{ marginLeft: 12 }}>{msg}</span>}
    </Layout>
  );
}
