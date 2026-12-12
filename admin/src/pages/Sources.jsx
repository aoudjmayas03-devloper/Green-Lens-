import { useEffect, useState } from "react";
import { api } from "../../../app/src/api.js";
import { useAuth } from "../../../app/src/auth.jsx";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Msg, Spinner, useRun } from "../../../app/src/ui.jsx";

export default function Sources() {
  const { t, et } = useI18n();
  const { can } = useAuth();
  const { run, busy, err } = useRun();
  const [items, setItems] = useState(null);
  const [lerr, setLerr] = useState("");
  const empty = { title: "", publisher: "", url: "", license: "", attribution: "" };
  const [f, setF] = useState(empty);
  const load = () => api("/admin/sources").then(setItems).catch((e) => setLerr(et(e)));
  useEffect(() => { load(); }, []); // eslint-disable-line

  async function create(e) {
    e.preventDefault();
    if (await run(() => api("/admin/sources", { method: "POST", json: f }))) { setF(empty); load(); }
  }
  return (
    <>
      <h2>{t("nav_sources")}</h2>
      {can("write") && (
        <form className="card form inline" onSubmit={create}>
          <h3>{t("new_source")}</h3>
          <input required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder={t("title_f")} aria-label={t("title_f")} />
          <input value={f.publisher} onChange={(e) => setF({ ...f, publisher: e.target.value })} placeholder={t("publisher")} aria-label={t("publisher")} />
          <input pattern="(https?://.*)?" value={f.url} onChange={(e) => setF({ ...f, url: e.target.value })} placeholder="https://" aria-label="URL" dir="ltr" />
          <input value={f.license} onChange={(e) => setF({ ...f, license: e.target.value })} placeholder={t("license")} aria-label={t("license")} />
          <input value={f.attribution} onChange={(e) => setF({ ...f, attribution: e.target.value })} placeholder={t("attribution")} aria-label={t("attribution")} />
          <Msg err={err} />
          <button className="btn btn-sun" disabled={busy}>{t("create")}</button>
        </form>
      )}
      {lerr && <p className="error">{lerr}</p>}
      {!items && !lerr && <Spinner />}
      {items && items.length === 0 && <p className="muted">{t("empty")}</p>}
      <table className="table"><tbody>
        {(items || []).map((s) => (
          <tr key={s.id}>
            <td>{s.title}<div className="muted small">{[s.publisher, s.license].filter(Boolean).join(" · ") || "—"}</div>
              {/^https?:\/\//.test(s.url) && <a className="small" href={s.url} target="_blank" rel="noopener noreferrer" dir="ltr">{s.url}</a>}</td>
            <td><span className={`badge ${s.verified ? "verified" : ""}`}>{s.verified ? t("verified") : t("unverified")}</span></td>
            <td>{can("review") && !s.verified && <button className="link-ok" onClick={async () => { if (await run(() => api(`/admin/sources/${s.id}/verify`, { method: "POST" }))) load(); }}>{t("verify")}</button>}</td>
          </tr>
        ))}
      </tbody></table>
    </>
  );
}
