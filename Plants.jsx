import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useI18n } from "../i18n.jsx";
import { Spinner } from "../ui.jsx";

const PAGE = 20;

export default function Plants() {
  const { t, et, lang } = useI18n();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") || "";
  const [input, setInput] = useState(q);
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");

  useEffect(() => {
    const h = setTimeout(() => setParams(input.trim() ? { q: input.trim() } : {}, { replace: true }), 300);
    return () => clearTimeout(h);
  }, [input]); // eslint-disable-line

  async function load(offset) {
    setLoading(true);
    setErr("");
    try {
      const qs = new URLSearchParams({ lang, limit: PAGE, offset });
      if (q) qs.set("q", q);
      const res = await api(`/plants?${qs}`);
      setItems((prev) => (offset === 0 ? res.items : [...prev, ...res.items]));
      setTotal(res.total);
    } catch (e) {
      setErr(et(e));
    }
    setLoading(false);
  }
  useEffect(() => { load(0); }, [q, lang]); // eslint-disable-line

  return (
    <div className="page">
      <h2>{t("pl_title")}</h2>
      <input className="search" value={input} onChange={(e) => setInput(e.target.value)} placeholder={t("pl_search")} aria-label={t("pl_search")} />
      {err && <p className="error">{err}</p>}
      <ul className="list">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/plants/${p.id}`} className="card row-card">
              <span className="name">{p.name || p.scientific_name}</span>
              <span className="sci muted small">{p.scientific_name}</span>
              <span className="muted small">{[p.family, p.habit && t(`habit_${p.habit}`)].filter(Boolean).join(" · ")}</span>
            </Link>
          </li>
        ))}
      </ul>
      {loading && <Spinner />}
      {!loading && items.length === 0 && !err && <p className="muted">{t("pl_empty")}</p>}
      {!loading && items.length < total && <button className="btn btn-ghost" onClick={() => load(items.length)}>{t("pl_more")}</button>}
    </div>
  );
}
