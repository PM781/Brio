import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { can, errorMessage } from "../api/client";
import Layout from "../components/Layout";
import SummaryView from "../components/SummaryView";
import { inr } from "../format";

export default function Dashboard() {
  const [today, setToday] = useState(null);
  const [tickets, setTickets] = useState(null);
  const [expenses, setExpenses] = useState(null);
  const [categories, setCategories] = useState({});
  const [error, setError] = useState("");

  const showTickets = can("tickets");
  const showExpenses = can("expenses");

  useEffect(() => {
    // Each section is fetched (and fails) on its own, so one role not having a section never
    // blocks the rest of the dashboard.
    api.get("/reports/summary", { params: { period: "daily" } }).then((r) => setToday(r.data)).catch((e) => setError(errorMessage(e)));
    if (showTickets) {
      api.get("/tickets/?limit=10").then((r) => setTickets(r.data)).catch(() => setTickets([]));
    }
    if (showExpenses) {
      api.get("/expenses/?limit=10").then((r) => setExpenses(r.data)).catch(() => setExpenses([]));
      api.get("/lookups/expense-categories").then((r) => setCategories(Object.fromEntries(r.data.map((x) => [x.id, x.name])))).catch(() => {});
    }
  }, [showTickets, showExpenses]);

  return (
    <Layout title="Dashboard">
      {error && <p className="error">{error}</p>}

      {today && (
        <>
          <h2 className="period-label">Today: {today.label}</h2>
          <SummaryView data={today} showDetail={false} />
          <p>
            <Link to="/reports">Open full daily, weekly, monthly and annual reports</Link>
          </p>
        </>
      )}

      {showTickets && (
        <>
          <h2>Latest tickets</h2>
          <div className="table-wrap"><table>
            <thead>
              <tr><th>Ticket</th><th>Direction</th><th>Party</th><th>Net (kg)</th><th>Payment</th></tr>
            </thead>
            <tbody>
              {tickets && tickets.length === 0 && (
                <tr><td colSpan="5">No tickets yet.</td></tr>
              )}
              {(tickets || []).map((t) => (
                <tr key={t.id}>
                  <td>{t.ticket_number}</td>
                  <td>{t.direction}</td>
                  <td>{t.counterparty_name || "-"}</td>
                  <td>{Number(t.net_weight).toLocaleString("en-IN")}</td>
                  <td>{t.payment_status || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </>
      )}

      {showExpenses && (
        <>
          <h2>Latest expenses</h2>
          <div className="table-wrap"><table>
            <thead>
              <tr><th>Date</th><th>Category</th><th>Amount</th><th>Remarks</th></tr>
            </thead>
            <tbody>
              {expenses && expenses.length === 0 && (
                <tr><td colSpan="4">No expenses yet.</td></tr>
              )}
              {(expenses || []).map((e) => (
                <tr key={e.id}>
                  <td>{e.date}</td>
                  <td>{categories[e.category_id] || e.category_id}</td>
                  <td>{inr(e.amount)}</td>
                  <td>{e.remarks || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </>
      )}
    </Layout>
  );
}
