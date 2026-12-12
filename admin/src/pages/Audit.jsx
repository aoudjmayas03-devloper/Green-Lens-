import { useEffect, useState } from "react";
import { api } from "../../../app/src/api.js";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Spinner } from "../../../app/src/ui.jsx";

const PAGE = 50;

export default function Audit() {
  const { t, et } = useI18n();
  const [rows, setRows] = useState(null);
  const [more, setMore] = useState(false);
  const [action, setAction] = useState("");
  const [err, setErr] = useState("");

  async function load(offset) {
    try {
      const qs = new URLSearchParams({ limit: PAGE, offset });
      if (action.trim()) qs.set("action", action.trim());
      const r = await api(`/admin/audit?${qs}`);
      setRows((prev) => (offset === 0 ? r : [...(prev || []), ...r]));
      setMore(r.length === PAGE);
    } catch (e) { setErr(et(e)); }
  }
  useEffect(() => { setRows(null); const h = setTimeout(() => load(0), 250); return () => clearTimeout(h); }, [action]); // eslint-disable-line

  return (
    <>
      <h2>{t("nav_audit")}</h2>
      <input className="search" value={action} onChange={(e) => setAction(e.target.value)} placeholder={`${t("audit_action")} (plant_publish…)`} aria-label={t("audit_action")} dir="ltr" />
      {err && <p className="error">{err}</p>}
      {!rows && !err && <Spinner />}
      <div className="scroll-x">
        <table className="table"><thead><tr><th>{t("created")}</th><th>{t("audit_who")}</th><th>{t("audit_action")}</th><th>{t("audit_item")}</th><th>{t("audit_result")}</th></tr></thead><tbody>
          {(rows || []).map((r) => (
            <tr key={r.id}>
              <td className="small">{new Date(r.created_at).toLocaleString()}</td>
              <td className="small" dir="ltr">{r.admin_email || r.admin_id.slice(0, 8)}</td>
              <td className="small" dir="ltr">{r.action}</td>
              <td className="small" dir="ltr">{r.entity_type}:{String(r.entity_id).slice(0, 8)}</td>
              <td><span className={`badge ${r.result === "success" ? "verified" : ""}`}>{r.result}</span></td>
            </tr>
          ))}
        </tbody></table>
      </div>
      {more && <button className="btn btn-ghost" onClick={() => load(rows.length)}>{t("more")}</button>}
    </>
  );
}
