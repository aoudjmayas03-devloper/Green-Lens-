import { useEffect, useState } from "react";
import { api } from "../../../app/src/api.js";
import { useAuth } from "../../../app/src/auth.jsx";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Msg, Spinner, useRun } from "../../../app/src/ui.jsx";

export default function Reports() {
  const { t, et } = useI18n();
  const { can } = useAuth();
  const { run, err } = useRun();
  const [status, setStatus] = useState("open");
  const [items, setItems] = useState(null);
  const [lerr, setLerr] = useState("");
  const load = () => { setItems(null); api(`/admin/reports${status ? `?status=${status}` : ""}`).then(setItems).catch((e) => setLerr(et(e))); };
  useEffect(load, [status]); // eslint-disable-line

  return (
    <>
      <h2>{t("nav_reports")}</h2>
      <div className="row">
        {["open", "accepted", "rejected", "resolved", ""].map((s) => (
          <button key={s || "all"} className={"btn btn-sm " + (status === s ? "btn-sun" : "btn-ghost")} onClick={() => setStatus(s)}>{s ? t(`rs_${s}`) : t("all")}</button>
        ))}
      </div>
      <Msg err={err || lerr} />
      {!items && !lerr && <Spinner />}
      {items && items.length === 0 && <p className="muted">{t("empty")}</p>}
      {(items || []).map((r) => (
        <div key={r.id} className="card">
          <div className="row between"><strong>{r.kind}</strong><span className="muted small">{new Date(r.created_at).toLocaleString()}</span></div>
          {r.suggested_name && <p>{t("suggested")}: <strong>{r.suggested_name}</strong></p>}
          {r.note && <p className="small">{r.note}</p>}
          {r.has_image && <p className="muted small">📎</p>}
          {can("review") && (
            <select value={r.status} aria-label={t("set_status")} onChange={async (e) => { if (await run(() => api(`/admin/reports/${r.id}/status`, { method: "POST", json: { status: e.target.value } }))) load(); }}>
              {["open", "accepted", "rejected", "resolved"].map((s) => <option key={s} value={s}>{t(`rs_${s}`)}</option>)}
            </select>
          )}
        </div>
      ))}
    </>
  );
}
