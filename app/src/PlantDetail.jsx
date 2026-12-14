import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api.js";
import { useAuth } from "./auth.jsx";
import { useI18n } from "./i18n.jsx";
import { MapView, Spinner } from "./ui.jsx";

export default function PlantDetail() {
  const { id } = useParams();
  const { t, et, lang } = useI18n();
  const { user } = useAuth();
  const [p, setP] = useState(null);
  const [dist, setDist] = useState(null);
  const [gbifPoints, setGbifPoints] = useState([]);
  const [fav, setFav] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    api(`/plants/${id}`).then(setP).catch((e) => setErr(et(e)));
    api(`/plants/${id}/distribution`).then(setDist).catch(() => {});
  }, [id]); // eslint-disable-line

  useEffect(() => {
    const name = p?.scientific_name;
    if (!name || name.length < 3) return;
    let active = true;
    api(`/map/gbif?name=${encodeURIComponent(name)}&limit=200`)
      .then((data) => { if (active) setGbifPoints(data.features || []); })
      .catch(() => { if (active) setGbifPoints([]); });
    return () => { active = false; };
  }, [p?.scientific_name]);
  useEffect(() => {
    if (!user) { setFav(false); return; }
    api(`/favorites?lang=${lang}`).then((l) => setFav(l.some((f) => f.plant_id === id))).catch(() => {});
  }, [user, id, lang]);

  async function toggleFav() {
    try {
      await api(`/favorites/${id}`, { method: fav ? "DELETE" : "PUT" });
      setFav(!fav);
    } catch (e) { setErr(et(e)); }
  }

  if (err) return <div className="page"><p className="error">{err}</p></div>;
  if (!p) return <div className="page"><Spinner /></div>;

  const names = ["ar", "fr", "en", "ber"].map((l) => [l, p.names.filter((n) => n.lang === l)]).filter(([, a]) => a.length);
  const mainName = (p.names.find((n) => n.lang === lang && n.is_primary) || p.names.find((n) => n.lang === lang) || p.names[0])?.name;
  const months = (p.flowering_months || []).map((m) => new Intl.DateTimeFormat(lang, { month: "long" }).format(new Date(2024, m - 1, 1))).join("، ");
  const points = [
    ...(dist ? dist.features.map((f) => ({ ...f, properties: { ...f.properties, scientific_name: p.scientific_name, source: "GreenLens DZ" } })) : []),
    ...gbifPoints,
  ];

  return (
    <div className="page">
      <h2>{mainName || p.scientific_name}</h2>
      <p className="sci muted">{p.scientific_name}</p>
      <p className="badge verified">{t("pl_verified")}{p.verification.reviewed_at ? ` · ${new Date(p.verification.reviewed_at).toLocaleDateString(lang)}` : ""}</p>
      {user
        ? <button className="btn btn-ghost" onClick={toggleFav}>{fav ? t("fav_remove") : t("fav_add")}</button>
        : <p className="muted small"><Link to="/account">{t("pl_login_fav")}</Link></p>}

      {p.images.length > 0 && (
        <section>
          <h3>{t("pl_images")}</h3>
          <div className="gallery">
            {p.images.map((im) => (
              <figure key={im.url}>
                <img src={im.url} alt={p.scientific_name} loading="lazy" referrerPolicy="no-referrer" />
                <figcaption className="small muted">{im.attribution} · {im.license}</figcaption>
              </figure>
            ))}
          </div>
        </section>
      )}

      <section className="card facts">
        <dl>
          {p.family && <><dt>{t("pl_family")}</dt><dd>{p.family}</dd></>}
          <dt>{t("pl_habit")}</dt><dd>{t(`habit_${p.habit}`)}</dd>
          <dt>{t("pl_origin")}</dt><dd>{t(`origin_${p.origin_status}`)}</dd>
          {p.habitat && <><dt>{t("pl_habitat")}</dt><dd>{p.habitat}</dd></>}
          {months && <><dt>{t("pl_flowering")}</dt><dd>{months}</dd></>}
        </dl>
      </section>

      <section>
        <h3>{t("pl_names")}</h3>
        {names.map(([l, arr]) => (
          <div key={l} className="namerow">
            <strong>{l.toUpperCase()}</strong>
            <span>{arr.map((n) => n.name + (n.region ? ` (${n.region})` : "")).join("، ")}</span>
          </div>
        ))}
        {p.names.filter((n) => n.description).map((n) => <p key={n.lang + n.name}>{n.description}</p>)}
      </section>

      {points.length > 0 && (
        <section>
          <h3>{t("pl_map")}</h3>
          <MapView points={points} height={260} />
          <p className="muted small">{t("pl_map_local")}: {points.filter((point) => point.properties?.source === "GreenLens DZ").length} · {t("pl_map_global")}: {points.filter((point) => point.properties?.source === "GBIF").length}</p>
          <p className="muted small">{t("pl_map_note")}</p>
        </section>
      )}
      {dist && dist.regions.length > 0 && <p className="muted small">{dist.regions.join("، ")}</p>}

      <section>
        <h3>{t("pl_sources")}</h3>
        <ul className="sources">
          {p.sources.map((s, i) => (
            <li key={i} className="small">
              <strong>{s.title}</strong>{s.publisher ? ` — ${s.publisher}` : ""}
              <div className="muted">{t("pl_license")}: {s.license}{s.attribution ? ` · ${s.attribution}` : ""}</div>
              {/^https?:\/\//.test(s.url) && <a href={s.url} target="_blank" rel="noopener noreferrer">{s.url}</a>}
            </li>
          ))}
        </ul>
      </section>
      <p className="note">{t("pl_disclaimer")}</p>
    </div>
  );
}
