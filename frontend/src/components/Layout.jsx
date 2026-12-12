import { useEffect, useRef, useState } from "react";
import { NavLink, Navigate, useNavigate } from "react-router-dom";
import AssistantPanel from "./AssistantPanel";
import { COMPANY, SUPPORT, TEAM, PROJECT } from "../config";
import logo from "../assets/brio-logo.png";

const NAV = [
  {
    heading: "Overview",
    items: [
      ["/dashboard", "Dashboard", "dashboard"],
      ["/my-record", "My attendance & salary", "myrecord"],
      ["/reports", "Reports", "reports"],
    ],
  },
  {
    heading: "Operations",
    items: [
      ["/tickets/new", "Weighbridge ticket", "tickets"],
      ["/production/new", "Production", "production"],
      ["/stock", "Stock", "stock"],
      ["/diesel", "Diesel", "diesel"],
      ["/fuel", "Fuel readings", "diesel"],
    ],
  },
  {
    heading: "People",
    items: [
      ["/attendance", "Attendance", "attendance"],
      ["/payroll", "Payroll", "payroll"],
      ["/staff", "Staff register", "staff"],
    ],
  },
  {
    heading: "Accounts",
    items: [
      ["/outstanding", "Outstanding payments", "outstanding"],
      ["/expenses/new", "Expenses", "expenses"],
      ["/labour", "Labour payments", "labour"],
      ["/murugan", "Murugan account", "murugan"],
    ],
  },
];

export default function Layout({ title, children }) {
  const navigate = useNavigate();
  const [aiOpen, setAiOpen] = useState(false);
  const sidebarRef = useRef(null);

  // Every page mounts its own <Layout>, so the sidebar is a brand-new DOM node on every navigation
  // and would otherwise always start scrolled to the top. Remember where it was and restore it, so
  // clicking a link near the bottom of the nav (e.g. Users) doesn't visibly jump the list back up.
  useEffect(() => {
    const el = sidebarRef.current;
    if (!el) return undefined;
    const saved = sessionStorage.getItem("brio_sidebar_scroll");
    if (saved) el.scrollTop = Number(saved) || 0;
    const onScroll = () => sessionStorage.setItem("brio_sidebar_scroll", String(el.scrollTop));
    el.addEventListener("scroll", onScroll);
    return () => el.removeEventListener("scroll", onScroll);
  }, []);
  let token = null;
  try {
    token = localStorage.getItem("token");
  } catch {
    token = null;
  }
  if (!token) return <Navigate to="/" replace />;
  let modules = [];
  try {
    modules = JSON.parse(localStorage.getItem("modules") || "[]");
  } catch {
    modules = [];
  }
  const allowed = (key) => key === null || modules.includes(key);
  const groups = [
    ...NAV,
    { heading: "Administration", items: [["/users", "Users", "users"], ["/corrections", "Corrections & audit", "corrections"]] },
  ]
    .map((g) => ({ ...g, items: g.items.filter(([, , key]) => allowed(key)) }))
    .filter((g) => g.items.length > 0);

  function logout() {
    try {
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      localStorage.removeItem("modules");
    } catch {
      /* ignore */
    }
    navigate("/");
  }

  const today = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <img src={logo} alt="Brio" className="brand-mark" />
          <span className="brand-text">
            <strong>{COMPANY.product}</strong>
            <small>{COMPANY.tagline}</small>
          </span>
        </div>
        <div className="topbar-right">
          <span className="topbar-date">{today}</span>
          {modules.includes("assistant") && (
            <button className="btn btn-ai btn-sm" onClick={() => setAiOpen((v) => !v)}>
              Brio Assistant
            </button>
          )}
          <button className="btn btn-outline btn-sm" onClick={logout}>
            Log out
          </button>
        </div>
      </header>

      <div className="body">
        <aside className="sidebar" ref={sidebarRef}>
          <nav>
            {groups.map((g) => (
              <div className="nav-group" key={g.heading}>
                <div className="nav-heading">{g.heading}</div>
                {g.items.map(([to, label]) => (
                  <NavLink key={to} to={to} className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
                    {label}
                  </NavLink>
                ))}
              </div>
            ))}
          </nav>
          <div className="sidebar-foot">{COMPANY.name}</div>
        </aside>

        <main className="content">
          <h1 className="page-title">{title}</h1>
          {children}
        </main>
      </div>

      {aiOpen && <AssistantPanel onClose={() => setAiOpen(false)} />}

      <footer className="footer">
        <div className="footer-grid">
          <div>
            <div className="footer-title">Need help?</div>
            <div>{SUPPORT.email}</div>
            <div>{SUPPORT.phone}</div>
            <div className="muted">{SUPPORT.hours}</div>
          </div>
          {TEAM.map((m) => (
            <div key={m.name}>
              <div className="footer-title">{m.name}</div>
              <div className="muted">{m.role}</div>
              <div>{m.email}</div>
              <div>{m.phone}</div>
            </div>
          ))}
        </div>
        <div className="footer-base">
          <span>
            &copy; {new Date().getFullYear()} {COMPANY.name}. All rights reserved.
          </span>
          <span>{PROJECT}</span>
        </div>
      </footer>
    </div>
  );
}
