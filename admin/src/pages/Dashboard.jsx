import { useEffect, useState } from "react";
import { api } from "../../../app/src/api.js";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Spinner } from "../../../app/src/ui.jsx";

const Stat = ({ label, value }) => (
  <div className="card stat"><div className="num">{value ?? "—"}</div><div className="muted small">{label}</div></div>
);

export default function Dashboard() {
  const { t, et } = useI18n();
  const [a, setA] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api("/admin/analytics").then(setA).catch((e) => setErr(et(e))); }, []); // eslint-disable-line
  if (err) return <p className="error">{err}</p>;
  if (!a) return <Spinner />;
  const ps = a.plants_by_status || {};
  return (
    <>
      <h2>{t("nav_dashboard")}</h2>
      <div className="grid">
        <Stat label={t("users_total")} value={a.users_total} />
        <Stat label={t("users_7d")} value={a.users_7d} />
        <Stat label={t("ident_total")} value={a.identifications_total} />
        <Stat label={t("ident_24h")} value={a.identifications_24h} />
        <Stat label={t("open_reports")} value={a.open_reports} />
      </div>
      <h3>{t("plants_by_status")}</h3>
      <div className="grid">
        {["draft", "in_review", "published"].map((s) => <Stat key={s} label={t(`status_${s}`)} value={ps[s] || 0} />)}
      </div>
    </>
  );
}
