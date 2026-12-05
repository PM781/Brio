import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { isoDate, tonnes } from "../format";

const KINDS = [
  ["opening", "Opening stock"],
  ["wastage", "Wastage / loss"],
  ["correction", "Correction (+ or -)"],
];

export default function Stock() {
  const [on, setOn] = useState(isoDate(new Date()));
  const [data, setData] = useState(null);
  const [adjustments, setAdjustments] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [form, setForm] = useState({ date: isoDate(new Date()), material_id: "", kind: "opening", tonnes: "", remarks: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    Promise.all([api.get("/stock/", { params: { on } }), api.get("/stock/adjustments")])
      .then(([s, a]) => {
        setData(s.data);
        setAdjustments(a.data);
      })
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
  }, [on]);

  useEffect(() => {
    api.get("/lookups/materials").then((r) => setMaterials(r.data));
  }, []);

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/stock/adjustments", { ...form, material_id: Number(form.material_id), remarks: form.remarks || null });
      setMsg("Saved.");
      setForm((f) => ({ ...f, tonnes: "", remarks: "" }));
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Layout title="Stock">
      <div className="row picker">
        <label className="inline">
          Stock as of
          <input type="date" value={on} onChange={(e) => e.target.value && setOn(e.target.value)} />
        </label>
      </div>
      {error && <p className="error">{error}</p>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Material</th>
              <th>Opening / corr.</th>
              <th>Received</th>
              <th>Produced</th>
              <th>Crushed</th>
              <th>Dispatched</th>
              <th>Wastage</th>
              <th>Stock (t)</th>
            </tr>
          </thead>
          <tbody>
            {data?.materials.map((m) => (
              <tr key={m.material}>
                <td>{m.material}</td>
                <td>{tonnes(m.opening_and_corrections)}</td>
                <td>{tonnes(m.received)}</td>
                <td>{tonnes(m.produced)}</td>
                <td>{tonnes(m.crushed)}</td>
                <td>{tonnes(m.dispatched)}</td>
                <td>{tonnes(m.wastage)}</td>
                <td className={m.stock < 0 ? "neg" : ""}>
                  <strong>{tonnes(m.stock)}</strong>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">
        Finished stock = opening - wastage + received + produced - dispatched. Boulders = opening + received - crushed. A red
        (negative) figure usually means the opening stock hasn't been entered yet.
      </p>

      <h2>Add opening stock, wastage or a correction</h2>
      <form className="card" onSubmit={handleSubmit}>
        <label>
          Date
          <input type="date" value={form.date} onChange={set("date")} required />
        </label>
        <label>
          Material
          <select value={form.material_id} onChange={set("material_id")} required>
            <option value="">Select</option>
            {materials.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Type
          <select value={form.kind} onChange={set("kind")}>
            {KINDS.map(([k, label]) => (
              <option key={k} value={k}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Tonnes
          <input type="number" step="any" value={form.tonnes} onChange={set("tonnes")} required />
        </label>
        <label>
          Remarks
          <input value={form.remarks} onChange={set("remarks")} />
        </label>
        <button type="submit">Save</button>
        {msg && <p className="ok">{msg}</p>}
      </form>

      <h2>Recent adjustments</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Material</th>
              <th>Type</th>
              <th>Tonnes</th>
              <th>Remarks</th>
            </tr>
          </thead>
          <tbody>
            {adjustments.length === 0 && (
              <tr>
                <td colSpan="5">Nothing yet. Start by entering each material's opening stock.</td>
              </tr>
            )}
            {adjustments.map((a) => (
              <tr key={a.id}>
                <td>{a.date}</td>
                <td>{a.material}</td>
                <td>{a.kind}</td>
                <td>{tonnes(a.tonnes)}</td>
                <td>{a.remarks || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
