import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api } from "./api.js";
import { useAuth } from "./auth.jsx";
import { useI18n } from "./i18n.jsx";
import { MapView, Spinner } from "./ui.jsx";

function FeedbackForm({ jobId, onDone }) {
  const { t, et } = useI18n();
  const [kind, setKind] = useState("wrong_identification");
  const [name, setName] = useState("");
  const [note, setNote] = useState("");
  const [file, setFile] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(e) {
    e.preventDefault();
    setBusy(true); setErr("");
    try {
      const fd = new FormData();
      fd.append("kind", kind);
      if (jobId) fd.append("job_id", jobId);
      if (name.trim()) fd.append("suggested_name", name.trim());
      if (note.trim()) fd.append("note", note.trim());
      if (file) fd.append("image", file);
      await api("/reports", { method: "POST", form: fd });
      onDone();
    } catch (error) { setErr(et(error)); setBusy(false); }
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
      <label className="small muted">{t("rep_image")}<input type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] || null)} /></label>
      {err && <p className="error" role="alert">{err}</p>}
      <button className="btn" disabled={busy}>{busy ? t("analyzing") : t("rep_send")}</button>
    </form>
  );
}

export default function Result() {
  const { id } = useParams();
  const { state } = useLocation();
  const nav = useNavigate();
  const { t, et, lang } = useI18n();
  const { user } = useAuth();
  const [data, setData] = useState(state || null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [reportData, setReportData] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [mapPoints, setMapPoints] = useState([]);
  const [mapLoading, setMapLoading] = useState(false);
  const [mapAvailable, setMapAvailable] = useState(false);

  useEffect(() => {
    if (data) return;
    if (id) api(`/identifications/${id}`).then(setData).catch((e) => setErr(et(e)));
    else nav("/scan", { replace: true });
  }, []); // eslint-disable-line

  const candidate = data?.certain ? data?.candidates?.[0] : null;
  const mapScientificName = candidate?.scientific_name || "";

  useEffect(() => {
    let active = true;
    if (mapScientificName.length < 3) {
      setMapPoints([]); setMapAvailable(false);
      return () => { active = false; };
    }
    setMapLoading(true); setMapAvailable(false);
    Promise.allSettled([
      api(`/map/points?lang=${lang}&q=${encodeURIComponent(mapScientificName)}`),
      api(`/map/gbif?name=${encodeURIComponent(mapScientificName)}&limit=200`),
    ]).then((results) => {
      if (!active) return;
      const local = results[0].status === "fulfilled" ? (results[0].value.features || []) : [];
      const global = results[1].status === "fulfilled" ? (results[1].value.features || []) : [];
      setMapPoints([
        ...local.map((feature) => ({ ...feature, properties: { ...feature.properties, source: "GreenLens DZ" } })),
        ...global,
      ]);
      setMapAvailable(results.some((result) => result.status === "fulfilled"));
    }).finally(() => { if (active) setMapLoading(false); });
    return () => { active = false; };
  }, [mapScientificName, lang]);

  async function openReport() {
    setReportOpen((open) => !open);
    if (reportData || !candidate?.plant_id) return;
    setReportLoading(true);
    try { setReportData(await api(`/plants/${candidate.plant_id}`)); }
    catch (error) { setErr(et(error)); }
    finally { setReportLoading(false); }
  }

  async function deleteImages() {
    try {
      await api(`/identifications/${data.job_id}/images`, { method: "DELETE" });
      setData({ ...data, images_kept: false });
      setMsg(t("res_images_deleted"));
    } catch (error) { setErr(et(error)); }
  }

  if (err) return <div className="page"><p className="error">{err}</p></div>;
  if (!data) return <div className="page"><Spinner /></div>;

  const research = candidate?.research;
  const mapLabels = {
    title: t("res_map_title"), loading: t("res_map_loading"), empty: t("res_map_empty"),
    note: t("res_map_note"), local: t("res_map_local"), global: t("res_map_global"),
  };
  const noMatch = !candidate;
  return (
    <div className="page">
      <h2>{t("res_title")}</h2>
      {noMatch ? (
        <section className="card result-empty" role="status">
          <h3>{t("res_no_match_title")}</h3>
          <p>{t("res_no_match_message")}</p>
          <Link className="btn btn-sun" to="/scan">{t("res_try_again")}</Link>
        </section>
      ) : (
        <>
          <section className="card cand top">
            <h3 className="sci">{candidate.scientific_name}</h3>
            {candidate.family && <p className="muted small">{candidate.family}</p>}
            {candidate.in_database && candidate.plant_id
              ? <Link className="btn btn-sm" to={`/plants/${candidate.plant_id}`}>{t("res_view_card")}</Link>
              : <p className="muted small">{t("res_not_in_db")}</p>}
          </section>
          {research && (
            <section className="card research">
              <h3>{t("res_verified_info")}</h3>
              {research.matched ? (
                <dl>
                  {research.accepted_name && <><dt>{t("res_accepted_name")}</dt><dd><em>{research.accepted_name}</em></dd></>}
                  {research.family && <><dt>{t("pl_family")}</dt><dd>{research.family}</dd></>}
                  {research.rank && <><dt>{t("res_taxonomic_rank")}</dt><dd>{research.rank}</dd></>}
                  {research.algeria_occurrences != null && <><dt>{t("res_algeria_records")}</dt><dd>{research.algeria_occurrences}</dd></>}
                </dl>
              ) : <p className="muted small">{t("res_research_unavailable")}</p>}
              {(research.sources || []).length > 0 && <div className="row">
                {research.sources.map((source) => <a key={source.name} href={source.url} target="_blank" rel="noreferrer">{source.name}</a>)}
              </div>}
            </section>
          )}
          <button className="btn btn-sun wide" type="button" onClick={openReport} aria-expanded={reportOpen}>{t("res_report_button")}</button>
          {reportOpen && (
            <section className="card full-report">
              <h3>{t("res_report_title")}</h3>
              {reportLoading ? <Spinner /> : reportData ? (
                <>
                  <p><strong>{t("pl_title")}:</strong> <em>{reportData.scientific_name}</em></p>
                  {reportData.family && <p><strong>{t("pl_family")}:</strong> {reportData.family}</p>}
                  {reportData.habit && <p><strong>{t("pl_habit")}:</strong> {t(`habit_${reportData.habit}`)}</p>}
                  {reportData.origin_status && <p><strong>{t("pl_origin")}:</strong> {t(`origin_${reportData.origin_status}`)}</p>}
                  {reportData.habitat && <p><strong>{t("pl_habitat")}:</strong> {reportData.habitat}</p>}
                  {reportData.flowering_months?.length > 0 && <p><strong>{t("pl_flowering")}:</strong> {reportData.flowering_months.join(", ")}</p>}
                  <h4>{t("pl_names")}</h4>
                  {reportData.names?.map((item) => <p key={item.lang + item.name}><strong>{item.lang.toUpperCase()}:</strong> {item.name}{item.region ? ` — ${item.region}` : ""}{item.description ? ` · ${item.description}` : ""}</p>)}
                  <h4>{t("pl_sources")}</h4>
                  {reportData.sources?.length ? reportData.sources.map((source, index) => <p className="small" key={index}><strong>{source.title}</strong>{source.publisher ? ` — ${source.publisher}` : ""}{source.url ? <> · <a href={source.url} target="_blank" rel="noreferrer">{source.url}</a></> : ""}</p>) : <p className="muted small">{t("res_no_sources")}</p>}
                  <p className="muted small">{t("pl_disclaimer")}</p>
                </>
              ) : <p className="muted small">{t("res_report_partial")}</p>}
              {!candidate.plant_id && <p className="muted small">{t("res_report_partial")}</p>}
              {candidate.plant_id && <Link className="btn btn-sm" to={`/plants/${candidate.plant_id}`}>{t("res_open_full_card")}</Link>}
            </section>
          )}
          <section className="card" aria-label={mapLabels.title}>
            <h3>{mapLabels.title} · <em>{mapScientificName}</em></h3>
            {mapLoading && <p className="muted small">{mapLabels.loading}</p>}
            <MapView points={mapPoints} height={300} />
            {mapAvailable && <p className="muted small">
              {mapLabels.local}: {mapPoints.filter((point) => point.properties?.source === "GreenLens DZ").length}
              {" · "}{mapLabels.global}: {mapPoints.filter((point) => point.properties?.source === "GBIF").length}
            </p>}
            {!mapLoading && mapPoints.length === 0 && <p className="muted small">{mapLabels.empty}</p>}
            <p className="muted small">{mapLabels.note}</p>
          </section>
        </>
      )}
      <p className="note">{t("res_disclaimer")}</p>
      {msg && <p className="ok">{msg}</p>}
      {user && data.images_kept && <button className="btn btn-ghost" onClick={deleteImages}>{t("res_delete_images")}</button>}
      {feedbackOpen ? <FeedbackForm jobId={data.job_id} onDone={() => { setFeedbackOpen(false); setMsg(t("rep_sent")); }} />
        : <button className="btn btn-ghost wide" onClick={() => setFeedbackOpen(true)}>{t("res_feedback")}</button>}
    </div>
  );
}
