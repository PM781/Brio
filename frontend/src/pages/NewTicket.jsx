import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { isMachine } from "../machines";

const today = () => new Date().toISOString().slice(0, 10);

const blank = {
  ticket_number: "",
  vehicle_id: "",
  material_id: "",
  entity_id: "",
  direction: "outbound",
  counterparty_name: "",
  empty_weight: "",
  loaded_weight: "",
  rate: "",
  amount: "",
  payment_status: "paid",
};

export default function NewTicket() {
  const [form, setForm] = useState(blank);
  const [shiftLabel, setShiftLabel] = useState("Day");
  const [vehicles, setVehicles] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [entities, setEntities] = useState([]);
  const [newVehicle, setNewVehicle] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.get("/lookups/vehicles"), api.get("/lookups/materials"), api.get("/lookups/entities")])
      .then(([v, m, e]) => {
        setVehicles(v.data.filter((x) => !isMachine(x)));
        setMaterials(m.data);
        setEntities(e.data);
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));
  const net = form.loaded_weight !== "" && form.empty_weight !== "" ? Number(form.loaded_weight) - Number(form.empty_weight) : null;

  async function addVehicle() {
    if (!newVehicle.trim()) return;
    try {
      const { data } = await api.post("/lookups/vehicles", { vehicle_number: newVehicle, vehicle_type: "truck" });
      setVehicles((v) => [...v, data]);
      setForm((f) => ({ ...f, vehicle_id: String(data.id) }));
      setNewVehicle("");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      const shift = await api.post("/lookups/shifts", { date: today(), label: shiftLabel });
      const payload = {
        ...form,
        vehicle_id: Number(form.vehicle_id),
        material_id: Number(form.material_id),
        entity_id: Number(form.entity_id),
        shift_id: shift.data.id,
        counterparty_name: form.counterparty_name || null,
        rate: form.rate === "" ? null : form.rate,
        amount: form.amount === "" ? null : form.amount,
      };
      const { data } = await api.post("/tickets/", payload);
      setMsg(`Saved ticket ${data.ticket_number}: net ${Number(data.net_weight).toLocaleString()} kg`);
      setForm({ ...blank, entity_id: form.entity_id, direction: form.direction });
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Layout title="New weighbridge ticket">
      <form className="card two-col" onSubmit={handleSubmit}>
        <label>
          Ticket number
          <input value={form.ticket_number} onChange={set("ticket_number")} required />
        </label>
        <label>
          Direction
          <select value={form.direction} onChange={set("direction")}>
            <option value="outbound">Outbound (sold / dispatched)</option>
            <option value="inbound">Inbound (boulders / purchases)</option>
          </select>
        </label>
        <label>
          Company
          <select value={form.entity_id} onChange={set("entity_id")} required>
            <option value="">Select</option>
            {entities.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Material
          <select value={form.material_id} onChange={set("material_id")} required>
            <option value="">Select</option>
            {materials.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Vehicle
          <select value={form.vehicle_id} onChange={set("vehicle_id")} required>
            <option value="">Select</option>
            {vehicles.map((x) => (
              <option key={x.id} value={x.id}>
                {x.vehicle_number}
              </option>
            ))}
          </select>
        </label>
        <div className="row span-2">
          <input placeholder="Not listed? Type vehicle no." value={newVehicle} onChange={(e) => setNewVehicle(e.target.value)} />
          <button type="button" onClick={addVehicle}>
            Add vehicle
          </button>
        </div>
        <label>
          {form.direction === "outbound" ? "Client" : "Supplier"}
          <input value={form.counterparty_name} onChange={set("counterparty_name")} />
        </label>
        <label>
          Shift
          <select value={shiftLabel} onChange={(e) => setShiftLabel(e.target.value)}>
            <option>Day</option>
            <option>Night</option>
          </select>
        </label>
        <label>
          Empty weight (kg)
          <input type="number" step="any" min="0" value={form.empty_weight} onChange={set("empty_weight")} required />
        </label>
        <label>
          Loaded weight (kg)
          <input type="number" step="any" min="0" value={form.loaded_weight} onChange={set("loaded_weight")} required />
        </label>
        {net !== null && <p className="span-2">Net weight: <strong>{net.toLocaleString()} kg</strong>{net < 0 && " (loaded is less than empty)"}</p>}
        <label>
          Rate (per tonne)
          <input type="number" step="any" min="0" value={form.rate} onChange={set("rate")} />
        </label>
        <label>
          Amount
          <input type="number" step="any" min="0" value={form.amount} onChange={set("amount")} />
        </label>
        <label>
          Payment
          <select value={form.payment_status} onChange={set("payment_status")}>
            <option value="paid">Paid</option>
            <option value="credit">Credit</option>
            <option value="outstanding">Outstanding</option>
          </select>
        </label>
        <button type="submit" className="span-2">Save ticket</button>
        {msg && <p className="ok span-2">{msg}</p>}
        {error && <p className="error span-2">{error}</p>}
      </form>
    </Layout>
  );
}
