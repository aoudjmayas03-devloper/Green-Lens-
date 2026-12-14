import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useI18n } from "./i18n.jsx";

export function Msg({ err, ok }) {
  const { t } = useI18n();
  return <>{err && <p className="error" role="alert">{err}</p>}{ok && <p className="ok" role="status">{t(ok)}</p>}</>;
}

export function useRun() {
  const { et, t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [ok, setOk] = useState("");
  async function run(operation, successKey = "") {
    setBusy(true); setErr(""); setOk("");
    try { const result = await operation(); if (successKey) setOk(t(successKey)); return result; }
    catch (error) { setErr(et(error)); return null; }
    finally { setBusy(false); }
  }
  return { run, busy, err, ok };
}

export function Logo({ size = 28 }) {
  // Œil (lentille) dont l'iris contient une feuille.
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <path d="M3 32C13 14 24 10 32 10s19 4 29 22C51 50 40 54 32 54S13 50 3 32z" fill="none" stroke="var(--lichen)" strokeWidth="3" strokeLinejoin="round" />
      <circle cx="32" cy="32" r="15" fill="none" stroke="var(--lichen)" strokeWidth="1.8" opacity=".6" />
      <g transform="rotate(-45 32 32)">
        <path d="M21 32Q32 21 43 32Q32 43 21 32z" fill="var(--lichen)" />
        <path d="M21 32L14.5 32" stroke="var(--lichen)" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M21 32L39 32" stroke="var(--bg)" strokeWidth="1.5" strokeLinecap="round" />
      </g>
    </svg>
  );
}

const ICONS = {
  home: "M4 11l8-7 8 7v9a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z",
  book: "M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM8 20a3 3 0 0 1-3-3",
  map: "M9 4l-5 2v14l5-2 6 2 5-2V4l-5 2zM9 4v14M15 6v14",
  user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
};
export function Icon({ name, size = 22 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  );
}

export function Spinner() {
  return <div className="spinner" role="status" aria-label="loading" />;
}

// Carte Leaflet. Les libellés sont insérés comme nœuds texte (pas de HTML) pour éviter toute injection.
export function MapView({ points, onPick, height = 320 }) {
  const el = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);

  useEffect(() => {
    const m = L.map(el.current).setView([20, 0], 2);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: "© OpenStreetMap contributors",
    }).addTo(m);
    layer.current = L.layerGroup().addTo(m);
    map.current = m;
    return () => m.remove();
  }, []);

  useEffect(() => {
    const g = layer.current;
    if (!g) return;
    g.clearLayers();
    const pts = [];
    (points || []).forEach((f) => {
      const [lon, lat] = f.geometry.coordinates;
      const p = f.properties || {};
      const isGbif = p.source === "GBIF";
      const marker = L.circleMarker([lat, lon], {
        radius: isGbif ? 6 : 8,
        color: isGbif ? "#93c5fd" : "#a6e8a0",
        weight: 2,
        fillColor: isGbif ? "#2563eb" : "#3fae63",
        fillOpacity: 0.85,
      }).addTo(g);
      const tip = document.createElement("span");
      tip.textContent = [
        p.name,
        p.scientific_name,
        p.region,
        p.year,
        isGbif ? "GBIF" : "GreenLens DZ",
      ].filter(Boolean).join(" — ");
      marker.bindTooltip(tip);
      if (onPick) marker.on("click", () => onPick(p));
      pts.push([lat, lon]);
    });
    if (pts.length > 1) map.current.fitBounds(pts, { padding: [30, 30], maxZoom: 9 });
    else if (pts.length === 1) map.current.setView(pts[0], 8);
  }, [points, onPick]);

  return <div ref={el} className="map" style={{ height }} />;
}
