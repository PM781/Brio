import { inr, tonnes } from "../format";

const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;

export function Stat({ label, value, hint }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}

export default function SummaryView({ data, showDetail = true }) {
  const t = data.totals;
  return (
    <>
      <div className="stats">
        <Stat label="Dispatched" value={`${tonnes(t.tonnes_out)} t`} hint={plural(t.tickets_out, "ticket")} />
        <Stat label="Produced" value={`${tonnes(t.tonnes_produced)} t`} hint="finished material" />
        <Stat label="Boulders crushed" value={`${tonnes(t.tonnes_crushed)} t`} />
        <Stat label="Received (boulders)" value={`${tonnes(t.tonnes_in)} t`} hint={plural(t.tickets_in, "ticket")} />
        <Stat label="Sales" value={inr(t.sales)} hint={`${inr(t.paid)} paid`} />
        <Stat label="Outstanding" value={inr(t.outstanding)} hint="credit + outstanding sales" />
        <Stat label="Expenses" value={inr(t.expenses)} />
        <Stat label="Labour paid" value={inr(t.labour_paid)} hint="wages + advances" />
        <Stat label="Sales - expenses" value={inr(t.sales_minus_expenses)} />
      </div>

      {showDetail && (
        <>
          <h2>By material</h2>
          <div className="table-wrap"><table>
            <thead>
              <tr>
                <th>Material</th>
                <th>Direction</th>
                <th>Tonnes</th>
                <th>Tickets</th>
                <th>Sales</th>
              </tr>
            </thead>
            <tbody>
              {data.materials.length === 0 && (
                <tr>
                  <td colSpan="5">No tickets in this period.</td>
                </tr>
              )}
              {data.materials.map((m) => (
                <tr key={`${m.material}-${m.direction}`}>
                  <td>{m.material}</td>
                  <td>{m.direction}</td>
                  <td>{tonnes(m.tonnes)}</td>
                  <td>{m.tickets}</td>
                  <td>{m.direction === "outbound" ? inr(m.amount) : "-"}</td>
                </tr>
              ))}
            </tbody>
          </table></div>

          <h2>Production by material</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Material</th>
                  <th>Tonnes</th>
                </tr>
              </thead>
              <tbody>
                {data.production.length === 0 && (
                  <tr>
                    <td colSpan="2">No production entered in this period.</td>
                  </tr>
                )}
                {data.production.map((p) => (
                  <tr key={p.material}>
                    <td>
                      {p.material}
                      {p.category === "raw" ? " (crushed)" : ""}
                    </td>
                    <td>{tonnes(p.tonnes)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h2>By shift</h2>
          <div className="table-wrap"><table>
            <thead>
              <tr>
                <th>Shift</th>
                <th>Dispatched (t)</th>
                <th>Received (t)</th>
                <th>Tickets</th>
              </tr>
            </thead>
            <tbody>
              {data.by_shift.length === 0 && (
                <tr>
                  <td colSpan="4">No tickets in this period.</td>
                </tr>
              )}
              {data.by_shift.map((s) => (
                <tr key={s.shift}>
                  <td>{s.shift}</td>
                  <td>{tonnes(s.tonnes_out)}</td>
                  <td>{tonnes(s.tonnes_in)}</td>
                  <td>{s.tickets}</td>
                </tr>
              ))}
            </tbody>
          </table></div>

          <h2>Expenses by category</h2>
          <div className="table-wrap"><table>
            <thead>
              <tr>
                <th>Category</th>
                <th>Entries</th>
                <th>Amount</th>
              </tr>
            </thead>
            <tbody>
              {data.expenses.length === 0 && (
                <tr>
                  <td colSpan="3">No expenses in this period.</td>
                </tr>
              )}
              {data.expenses.map((e) => (
                <tr key={e.category}>
                  <td>{e.category}</td>
                  <td>{e.count}</td>
                  <td>{inr(e.amount)}</td>
                </tr>
              ))}
              {data.expenses.length > 0 && (
                <tr className="total">
                  <td>Total</td>
                  <td />
                  <td>{inr(t.expenses)}</td>
                </tr>
              )}
            </tbody>
          </table></div>

          {data.trend.length > 0 && (
            <>
              <h2>{data.period === "weekly" || data.period === "monthly" ? "Day by day" : "Month by month"}</h2>
              <div className="table-wrap"><table>
                <thead>
                  <tr>
                    <th>{data.period === "weekly" || data.period === "monthly" ? "Day" : "Month"}</th>
                    <th>Produced (t)</th>
                    <th>Dispatched (t)</th>
                    <th>Sales</th>
                    <th>Expenses</th>
                  </tr>
                </thead>
                <tbody>
                  {data.trend.map((r) => (
                    <tr key={r.label}>
                      <td>{r.label}</td>
                      <td>{tonnes(r.produced)}</td>
                      <td>{tonnes(r.tonnes_out)}</td>
                      <td>{inr(r.sales)}</td>
                      <td>{inr(r.expenses)}</td>
                    </tr>
                  ))}
                </tbody>
              </table></div>
            </>
          )}
        </>
      )}
    </>
  );
}
