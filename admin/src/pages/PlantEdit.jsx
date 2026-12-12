import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../../app/src/api.js";
import { useAuth } from "../../../app/src/auth.jsx";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Msg, Spinner, useRun } from "../../../app/src/ui.jsx";

const HABITS = ["tree", "shrub", "herb", "grass", "climber", "succulent", "aquatic", "other"];
const ORIGINS = ["unknown", "native", "endemic", "introduced", "naturalized", "cultivated"];
const nul = (s) => (s && String(s).trim() ? String(s).trim() : null);
const num = (s) => (s === "" || s == null ? null : Number(s));

function Basic({ p, reload }) {
  const { t } = useI18n();
  const { can } = useAuth();
  const { run, busy, err, ok } = useRun();
  const [f, setF] = useState({
    family: p.family || "", habit: p.habit, origin_status: p.origin_status,
    habitat: p.habitat || "", flowering_months: p.flowering_months || [],
  });
  const toggle = (m) => setF((x) => ({ ...x, flowering_months: x.flowering_months.includes(m) ? x.flowering_months.filter((v) => v !== m) : [...x.flowering_months, m].sort((a, b) => a - b) }));
  async function save(e) {
    e.preventDefault();
    const body = { family: nul(f.family), habit: f.habit, origin_status: f.origin_status, habitat: nul(f.habitat), flowering_months: f.flowering_months.length ? f.flowering_months : null };
    if (await run(() => api(`/admin/plants/${p.id}`, { method: "PATCH", json: body }), "saved")) reload();
  }
  return (
    <form className="card form" onSubmit={save}>
      <input value={f.family} onChange={(e) => setF({ ...f, family: e.target.value })} placeholder={t("family")} aria-label={t("family")} disabled={!can("write")} />
      <select value={f.habit} onChange={(e) => setF({ ...f, habit: e.target.value })} aria-label={t("habit")} disabled={!can("write")}>{HABITS.map((h) => <option key={h} value={h}>{t(`habit_${h}`)}</option>)}</select>
      <select value={f.origin_status} onChange={(e) => setF({ ...f, origin_status: e.target.value })} aria-label={t("origin")} disabled={!can("write")}>{ORIGINS.map((o) => <option key={o} value={o}>{t(`origin_${o}`)}</option>)}</select>
      <textarea rows={3} value={f.habitat} onChange={(e) => setF({ ...f, habitat: e.target.value })} placeholder={t("habitat")} aria-label={t("habitat")} disabled={!can("write")} />
      <fieldset className="months"><legend className="small muted">{t("flowering")}</legend>
        {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
          <label key={m}><input type="checkbox" checked={f.flowering_months.includes(m)} onChange={() => toggle(m)} disabled={!can("write")} />{m}</label>
        ))}
      </fieldset>
      <Msg err={err} ok={ok} />
      {can("write") && <button className="btn" disabled={busy}>{t("save")}</button>}
    </form>
  );
}

function Translations({ p, sources, reload }) {
  const { t } = useI18n();
  const { can } = useAuth();
  const { run, busy, err } = useRun();
  const empty = { lang: "ar", name: "", description: "", region: "", is_primary: true, source_id: "" };
  const [f, setF] = useState(empty);
  async function add(e) {
    e.preventDefault();
    const body = { lang: f.lang, name: f.name.trim(), description: nul(f.description), region: nul(f.region), is_primary: f.is_primary, source_id: f.source_id || null };
    if (await run(() => api(`/admin/plants/${p.id}/translations`, { method: "POST", json: body }))) { setF(empty); reload(); }
  }
  return (
    <section>
      <h3>{t("translations")}</h3>
      <table className="table"><tbody>
        {p.translations.map((tr) => (
          <tr key={tr.id}>
            <td><strong>{tr.lang.toUpperCase()}</strong></td>
            <td>{tr.name}{tr.is_primary ? " ★" : ""}{tr.region ? ` (${tr.region})` : ""}</td>
            <td>{can("write") && <button className="link-danger" onClick={async () => { if (await run(() => api(`/admin/translations/${tr.id}`, { method: "DELETE" }))) reload(); }}>{t("delete")}</button>}</td>
          </tr>
        ))}
      </tbody></table>
      {can("write") && (
        <form className="card form inline" onSubmit={add}>
          <select value={f.lang} onChange={(e) => setF({ ...f, lang: e.target.value })} aria-label={t("lang")}>
            {["ar", "fr", "en", "ber"].map((l) => <option key={l} value={l}>{l.toUpperCase()}</option>)}
          </select>
          <input required value={f.name} maxLength={200} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder={t("name")} aria-label={t("name")} />
          <input value={f.region} onChange={(e) => setF({ ...f, region: e.target.value })} placeholder={t("region")} aria-label={t("region")} required={f.lang === "ber"} />
          <select value={f.source_id} onChange={(e) => setF({ ...f, source_id: e.target.value })} aria-label={t("source")} required={f.lang === "ber"}>
            <option value="">{t("source")}</option>
            {sources.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
          </select>
          <textarea rows={2} value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} placeholder={t("description")} aria-label={t("description")} />
          <label className="small"><input type="checkbox" checked={f.is_primary} onChange={(e) => setF({ ...f, is_primary: e.target.checked })} />{t("primary")}</label>
          <Msg err={err} />
          <button className="btn" disabled={busy}>{t("add")}</button>
        </form>
      )}
    </section>
  );
}

function LinkedSources({ p, sources, reload }) {
  const { t } = useI18n();
  const { can } = useAuth();
  const { run, busy, err } = useRun();
  const [sid, setSid] = useState("");
  const [info, setInfo] = useState("general");
  const linked = new Set(p.sources.map((s) => s.source_id));
  return (
    <section>
      <h3>{t("sources")}</h3>
      <table className="table"><tbody>
        {p.sources.map((s) => (
          <tr key={s.source_id + s.info_type}>
            <td>{s.title}<div className="muted small">{s.license || "—"} · {s.info_type}</div></td>
            <td><span className={`badge ${s.verified ? "verified" : ""}`}>{s.verified ? t("verified") : t("unverified")}</span></td>
            <td>{can("write") && <button className="link-danger" onClick={async () => { if (await run(() => api(`/admin/plants/${p.id}/sources/${s.source_id}`, { method: "DELETE" }))) reload(); }}>{t("unlink")}</button>}</td>
          </tr>
        ))}
      </tbody></table>
      {can("write") && (
        <form className="card form inline" onSubmit={async (e) => { e.preventDefault(); if (await run(() => api(`/admin/plants/${p.id}/sources`, { method: "POST", json: { source_id: sid, info_type: info } }))) { setSid(""); reload(); } }}>
          <select required value={sid} onChange={(e) => setSid(e.target.value)} aria-label={t("source")}>
            <option value="">{t("link_source")}</option>
            {sources.filter((s) => !linked.has(s.id)).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
          </select>
          <input value={info} maxLength={50} onChange={(e) => setInfo(e.target.value)} placeholder={t("info_type")} aria-label={t("info_type")} />
          <Msg err={err} />
          <button className="btn" disabled={busy}>{t("add")}</button>
        </form>
      )}
    </section>
  );
}

function Images({ p, reload }) {
  const { t } = useI18n();
  const { can } = useAuth();
  const { run, busy, err } = useRun();
  const empty = { url: "", rights_holder: "", license: "", attribution: "" };
  const [f, setF] = useState(empty);
  return (
    <section>
      <h3>{t("images")}</h3>
      <table className="table"><tbody>
        {p.images.map((im) => (
          <tr key={im.id}>
            <td className="small" style={{ overflowWrap: "anywhere" }}>{im.url}<div className="muted">{im.rights_holder} · {im.license} · {im.attribution}</div></td>
            <td><span className={`badge ${im.status === "approved" ? "verified" : ""}`}>{t(im.status === "approved" ? "approved" : "pending")}</span></td>
            <td>
              {can("review") && im.status !== "approved" && <button className="link-ok" onClick={async () => { if (await run(() => api(`/admin/images/${im.id}/approve`, { method: "POST" }))) reload(); }}>{t("approve")}</button>}
              {can("write") && <button className="link-danger" onClick={async () => { if (await run(() => api(`/admin/images/${im.id}`, { method: "DELETE" }))) reload(); }}>{t("delete")}</button>}
            </td>
          </tr>
        ))}
      </tbody></table>
      {can("write") && (
        <form className="card form inline" onSubmit={async (e) => { e.preventDefault(); if (await run(() => api(`/admin/plants/${p.id}/images`, { method: "POST", json: f }))) { setF(empty); reload(); } }}>
          <input required pattern="https://.+" value={f.url} onChange={(e) => setF({ ...f, url: e.target.value })} placeholder={t("url")} aria-label={t("url")} dir="ltr" />
          <input required value={f.rights_holder} onChange={(e) => setF({ ...f, rights_holder: e.target.value })} placeholder={t("rights_holder")} aria-label={t("rights_holder")} />
          <input required value={f.license} onChange={(e) => setF({ ...f, license: e.target.value })} placeholder={t("license")} aria-label={t("license")} />
          <input required value={f.attribution} onChange={(e) => setF({ ...f, attribution: e.target.value })} placeholder={t("attribution")} aria-label={t("attribution")} />
          <Msg err={err} />
          <button className="btn" disabled={busy}>{t("add")}</button>
        </form>
      )}
    </section>
  );
}

function Distribution({ p, reload }) {
  const { t } = useI18n();
  const { can } = useAuth();
  const { run, busy, err } = useRun();
  const empty = { region: "", latitude: "", longitude: "", precision_m: "", record_year: "" };
  const [f, setF] = useState(empty);
  async function add(e) {
    e.preventDefault();
    const body = { region: f.region.trim(), latitude: num(f.latitude), longitude: num(f.longitude), precision_m: num(f.precision_m), record_year: num(f.record_year) };
    if (await run(() => api(`/admin/plants/${p.id}/distribution`, { method: "POST", json: body }))) { setF(empty); reload(); }
  }
  return (
    <section>
      <h3>{t("distribution")}</h3>
      <table className="table"><tbody>
        {p.distribution.map((d) => (
          <tr key={d.id}>
            <td>{d.region}</td>
            <td className="small muted" dir="ltr">{d.latitude != null ? `${d.latitude}, ${d.longitude}` : "—"}</td>
            <td>{can("write") && <button className="link-danger" onClick={async () => { if (await run(() => api(`/admin/distribution/${d.id}`, { method: "DELETE" }))) reload(); }}>{t("delete")}</button>}</td>
          </tr>
        ))}
      </tbody></table>
      {can("write") && (
        <form className="card form inline" onSubmit={add}>
          <input required value={f.region} onChange={(e) => setF({ ...f, region: e.target.value })} placeholder={t("region")} aria-label={t("region")} />
          <input type="number" step="any" min="-90" max="90" value={f.latitude} onChange={(e) => setF({ ...f, latitude: e.target.value })} placeholder={t("latitude")} aria-label={t("latitude")} required={f.longitude !== ""} />
          <input type="number" step="any" min="-180" max="180" value={f.longitude} onChange={(e) => setF({ ...f, longitude: e.target.value })} placeholder={t("longitude")} aria-label={t("longitude")} required={f.latitude !== ""} />
          <input type="number" min="0" value={f.precision_m} onChange={(e) => setF({ ...f, precision_m: e.target.value })} placeholder={t("precision")} aria-label={t("precision")} />
          <input type="number" min="1500" max="2100" value={f.record_year} onChange={(e) => setF({ ...f, record_year: e.target.value })} placeholder={t("year")} aria-label={t("year")} />
          <Msg err={err} />
          <button className="btn" disabled={busy}>{t("add")}</button>
        </form>
      )}
    </section>
  );
}

function Workflow({ p, reload }) {
  const { t } = useI18n();
  const { can } = useAuth();
  const { run, busy, err } = useRun();
  const act = async (path) => { await run(() => api(`/admin/plants/${p.id}/${path}`, { method: "POST" })); reload(); };
  return (
    <section className="card">
      <h3>{t("workflow")}</h3>
      <p><span className={`badge st-${p.status}`}>{t(`status_${p.status}`)}</span></p>
      {p.status !== "published" && (p.publish_blockers.length
        ? <><p className="small muted">{t("blockers")}</p><ul className="blockers">{p.publish_blockers.map((b) => <li key={b}>{t(`b_${b}`)}</li>)}</ul></>
        : <p className="ok small">{t("ready")}</p>)}
      <Msg err={err} />
      <div className="row">
        {p.status === "draft" && can("write") && <button className="btn" disabled={busy} onClick={() => act("submit")}>{t("submit_review")}</button>}
        {p.status !== "published" && can("review") && <button className="btn btn-sun" disabled={busy} onClick={() => act("publish")}>{t("publish")}</button>}
        {p.status === "published" && can("review") && <button className="btn btn-ghost" disabled={busy} onClick={() => act("unpublish")}>{t("unpublish")}</button>}
      </div>
    </section>
  );
}

export default function PlantEdit() {
  const { id } = useParams();
  const { t, et } = useI18n();
  const [p, setP] = useState(null);
  const [sources, setSources] = useState([]);
  const [err, setErr] = useState("");
  const reload = useCallback(() => {
    api(`/admin/plants/${id}`).then(setP).catch((e) => setErr(et(e)));
    api("/admin/sources").then(setSources).catch(() => {});
  }, [id]); // eslint-disable-line
  useEffect(() => { reload(); }, [reload]);

  if (err) return <p className="error">{err}</p>;
  if (!p) return <Spinner />;
  return (
    <>
      <p><Link to="/plants" className="muted-link">← {t("nav_plants")}</Link></p>
      <h2 className="sci">{p.scientific_name}</h2>
      <Workflow p={p} reload={reload} />
      <Basic key={p.status + (p.family || "")} p={p} reload={reload} />
      <Translations p={p} sources={sources} reload={reload} />
      <LinkedSources p={p} sources={sources} reload={reload} />
      <Images p={p} reload={reload} />
      <Distribution p={p} reload={reload} />
    </>
  );
}
