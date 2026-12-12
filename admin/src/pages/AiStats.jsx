import { useEffect, useState } from "react";
import { api } from "../../../app/src/api.js";
import { useI18n } from "../../../app/src/i18n.jsx";
import { Spinner } from "../../../app/src/ui.jsx";

const Table = ({ data }) => (
  <table className="table"><tbody>
    {Object.entries(data || {}).map(([k, v]) => <tr key={k}><td>{k}</td><td>{v}</td></tr>)}
  </tbody></table>
);

export default function AiStats() {
  const { t, et } = useI18n();
  const [s, setS] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api("/admin/ai/stats").then(setS).catch((e) => setErr(et(e))); }, []); // eslint-disable-line
  if (err) return <p className="error">{err}</p>;
  if (!s) return <Spinner />;
  return (
    <>
      <h2>{t("nav_ai")}</h2>
      <p className="muted small">{t("ai_low")}</p>
      <h3>{t("ai_jobs")}</h3><Table data={s.jobs_by_status} />
      <h3>{t("ai_errors")}</h3><Table data={s.errors_by_code} />
      <h3>{t("ai_avg")}</h3><p className="num">{s.avg_duration_ms ?? "—"}</p>
    </>
  );
}
