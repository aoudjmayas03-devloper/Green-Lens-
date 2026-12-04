import { useI18n } from "../i18n.jsx";

export default function Credits() {
  const { t } = useI18n();
  return (
    <div className="page">
      <h2>{t("credits_title")}</h2>
      <p>{t("credits_text")}</p>
      <p className="note">{t("credits_note")}</p>
      <p className="note">{t("res_disclaimer")}</p>
    </div>
  );
}
