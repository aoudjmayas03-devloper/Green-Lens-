import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api } from "./api.js";
import { useAuth } from "./auth.jsx";
import { useI18n } from "./i18n.jsx";
import { Spinner } from "./ui.jsx";

function ReportForm({ jobId, onDone }) {
  const { t, et, lang } = useI18n();
  const [kind, setKind] = useState("wrong_identification");
  const [name, setName] = useState("");
  const [note, setNote] = useState("");
  const [file, setFile] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(e) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      const fd = new FormData();
      fd.append("kind", kind);
      if (jobId) fd.append("job_id", jobId);
      if (name.trim()) fd.append("suggested_name", name.trim());
      if (note.trim()) fd.append("note", note.trim());
      if (file) fd.append("image", file);
      await api("/reports", { method: "POST", form: fd });
      onDone();
    } catch (e2) {
      setErr(et(e2));
      setBusy(false);
    }
  }
  return (
    <form className="card form" onSubmit={send}>
      <h3>{t("rep_title")}</h3>
      <select value={kind} onChange={(e) => setKind(e.target.value)}>
        <option value="wrong_identification">{t("rep_kind_wrong")}</option>
        <option value="suggest_name">{t("rep_kind_name")}</option>
        <option value="other">{t("rep_kind_other")}</option>
      </select>
      <input value={name} maxLength={200} onChange={(e) => setName(e.target.value)} placeholder={t("rep_name")} />
      <textarea value={note} maxLength={1000} rows={3} onChange={(e) => setNote(e.target.value)} placeholder={t("rep_note")} />
      <label className="small muted">{t("rep_image")}<input type="file" accept="image/*" onChange={(e) => setFile(e.target.files[0] || null)} /></label>
      {err && <p className="error" role="alert">{err}</p>}
      <button className="btn" disabled={busy}>{t("rep_send")}</button>
    </form>
  );
}

export default function Result() {
  const { id } = useParams();
  const { state } = useLocation();
  const nav = useNavigate();
  const { t, et } = useI18n();
  const { user } = useAuth();
  const [data, setData] = useState(state || null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [reporting, setReporting] = useState(false);

  useEffect(() => {
    if (data) return;
    if (id) api(`/identifications/${id}`).then(setData).catch((e) => setErr(et(e)));
    else nav("/scan", { replace: true });
  }, []); // eslint-disable-line

  const researchLabels = lang === "ar"\n    ? { title: "تحقق من المصادر العلمية", accepted: "الاسم المقبول", family: "الفصيلة", rank: "الرتبة", algeria: "سجلات الرصد في الجزائر", unavailable: "تعذر جلب البيانات الآن؛ يمكنك فتح المصادر للبحث." }\n    : lang === "fr"\n      ? { title: "Vérification des sources botaniques", accepted: "Nom accepté", family: "Famille", rank: "Rang", algeria: "Observations enregistrées en Algérie", unavailable: "Données momentanément indisponibles ; consultez les sources." }\n      : { title: "Botanical source check", accepted: "Accepted name", family: "Family", rank: "Rank", algeria: "Recorded occurrences in Algeria", unavailable: "Data temporarily unavailable; open the sources to search." };\n\n  async function deleteImages() {
    try {
      await api(`/identifications/${data.job_id}/images`, { method: "DELETE" });
      setData({ ...data, images_kept: false });
      setMsg(t("res_images_deleted"));
    } catch (e) {
      setErr(et(e));
    }
  }

  if (err) return <div className="page"><p className="error">{err}</p></div>;
  if (!data) return <div className="page"><Spinner /></div>;

  return (
    <div className="page">
      <h2>{t("res_title")}</h2>
      {!data.certain && <p className="banner">{t("res_uncertain")}</p>}
      {data.candidates.length === 0 && <p className="muted">{t("res_no_candidates")}</p>}
      <ol className="cands">
        {data.candidates.map((c, i) => (
          <li key={c.scientific_name} className={"card cand" + (i === 0 ? " top" : "")}>
            <div className="cand-head">
              <strong className="sci">{c.scientific_name}</strong>
              <span className={`badge lvl-${c.level}`}>{t(`level_${c.level}`)}</span>
            </div>
            {c.family && <div className="muted small">{c.family}</div>}
            <div className="bar" role="img" aria-label={`${t("res_confidence")} ${Math.round(c.score * 100)}%`}>
              <span style={{ width: `${Math.max(2, Math.round(c.score * 100))}%` }} />
            </div>
            {c.research && (\n              <section className="research card" aria-label={researchLabels.title}>\n                <strong>{researchLabels.title}</strong>\n                {c.research.matched ? (\n                  <div className="small">\n                    {c.research.accepted_name && <p>{researchLabels.accepted}: <em>{c.research.accepted_name}</em></p>}\n                    {c.research.family && <p>{researchLabels.family}: {c.research.family}</p>}\n                    {c.research.rank && <p>{researchLabels.rank}: {c.research.rank}</p>}\n                    {c.research.algeria_occurrences !== null && c.research.algeria_occurrences !== undefined && <p>{researchLabels.algeria}: {c.research.algeria_occurrences}</p>}\n                  </div>\n                ) : <p className="muted small">{researchLabels.unavailable}</p>}\n                <div className="row">\n                  {(c.research.sources || []).map((source) => (\n                    <a key={source.name} href={source.url} target="_blank" rel="noreferrer">{source.name}</a>\n                  ))}\n                </div>\n              </section>\n            )}\n            <div className="cand-foot">
              <span className="muted small">{t("res_confidence")}: {Math.round(c.score * 100)}%</span>
              {c.in_database && c.plant_id
                ? <Link className="btn btn-sm" to={`/plants/${c.plant_id}`}>{t("res_view_card")}</Link>
                : <span className="muted small">{t("res_not_in_db")}</span>}
            </div>
          </li>
        ))}
      </ol>
      <p className="note">{t("res_disclaimer")}</p>
      {msg && <p className="ok">{msg}</p>}
      {user && data.images_kept && <button className="btn btn-ghost" onClick={deleteImages}>{t("res_delete_images")}</button>}
      {reporting
        ? <ReportForm jobId={data.job_id} onDone={() => { setReporting(false); setMsg(t("rep_sent")); }} />
        : <button className="btn btn-ghost" onClick={() => setReporting(true)}>{t("res_report")}</button>}
    </div>
  );
}
