import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../../../app/src/api.js";
import { useAuth } from "../../../app/src/auth.jsx";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Msg, Spinner, useRun } from "../../../app/src/ui.jsx";

const HABITS = ["tree", "shrub", "herb", "grass", "climber", "succulent", "aquatic", "other"];
const ORIGINS = ["unknown", "native", "endemic", "introduced", "naturalized", "cultivated"];

export default function PlantsList() {
  const { t, et } = useI18n();
  const { can } = useAuth();
  const nav = useNavigate();
  const { run, busy, err } = useRun();
  const [status, setStatus] = useState("");
  const [items, setItems] = useState(null);
  const [lerr, setLerr] = useState("");
  const [f, setF] = useState({ scientific_name: "", family: "", habit: "other", origin_status: "unknown" });

  useEffect(() => {
    setItems(null);
    api(`/admin/plants${status ? `?status=${status}` : ""}`).then(setItems).catch((e) => setLerr(et(e)));
  }, [status]); // eslint-disable-line

  async function create(e) {
    e.preventDefault();
    const body = { ...f, family: f.family.trim() || null };
    const r = await run(() => api("/admin/plants", { method: "POST", json: body }));
    if (r && r.id) nav(`/plants/${r.id}`);
  }

  return (
    <>
      <h2>{t("nav_plants")}</h2>
      {can("write") && (
        <form className="card form inline" onSubmit={create}>
          <h3>{t("new_plant")}</h3>
          <input required minLength={3} value={f.scientific_name} onChange={(e) => setF({ ...f, scientific_name: e.target.value })} placeholder={t("sci_name")} aria-label={t("sci_name")} />
          <input value={f.family} onChange={(e) => setF({ ...f, family: e.target.value })} placeholder={t("family")} aria-label={t("family")} />
          <select value={f.habit} onChange={(e) => setF({ ...f, habit: e.target.value })} aria-label={t("habit")}>{HABITS.map((h) => <option key={h} value={h}>{t(`habit_${h}`)}</option>)}</select>
          <select value={f.origin_status} onChange={(e) => setF({ ...f, origin_status: e.target.value })} aria-label={t("origin")}>{ORIGINS.map((o) => <option key={o} value={o}>{t(`origin_${o}`)}</option>)}</select>
          <Msg err={err} />
          <button className="btn btn-sun" disabled={busy}>{t("create")}</button>
        </form>
      )}
      <div className="row">
        {["", "draft", "in_review", "published"].map((s) => (
          <button key={s || "all"} className={"btn btn-sm " + (status === s ? "btn-sun" : "btn-ghost")} onClick={() => setStatus(s)}>{s ? t(`status_${s}`) : t("all")}</button>
        ))}
      </div>
      {lerr && <p className="error">{lerr}</p>}
      {!items && !lerr && <Spinner />}
      {items && items.length === 0 && <p className="muted">{t("empty")}</p>}
      {items && items.length > 0 && (
        <table className="table"><tbody>
          {items.map((p) => (
            <tr key={p.id}>
              <td><Link to={`/plants/${p.id}`} className="sci">{p.scientific_name}</Link></td>
              <td><span className={`badge st-${p.status}`}>{t(`status_${p.status}`)}</span></td>
              <td className="muted small">{new Date(p.updated_at).toLocaleDateString()}</td>
            </tr>
          ))}
        </tbody></table>
      )}
    </>
  );
}
