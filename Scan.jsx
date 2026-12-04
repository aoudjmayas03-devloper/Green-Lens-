import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";
import { Spinner } from "../ui.jsx";

const MAX = 5;
const ORGANS = ["auto", "leaf", "flower", "fruit", "bark", "habit", "other"];

export default function Scan() {
  const { t, et, lang } = useI18n();
  const { user } = useAuth();
  const nav = useNavigate();
  const [items, setItems] = useState([]);
  const [keep, setKeep] = useState(false);
  const [train, setTrain] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const cam = useRef(null);
  const gal = useRef(null);

  useEffect(() => () => items.forEach((i) => URL.revokeObjectURL(i.url)), []); // eslint-disable-line

  function add(files) {
    const arr = [...files];
    setItems((prev) => {
      const room = MAX - prev.length;
      const fresh = arr.slice(0, Math.max(room, 0)).map((f) => ({ file: f, url: URL.createObjectURL(f), organ: "auto" }));
      return [...prev, ...fresh];
    });
  }
  function remove(idx) {
    setItems((prev) => {
      URL.revokeObjectURL(prev[idx].url);
      return prev.filter((_, i) => i !== idx);
    });
  }
  function setOrgan(idx, organ) {
    setItems((prev) => prev.map((it, i) => (i === idx ? { ...it, organ } : it)));
  }

  async function submit() {
    setErr("");
    setBusy(true);
    try {
      const fd = new FormData();
      items.forEach((i) => { fd.append("images", i.file); fd.append("organs", i.organ); });
      fd.append("lang", lang);
      if (user && keep) {
        fd.append("keep", "true");
        if (train) fd.append("allow_training", "true");
      }
      const res = await api("/identifications", { method: "POST", form: fd });
      nav("/result", { state: res });
    } catch (e) {
      setErr(et(e));
      setBusy(false);
    }
  }

  return (
    <div className="page">
      <h2>{t("scan_title")}</h2>
      <p className="muted">{t("scan_hint")}</p>
      <div className="row">
        <button className="btn" onClick={() => cam.current.click()} disabled={busy || items.length >= MAX}>{t("scan_camera")}</button>
        <button className="btn btn-ghost" onClick={() => gal.current.click()} disabled={busy || items.length >= MAX}>{t("scan_gallery")}</button>
      </div>
      <input ref={cam} type="file" accept="image/*" capture="environment" hidden onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
      <input ref={gal} type="file" accept="image/*" multiple hidden onChange={(e) => { add(e.target.files); e.target.value = ""; }} />

      <ul className="thumbs">
        {items.map((it, i) => (
          <li key={it.url} className="thumb">
            <img src={it.url} alt="" />
            <select value={it.organ} onChange={(e) => setOrgan(i, e.target.value)} disabled={busy} aria-label="organ">
              {ORGANS.map((o) => <option key={o} value={o}>{t(`organ_${o}`)}</option>)}
            </select>
            <button className="link-danger" onClick={() => remove(i)} disabled={busy}>{t("remove")}</button>
          </li>
        ))}
      </ul>

      {user ? (
        <div className="consent">
          <label><input type="checkbox" checked={keep} onChange={(e) => { setKeep(e.target.checked); if (!e.target.checked) setTrain(false); }} /> {t("scan_keep")}</label>
          {keep && <label><input type="checkbox" checked={train} onChange={(e) => setTrain(e.target.checked)} /> {t("scan_training")}</label>}
        </div>
      ) : (
        <p className="muted small"><Link to="/account">{t("scan_login_to_keep")}</Link></p>
      )}

      {err && <p className="error" role="alert">{err}</p>}
      <button className="btn btn-sun wide" onClick={submit} disabled={busy || items.length === 0}>
        {busy ? t("analyzing") : t("scan_submit")}
      </button>
      {busy && <Spinner />}
    </div>
  );
}
