import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import { Stat } from "../components/SummaryView";
import { inr, isoDate } from "../format";

const LABEL = { P: "Present", H: "Half day", A: "Absent" };

export default function MyRecord() {
  const [month, setMonth] = useState(isoDate(new Date()).slice(0, 7));
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setError(""); setD(null);
    api.get("/staff/me", { params: { month } }).then((r) => setD(r.data)).catch((e) => setError(errorMessage(e)));
  }, [month]);
  const s = d?.summary;
  return (
    <Layout title="My attendance and salary">
      <div className="row picker">
        <label className="inline">Month <input type="month" value={month} onChange={(e) => e.target.value && setMonth(e.target.value)} /></label>
      </div>
      {error && <p className="error">{error}</p>}
      {d && (
        <>
          <p className="muted" style={{ marginTop: 0 }}>{d.name}{d.designation ? `, ${d.designation}` : ""}</p>
          <div className="stats">
            <Stat label="Days present" value={s.present} hint={`${s.half} half days · ${s.absent} absent`} />
            {!d.pay_hidden && <Stat label="Earned" value={inr(s.earned)} hint={s.salary ? `on ${inr(s.salary)} per month` : "salary not set yet"} />}
            {!d.pay_hidden && <Stat label="Advances" value={inr(s.advances)} />}
            {!d.pay_hidden && <Stat label="Balance" value={inr(s.balance)} hint="earned - advances - paid" />}
          </div>
          <h2>Attendance</h2>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Date</th><th>Status</th></tr></thead>
              <tbody>
                {d.attendance.length === 0 && <tr><td colSpan="2">No attendance marked this month.</td></tr>}
                {d.attendance.map((a) => <tr key={a.date}><td>{a.date}</td><td>{LABEL[a.status] || a.status}</td></tr>)}
              </tbody>
            </table>
          </div>
          {!d.pay_hidden && (
            <>
              <h2>Payments</h2>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Date</th><th>Wages</th><th>Advance</th><th>Mode</th></tr></thead>
                  <tbody>
                    {d.payments.length === 0 && <tr><td colSpan="4">No payments this month.</td></tr>}
                    {d.payments.map((p, i) => <tr key={i}><td>{p.date}</td><td>{inr(p.wages)}</td><td>{inr(p.advance)}</td><td>{p.mode}</td></tr>)}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </Layout>
  );
}
