import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api/client";
import { COMPANY, SUPPORT } from "../config";
import logo from "../assets/brio-logo.png";

export default function Login() {
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const { data } = await api.post("/auth/login", { phone, password });
      try {
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("role", data.role || "data_entry");
        localStorage.setItem("modules", JSON.stringify(data.modules || []));
      } catch {
        /* storage unavailable: login will not persist */
      }
      const mods = data.modules || [];
      navigate(mods.includes("dashboard") ? "/dashboard" : mods.includes("myrecord") ? "/my-record" : "/dashboard");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div className="login-page">
      <div className="login-side">
        <div className="brand">
          <img src={logo} alt="Brio" className="brand-mark" />
          <span className="brand-text">
            <strong>{COMPANY.product}</strong>
          </span>
        </div>
        <div>
          <h1>{COMPANY.tagline}</h1>
          <p>Weighbridge tickets, production, stock, expenses and outstanding payments in one place.</p>
        </div>
        <small>{COMPANY.name}</small>
      </div>
      <div className="login-main">
        <form className="login-form" onSubmit={handleSubmit}>
          <h2>Sign in</h2>
          <p className="muted">Use the phone number and password issued to you.</p>
          <label>
            Phone number
            <input value={phone} onChange={(e) => setPhone(e.target.value)} autoFocus />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          <button type="submit" className="btn btn-primary">
            Sign in
          </button>
          {error && <p className="error">{error}</p>}
          <p className="muted small">
            Trouble signing in? {SUPPORT.email} &middot; {SUPPORT.phone}
          </p>
        </form>
      </div>
    </div>
  );
}
