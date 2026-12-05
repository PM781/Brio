import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { inr, isoDate } from "../format";

const TYPES = [
  ["purchase", "Diesel purchased (into tank)"],
  ["issue", "Diesel issued to a machine / vehicle"],
  ["opening", "Opening tank level"],
];
const litres = (n) => Number(n || 0).toLocaleString("en-IN", { maximumFractionDigits: 1 });

export default function Diesel() {
  const [data, setData] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [form, setForm] = useState({ date: isoDate(new Date()), type: "issue", litres: "", rate: "", vehicle_id: "", receiver: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api
      .get("/diesel/")
      .then((r) => setData(r.data))
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
    api.get("/lookups/vehicles").then((r) => setVehicles(r.data));
  }, []);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function submit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/diesel/", {
        date: form.date,
        type: form.type,
        litres: form.litres,
        rate: form.type === "purchase" && form.rate !== "" ? form.rate : null,
        vehicle_id: form.type === "issue" ? Number(form.vehicle_id) || null : null,
        receiver: form.receiver || null,
      });
      setMsg("Saved.");
      setForm((f) => ({ ...f, litres: "", rate: "", receiver: "" }));
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Layout title="Diesel">
      {error && <p className="error">{error}</p>}
      <div className="stats">
        <div className="stat">
          <div className="stat-label">In the tank now</div>
          <div className="stat-value">{litres(data?.tank_litres)} L</div>
          <div className="stat-hint">opening + purchased - issued</div>
        </div>
        <div className="stat">
          <div className="stat-label">Purchased</div>
          <div className="stat-value">{litres(data?.purchased)} L</div>
          <div className="stat-hint">{inr(data?.purchase_spend)} spent</div>
        </div>
        <div className="stat">
          <div className="stat-label">Issued</div>
          <div className="stat-value">{litres(data?.issued)} L</div>
        </div>
      </div>

      <h2>Add a diesel entry</h2>
      <form className="card" onSubmit={submit}>
        <label>
          Type
          <select value={form.type} onChange={set("type")}>
            {TYPES.map(([k, l]) => (
              <option key={k} value={k}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label>
          Date
          <input type="date" value={form.date} onChange={set("date")} required />
        </label>
        {form.type === "issue" && (
          <label>
            Machine / vehicle
            <select value={form.vehicle_id} onChange={set("vehicle_id")} required>
              <option value="">Select</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.vehicle_number}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          Litres
          <input type="number" step="any" min="0" value={form.litres} onChange={set("litres")} required />
        </label>
        {form.type === "purchase" && (
          <label>
            Rate per litre (₹)
            <input type="number" step="any" min="0" value={form.rate} onChange={set("rate")} />
          </label>
        )}
        {form.type === "issue" && (
          <label>
            Received by
            <input value={form.receiver} onChange={set("receiver")} />
          </label>
        )}
        <button type="submit">Save entry</button>
        {msg && <p className="ok">{msg}</p>}
      </form>

      <h2>Diesel issued by machine</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Machine / vehicle</th>
              <th>Litres</th>
            </tr>
          </thead>
          <tbody>
            {(data?.by_vehicle || []).length === 0 && (
              <tr>
                <td colSpan="2">Nothing issued yet.</td>
              </tr>
            )}
            {(data?.by_vehicle || []).map((v) => (
              <tr key={v.vehicle}>
                <td>{v.vehicle}</td>
                <td>{litres(v.litres)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Recent entries</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Type</th>
              <th>Machine / vehicle</th>
              <th>Litres</th>
              <th>Rate</th>
              <th>Amount</th>
            </tr>
          </thead>
          <tbody>
            {(data?.recent || []).length === 0 && (
              <tr>
                <td colSpan="6">No entries yet.</td>
              </tr>
            )}
            {(data?.recent || []).map((r) => (
              <tr key={r.id}>
                <td>{r.date}</td>
                <td>{r.type}</td>
                <td>{r.vehicle || "-"}</td>
                <td>{litres(r.litres)}</td>
                <td>{r.rate ? "₹" + Number(r.rate).toFixed(2) : "-"}</td>
                <td>{r.amount ? inr(r.amount) : "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
