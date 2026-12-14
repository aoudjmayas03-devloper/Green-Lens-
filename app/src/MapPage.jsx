import { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api } from "./api.js";
import { useI18n } from "./i18n.jsx";
import { MapView, Spinner } from "./ui.jsx";

export default function MapPage() {
  const { t, et, lang } = useI18n();
  const nav = useNavigate();
  const [params, setParams] = useSearchParams();
  const query = params.get("q") || "";
  const [search, setSearch] = useState(query);
  const [pts, setPts] = useState(null);
  const [err, setErr] = useState("");
  const onPick = useCallback((p) => p.plant_id && nav(`/plants/${p.plant_id}`), [nav]);

  useEffect(() => {
    const timer = setTimeout(() => setParams(search.trim() ? { q: search.trim() } : {}, { replace: true }), 300);
    return () => clearTimeout(timer);
  }, [search, setParams]);
  useEffect(() => { setSearch(query); }, [query]);
  useEffect(() => {
    setPts(null);
    setErr("");
    api(`/map/points?lang=${lang}&q=${encodeURIComponent(query)}`)
      .then((r) => setPts(r.features || []))
      .catch((e) => setErr(et(e)));
  }, [lang, query]); // eslint-disable-line

  return (
    <div className="page">
      <h2>{t("map_title")}</h2>
      <p className="muted small">{t("map_intro")}</p>
      <input className="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("map_search")} aria-label={t("map_search")} />
      {err && <p className="error">{err}</p>}
      {!pts && !err && <Spinner />}
      {pts && <MapView points={pts} onPick={onPick} height={Math.max(360, Math.round(window.innerHeight * 0.62))} />}
      {pts && pts.length === 0 && <p className="muted">{t("map_empty")}</p>}
      {pts && pts.length > 0 && <p className="muted small">{pts.length} · {t("map_points_note")}</p>}
    </div>
  );
}
