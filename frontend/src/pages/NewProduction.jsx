import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { MACHINE_TYPES, isMachine } from "../machines";
import { isoDate, tonnes } from "../format";

export default function NewProduction() {
  const [date, setDate] = useState(isoDate(new Date()));
  const [shift, setShift] = useState("Day");
  const [materialId, setMaterialId] = useState("");
  const [machineId, setMachineId] = useState("");
  const [amount, setAmount] = useState("");
  const [remarks, setRemarks] = useState("");
  const [materials, setMaterials] = useState([]);
  const [machines, setMachines] = useState([]);
  const [entries, setEntries] = useState([]);
  const [newMachine, setNewMachine] = useState("");
  const [newMachineType, setNewMachineType] = useState("other_machine");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const loadEntries = (d) =>
    api.get("/production/", { params: { on: d } }).then((r) => setEntries(r.data));

  useEffect(() => {
    Promise.all([api.get("/lookups/materials"), api.get("/lookups/vehicles")])
      .then(([m, v]) => {
        setMaterials(m.data);
        setMachines(v.data.filter(isMachine));
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(() => {
    loadEntries(date).catch((err) => setError(errorMessage(err)));
  }, [date]);

  async function addMachine() {
    if (!newMachine.trim()) return;
    try {
      const { data } = await api.post("/lookups/vehicles", { vehicle_number: newMachine, vehicle_type: newMachineType });
      setMachines((m) => [...m, data]);
      setMachineId(String(data.id));
      setNewMachine("");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      const { data } = await api.post("/production/", {
        date,
        shift_label: shift,
        material_id: Number(materialId),
        machine_id: machineId ? Number(machineId) : null,
        tonnes: amount,
        remarks: remarks || null,
      });
      setMsg(`Saved ${tonnes(data.tonnes)} t of ${data.material} (${data.shift} shift)`);
      setAmount("");
      setRemarks("");
      await loadEntries(date);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const selected = materials.find((m) => String(m.id) === materialId);

  return (
    <Layout title="Production entry">
      <form className="card" onSubmit={handleSubmit}>
        <label>
          Date
          <input type="date" value={date} onChange={(e) => e.target.value && setDate(e.target.value)} required />
        </label>
        <label>
          Shift
          <select value={shift} onChange={(e) => setShift(e.target.value)}>
            <option>Day</option>
            <option>Night</option>
          </select>
        </label>
        <label>
          Material
          <select value={materialId} onChange={(e) => setMaterialId(e.target.value)} required>
            <option value="">Select</option>
            {materials.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
                {m.category === "raw" ? " (crushed)" : ""}
              </option>
            ))}
          </select>
        </label>
        {selected?.category === "raw" && <p className="hint">For boulders, enter the tonnes crushed (used up) in this shift.</p>}
        <label>
          Machine (optional)
          <select value={machineId} onChange={(e) => setMachineId(e.target.value)}>
            <option value="">Not specified</option>
            {machines.map((m) => (
              <option key={m.id} value={m.id}>
                {m.vehicle_number}
              </option>
            ))}
          </select>
        </label>
        <div className="row">
          <input placeholder="Machine not listed? Name" value={newMachine} onChange={(e) => setNewMachine(e.target.value)} />
          <select value={newMachineType} onChange={(e) => setNewMachineType(e.target.value)}>
            {MACHINE_TYPES.map(([k, label]) => (
              <option key={k} value={k}>
                {label}
              </option>
            ))}
          </select>
          <button type="button" onClick={addMachine}>
            Add
          </button>
        </div>
        <label>
          Tonnes
          <input type="number" step="any" min="0.001" value={amount} onChange={(e) => setAmount(e.target.value)} required />
        </label>
        <label>
          Remarks
          <input value={remarks} onChange={(e) => setRemarks(e.target.value)} />
        </label>
        <button type="submit">Save production</button>
        {msg && <p className="ok">{msg}</p>}
        {error && <p className="error">{error}</p>}
      </form>

      <h2>Entries on {date}</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Shift</th>
              <th>Material</th>
              <th>Machine</th>
              <th>Tonnes</th>
              <th>Remarks</th>
            </tr>
          </thead>
          <tbody>
            {entries.length === 0 && (
              <tr>
                <td colSpan="5">No production entered for this date.</td>
              </tr>
            )}
            {entries.map((e) => (
              <tr key={e.id}>
                <td>{e.shift || "-"}</td>
                <td>{e.material}</td>
                <td>{e.machine || "-"}</td>
                <td>{tonnes(e.tonnes)}</td>
                <td>{e.remarks || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
