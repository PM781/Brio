import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { inr, isoDate } from "../format";

const MODES = [["cash", "Cash"], ["phonepe", "PhonePe"], ["rtgs", "RTGS"], ["cheque", "Cheque"]];

export default function Outstanding() {
  const [data, setData] = useState(null);
  const [payments, setPayments] = useState([]);
  const [pay, setPay] = useState({ party_name: "", date: isoDate(new Date()), amount: "", payment_mode: "cash" });
  const [open, setOpen] = useState({ party_name: "", amount: "" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    Promise.all([api.get("/ledger/"), api.get("/ledger/payments")])
      .then(([o, p]) => {
        setData(o.data);
        setPayments(p.data);
      })
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
  }, []);

  async function submitPayment(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/ledger/payments", pay);
      setMsg("Payment recorded.");
      setPay((f) => ({ ...f, amount: "" }));
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function submitOpening(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/ledger/opening", open);
      setMsg("Opening balance saved.");
      setOpen({ party_name: "", amount: "" });
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  const parties = data?.parties || [];

  return (
    <Layout title="Outstanding payments">
      {error && <p className="error">{error}</p>}
      {msg && <p className="ok">{msg}</p>}
      <div className="stats">
        <div className="stat">
          <div className="stat-label">Total outstanding</div>
          <div className="stat-value">{inr(data?.total_outstanding)}</div>
        </div>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Party</th>
              <th>Earlier balance</th>
              <th>Credit sales</th>
              <th>Paid</th>
              <th>Balance due</th>
              <th>Last payment</th>
            </tr>
          </thead>
          <tbody>
            {parties.length === 0 && (
              <tr>
                <td colSpan="6">No credit sales yet.</td>
              </tr>
            )}
            {parties.map((p) => (
              <tr key={p.party}>
                <td>{p.party}</td>
                <td>{inr(p.opening)}</td>
                <td>{inr(p.billed)}</td>
                <td>{inr(p.paid)}</td>
                <td className={p.balance > 0 ? "neg" : ""}>
                  <strong>{inr(p.balance)}</strong>
                </td>
                <td>{p.last_payment || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">
        Credit sales are every outgoing ticket marked "credit" or "pending", grouped by the party name on the ticket. Type the
        party name the same way each time; capital letters and extra spaces don't matter.
      </p>

      <datalist id="party-list">
        {parties.map((p) => (
          <option key={p.party} value={p.party} />
        ))}
      </datalist>

      <h2>Record a payment received</h2>
      <form className="card" onSubmit={submitPayment}>
        <label>
          Party
          <input list="party-list" value={pay.party_name} onChange={(e) => setPay({ ...pay, party_name: e.target.value })} required />
        </label>
        <label>
          Date
          <input type="date" value={pay.date} onChange={(e) => setPay({ ...pay, date: e.target.value })} required />
        </label>
        <label>
          Amount (₹)
          <input type="number" step="any" value={pay.amount} onChange={(e) => setPay({ ...pay, amount: e.target.value })} required />
        </label>
        <label>
          Mode
          <select value={pay.payment_mode} onChange={(e) => setPay({ ...pay, payment_mode: e.target.value })}>
            {MODES.map(([k, l]) => (
              <option key={k} value={k}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <button type="submit">Save payment</button>
      </form>

      <h2>Amount already owed before Brio started</h2>
      <form className="card" onSubmit={submitOpening}>
        <label>
          Party
          <input list="party-list" value={open.party_name} onChange={(e) => setOpen({ ...open, party_name: e.target.value })} required />
        </label>
        <label>
          Amount owed (₹)
          <input type="number" step="any" min="0" value={open.amount} onChange={(e) => setOpen({ ...open, amount: e.target.value })} required />
        </label>
        <button type="submit">Save</button>
      </form>

      <h2>Recent payments</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Party</th>
              <th>Amount</th>
              <th>Mode</th>
            </tr>
          </thead>
          <tbody>
            {payments.length === 0 && (
              <tr>
                <td colSpan="4">No payments yet.</td>
              </tr>
            )}
            {payments.map((p) => (
              <tr key={p.id}>
                <td>{p.date}</td>
                <td>{p.party}</td>
                <td>{inr(p.amount)}</td>
                <td>{p.payment_mode}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Layout>
  );
}
