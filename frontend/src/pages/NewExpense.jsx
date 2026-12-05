import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";

const today = () => new Date().toISOString().slice(0, 10);

export default function NewExpense() {
  const [form, setForm] = useState({ date: today(), category_id: "", entity_id: "", amount: "", remarks: "" });
  const [categories, setCategories] = useState([]);
  const [entities, setEntities] = useState([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.get("/lookups/expense-categories"), api.get("/lookups/entities")])
      .then(([c, e]) => {
        setCategories(c.data);
        setEntities(e.data);
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/expenses/", {
        ...form,
        category_id: Number(form.category_id),
        entity_id: Number(form.entity_id),
        remarks: form.remarks || null,
      });
      setMsg("Expense saved.");
      setForm((f) => ({ ...f, amount: "", remarks: "" }));
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Layout title="New expense">
      <form className="card" onSubmit={handleSubmit}>
        <label>
          Date
          <input type="date" value={form.date} onChange={set("date")} required />
        </label>
        <label>
          Category
          <select value={form.category_id} onChange={set("category_id")} required>
            <option value="">Select</option>
            {categories.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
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
          Amount
          <input type="number" step="any" min="0.01" value={form.amount} onChange={set("amount")} required />
        </label>
        <label>
          Remarks
          <input value={form.remarks} onChange={set("remarks")} />
        </label>
        <button type="submit">Save expense</button>
        {msg && <p className="ok">{msg}</p>}
        {error && <p className="error">{error}</p>}
      </form>
    </Layout>
  );
}
