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
  const [counts, setCounts] = useState({ local: 0, gbif: 0 });
  const [err, setErr] = useState("");
  const [gbifWarning, setGbifWarning] = useState(false);
  const onPick = useCallback((p) => p.plant_id && nav(`/plants/${p.plant_id}`), [nav]);

  useEffect(() => {
    const timer = setTimeout(
      () => setParams(search.trim() ? { q: search.trim() } : {}, { replace: true }),
      500,
    );
    return () => clearTimeout(timer);
  }, [search, setParams]);

  useEffect(() => { setSearch(query); }, [query]);

  useEffect(() => {
    let active = true;
    setPts(null);
    setErr("");
    setGbifWarning(false);

    async function loadPoints() {
      try {
        const local = await api(`/map/points?lang=${lang}&q=${encodeURIComponent(query)}`);
        let globalFeatures = [];
        let warning = false;

        if (query.trim().length >= 3) {
          try {
            const global = await api(`/map/gbif?name=${encodeURIComponent(query.trim())}`);
            globalFeatures = global.features || [];
          } catch {
            warning = true;
          }
        }

        if (active) {
          const localFeatures = local.features || [];
          setPts([...localFeatures, ...globalFeatures]);
          setCounts({ local: localFeatures.length, gbif: globalFeatures.length });
          setGbifWarning(warning);
        }
      } catch (e) {
        if (active) setErr(et(e));
      }
    }

    loadPoints();
    return () => { active = false; };
  }, [lang, query]); // eslint-disable-line

  return (
    <div className="page">
      <h2>{t("map_title")}</h2>
      <p className="muted small">{t("map_intro")}</p>
      <input
        className="search"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder={t("map_search")}
        aria-label={t("map_search")}
      />
      {err && <p className="error">{err}</p>}
      {!pts && !err && <Spinner />}
      {pts && (
        <>
          <MapView
            points={pts}
            onPick={onPick}
            height={Math.max(360, Math.round(window.innerHeight * 0.62))}
          />
          <p className="muted small">
            <span>{counts.local} · {t("map_local_note")}</span>
            {"  |  "}
            <span>{counts.gbif} · {t("map_gbif_note")}</span>
          </p>
          {gbifWarning && <p className="muted small">{t("map_gbif_warning")}</p>}
          <p className="note">{t("map_data_notice")}</p>
          {pts.length === 0 && <p className="muted">{t("map_empty")}</p>}
        </>
      )}
    </div>
  );
}
