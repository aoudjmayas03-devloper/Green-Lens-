import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useI18n } from "../i18n.jsx";
import { MapView, Spinner } from "../ui.jsx";

export default function MapPage() {
  const { t, et, lang } = useI18n();
  const nav = useNavigate();
  const [pts, setPts] = useState(null);
  const [err, setErr] = useState("");
  const onPick = useCallback((p) => p.plant_id && nav(`/plants/${p.plant_id}`), [nav]);

  useEffect(() => {
    api(`/map/points?lang=${lang}`).then((r) => setPts(r.features)).catch((e) => setErr(et(e)));
  }, [lang]); // eslint-disable-line

  return (
    <div className="page">
      <h2>{t("map_title")}</h2>
      {err && <p className="error">{err}</p>}
      {!pts && !err && <Spinner />}
      {pts && <MapView points={pts} onPick={onPick} height={Math.round(window.innerHeight * 0.6)} />}
      {pts && pts.length === 0 && <p className="muted">{t("map_empty")}</p>}
    </div>
  );
}
