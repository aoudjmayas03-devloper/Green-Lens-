import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";
import { Spinner } from "../ui.jsx";

function Gate({ children }) {
  const { user, ready } = useAuth();
  const { t } = useI18n();
  if (!ready) return <div className="page"><Spinner /></div>;
  if (!user) return <div className="page"><Link className="btn" to="/account">{t("login")}</Link></div>;
  return children;
}

export function Favorites() {
  const { t, et, lang } = useI18n();
  const [items, setItems] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api(`/favorites?lang=${lang}`).then(setItems).catch((e) => setErr(et(e))); }, [lang]); // eslint-disable-line
  return (
    <Gate>
      <div className="page">
        <h2>{t("fav_title")}</h2>
        {err && <p className="error">{err}</p>}
        {!items && !err && <Spinner />}
        {items && items.length === 0 && <p className="muted">{t("empty_list")}</p>}
        <ul className="list">
          {(items || []).map((f) => (
            <li key={f.plant_id}><Link className="card row-card" to={`/plants/${f.plant_id}`}>
              <span className="name">{f.name || f.scientific_name}</span><span className="sci muted small">{f.scientific_name}</span>
            </Link></li>
          ))}
        </ul>
      </div>
    </Gate>
  );
}

export function History() {
  const { t, et, lang } = useI18n();
  const [items, setItems] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api("/identifications").then(setItems).catch((e) => setErr(et(e))); }, []); // eslint-disable-line
  return (
    <Gate>
      <div className="page">
        <h2>{t("hist_title")}</h2>
        {err && <p className="error">{err}</p>}
        {!items && !err && <Spinner />}
        {items && items.length === 0 && <p className="muted">{t("empty_list")}</p>}
        <ul className="list">
          {(items || []).map((j) => {
            const top = j.candidates[0];
            return (
              <li key={j.job_id}><Link className="card row-card" to={`/result/${j.job_id}`}>
                <span className="name sci">{top ? top.scientific_name : t("res_no_candidates")}</span>
                <span className="muted small">{top ? `${Math.round(top.score * 100)}% · ` : ""}{new Date(j.created_at).toLocaleString(lang)}</span>
              </Link></li>
            );
          })}
        </ul>
      </div>
    </Gate>
  );
}
