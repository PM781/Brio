import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { isMachine } from "../machines";
import { isoDate } from "../format";

const n1 = (n) => (n == null ? "-" : Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 }));

export default function FuelReadings() {
  const [data, setData] = useState(null);
  const [machines, setMachines] = useState([]);
  const [form, setForm] = useState({ date: isoDate(new Date()), vehicle_id: "", litres: "", start_hr: "", end_hr: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api
      .get("/diesel/readings")
      .then((r) => setData(r.data))
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
    api.get("/lookups/vehicles").then((r) => setMachines(r.data.filter(isMachine)));
  }, []);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function submit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/diesel/readings", { ...form, vehicle_id: Number(form.vehicle_id) });
      setMsg("Saved.");
      setForm((f) => ({ ...f, litres: "", start_hr: f.end_hr, end_hr: "" }));
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Layout title="Fuel readings">
      {error && <p className="error">{error}</p>}
      <h2>Fuel efficiency by machine</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Machine</th>
              <th>Readings</th>
              <th>Total litres</th>
              <th>Total hours</th>
              <th>Litres per hour</th>
            </tr>
          </thead>
          <tbody>
            {(data?.summary || []).length === 0 && (
              <tr>
                <td colSpan="5">No readings yet.</td>
              </tr>
            )}
            {(data?.summary || []).map((s) => (
              <tr key={s.machine}>
                <td>{s.machine}</td>
                <td>{s.readings}</td>
                <td>{n1(s.litres)}</td>
                <td>{n1(s.hours)}</td>
                <td>
                  <strong>{n1(s.litres_per_hr)}</strong>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">Litres per hour = total litres / total running hours, from the hour-meter readings.</p>

      <h2>Add a reading</h2>
      <form className="card" onSubmit={submit}>
        <label>
          Machine
          <select value={form.vehicle_id} onChange={set("vehicle_id")} required>
            <option value="">Select</option>
            {machines.map((m) => (
              <option key={m.id} value={m.id}>
                {m.vehicle_number}
              </option>
            ))}
          </select>
        </label>
        <label>
          Date
          <input type="date" value={form.date} onChange={set("date")} required />
        </label>
        <label>
          Litres used
          <input type="number" step="any" min="0" value={form.litres} onChange={set("litres")} required />
        </label>
        <label>
          Start hour-meter
          <input type="number" step="any" value={form.start_hr} onChange={set("start_hr")} required />
        </label>
        <label>
          End hour-meter
          <input type="number" step="any" value={form.end_hr} onChange={set("end_hr")} required />
        </label>
        <button type="submit">Save reading</button>
        {msg && <p className="ok">{msg}</p>}
      </form>

      <h2>Recent readings</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Machine</th>
              <th>Litres</th>
              <th>Start</th>
              <th>End</th>
              <th>Hours</th>
              <th>L / hr</th>
            </tr>
          </thead>
          <tbody>
            {(data?.recent || []).length === 0 && (
              <tr>
                <td colSpan="7">No readings yet.</td>
              </tr>
            )}
            {(data?.recent || []).map((r) => (
              <tr key={r.id}>
                <td>{r.date}</td>
                <td>{r.machine}</td>
                <td>{n1(r.litres)}</td>
                <td>{n1(r.start_hr)}</td>
                <td>{n1(r.end_hr)}</td>
                <td>{n1(r.total_hr)}</td>
                <td>{n1(r.litres_per_hr)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
