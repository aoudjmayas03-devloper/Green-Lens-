import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useI18n } from "../i18n.jsx";
import { Logo } from "../ui.jsx";

export default function Home() {
  const { t } = useI18n();
  const nav = useNavigate();
  const [q, setQ] = useState("");
  return (
    <div className="page">
      <section className="hero">
        <Logo size={52} />
        <h1>{t("home_title")}</h1>
        <p className="lead">{t("home_sub")}</p>
        <Link className="btn btn-sun" to="/scan">{t("home_cta")}</Link>
        <form className="searchrow" onSubmit={(e) => { e.preventDefault(); nav(`/plants?q=${encodeURIComponent(q)}`); }}>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("home_search")} aria-label={t("home_search")} />
        </form>
        <p className="note">{t("home_note")}</p>
        <Link className="muted-link" to="/credits">{t("credits_title")}</Link>
      </section>
    </div>
  );
}
