import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";
import SummaryView from "../components/SummaryView";
import { isoDate, shiftDate } from "../format";

const PERIODS = [
  ["daily", "Daily"],
  ["weekly", "Weekly"],
  ["monthly", "Monthly"],
  ["half_yearly", "Half-yearly"],
  ["annual", "Annual"],
];

export default function Reports() {
  const [period, setPeriod] = useState("daily");
  const [on, setOn] = useState(isoDate(new Date()));
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    api
      .get("/reports/summary", { params: { period, on } })
      .then((res) => setData(res.data))
      .catch((err) => setError(errorMessage(err)));
  }, [period, on]);

  return (
    <Layout title="Reports">
      <div className="tabs">
        {PERIODS.map(([key, label]) => (
          <button key={key} className={key === period ? "tab active" : "tab"} onClick={() => setPeriod(key)}>
            {label}
          </button>
        ))}
      </div>

      <div className="row picker">
        <button onClick={() => setOn(shiftDate(on, period, -1))}>&lt; Prev</button>
        <input type="date" value={on} onChange={(e) => e.target.value && setOn(e.target.value)} />
        <button onClick={() => setOn(shiftDate(on, period, 1))}>Next &gt;</button>
        <button onClick={() => setOn(isoDate(new Date()))}>Today</button>
      </div>

      {error && <p className="error">{error}</p>}
      {data && (
        <>
          <h2 className="period-label">{data.label}</h2>
          <SummaryView data={data} />
        </>
      )}
    </Layout>
  );
}
