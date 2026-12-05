import { useEffect, useState } from "react";
import api, { errorMessage } from "../api/client";
import Layout from "../components/Layout";

const ROLE_LABEL = { admin: "Admin", manager: "Director", accountant: "Accountant", labourer: "Labourer", data_entry: "Data entry (old)" };
const label = (r) => ROLE_LABEL[r] || r;

export default function Users() {
  const [data, setData] = useState({ roles: [], users: [] });
  const [form, setForm] = useState({ name: "", phone: "", password: "", role: "manager" });
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api
      .get("/users/")
      .then((r) => setData(r.data))
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
  }, []);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function create(e) {
    e.preventDefault();
    setMsg("");
    setError("");
    try {
      await api.post("/users/", form);
      setMsg(`Login created for ${form.name}.`);
      setForm({ name: "", phone: "", password: "", role: "manager" });
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function patch(u, body, done) {
    setMsg("");
    setError("");
    try {
      await api.patch(`/users/${u.id}`, body);
      setMsg(done);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  function resetPassword(u) {
    const pw = window.prompt(`New password for ${u.name} (at least 8 characters):`);
    if (pw) patch(u, { password: pw }, `Password reset for ${u.name}.`);
  }

  return (
    <Layout title="Users">
      {error && <p className="error">{error}</p>}
      {msg && <p className="ok">{msg}</p>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Name</th><th>Phone (login)</th><th>Role</th><th>Status</th><th></th></tr>
          </thead>
          <tbody>
            {data.users.map((u) => (
              <tr key={u.id}>
                <td>{u.name}</td>
                <td>{u.phone}</td>
                <td>
                  <select value={u.role} onChange={(e) => patch(u, { role: e.target.value }, `${u.name} is now ${label(e.target.value)}.`)}>
                    {(data.roles.includes(u.role) ? data.roles : [...data.roles, u.role]).map((r) => (
                      <option key={r} value={r}>{label(r)}</option>
                    ))}
                  </select>
                </td>
                <td>{u.active ? "Active" : "Disabled"}</td>
                <td className="actions">
                  <button className="btn-secondary btn-sm" onClick={() => resetPassword(u)}>Reset password</button>{" "}
                  <button
                    className={u.active ? "btn-danger btn-sm" : "btn-secondary btn-sm"}
                    onClick={() => patch(u, { active: !u.active }, u.active ? `${u.name} can no longer log in.` : `${u.name} can log in again.`)}
                  >
                    {u.active ? "Disable" : "Enable"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">Changes to a role take effect the next time that person logs in. Disabling a login blocks it immediately.</p>

      <h2>Add a user</h2>
      <form className="card" onSubmit={create}>
        <label>Full name<input value={form.name} onChange={set("name")} required /></label>
        <label>Phone number (used to log in)<input value={form.phone} onChange={set("phone")} inputMode="numeric" required /></label>
        <label>Temporary password (min 8 characters)<input type="password" value={form.password} onChange={set("password")} required minLength={8} /></label>
        <label>
          Role
          <select value={form.role} onChange={set("role")}>
            {data.roles.map((r) => (
              <option key={r} value={r}>{label(r)}</option>
            ))}
          </select>
        </label>
        <button type="submit">Create login</button>
      </form>
    </Layout>
  );
}
