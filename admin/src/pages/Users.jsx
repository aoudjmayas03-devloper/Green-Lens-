import { useEffect, useState } from "react";
import { api } from "../../../app/src/api.js";
import { useAuth } from "../../../app/src/auth.jsx";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Msg, Spinner, useRun } from "../../../app/src/ui.jsx";

const ROLES = ["user", "editor", "reviewer", "admin", "superadmin"];

export default function Users() {
  const { t, et } = useI18n();
  const { can, user: me } = useAuth();
  const { run, err } = useRun();
  const [q, setQ] = useState("");
  const [items, setItems] = useState(null);
  const [lerr, setLerr] = useState("");
  const load = () => api(`/admin/users?limit=100${q.trim() ? `&q=${encodeURIComponent(q.trim())}` : ""}`).then(setItems).catch((e) => setLerr(et(e)));
  useEffect(() => { const h = setTimeout(load, 250); return () => clearTimeout(h); }, [q]); // eslint-disable-line

  return (
    <>
      <h2>{t("nav_users")}</h2>
      <input className="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search")} aria-label={t("search")} dir="ltr" />
      <Msg err={err || lerr} />
      {!items && !lerr && <Spinner />}
      <div className="scroll-x">
        <table className="table"><thead><tr><th>{t("email")}</th><th>{t("role")}</th><th>{t("status")}</th><th>{t("two_factor")}</th><th /></tr></thead><tbody>
          {(items || []).map((u) => (
            <tr key={u.id}>
              <td dir="ltr">{u.email}</td>
              <td>
                {can("roles") && u.id !== me.id
                  ? <select value={u.role} aria-label={t("role")} onChange={async (e) => { if (await run(() => api(`/admin/users/${u.id}/role`, { method: "POST", json: { role: e.target.value } }))) load(); }}>{ROLES.map((r) => <option key={r} value={r}>{r}</option>)}</select>
                  : u.role}
              </td>
              <td><span className={`badge ${u.status === "active" ? "verified" : ""}`}>{u.status}</span></td>
              <td>{u.two_factor ? "✓" : "—"}</td>
              <td>
                {u.id !== me.id && (
                  <button className={u.status === "active" ? "link-danger" : "link-ok"} onClick={async () => { if (await run(() => api(`/admin/users/${u.id}/status`, { method: "POST", json: { status: u.status === "active" ? "suspended" : "active" } }))) load(); }}>
                    {u.status === "active" ? t("suspend") : t("activate")}
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody></table>
      </div>
    </>
  );
}
