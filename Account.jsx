import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";
import { Spinner } from "../ui.jsx";
import GoogleButton, { GOOGLE_CLIENT_ID } from "../google.jsx";

const OTP_SECONDS = 300;

function useCountdown(deadline) {
  const [left, setLeft] = useState(0);
  useEffect(() => {
    if (!deadline) return;
    const tick = () => setLeft(Math.max(0, Math.round((deadline - Date.now()) / 1000)));
    tick();
    const h = setInterval(tick, 1000);
    return () => clearInterval(h);
  }, [deadline]);
  return left;
}
const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

function Login({ challenge, setChallenge }) {
  const { t, et } = useI18n();
  const { finish } = useAuth();
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [code, setCode] = useState("");
  const [recovery, setRecovery] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      if (!challenge) {
        const res = await api("/auth/login", { method: "POST", json: { email, password: pw } });
        if (res.requires_2fa) setChallenge(res.challenge);
        else await finish(res);
      } else {
        const body = { challenge };
        if (code.trim()) body.code = code.trim();
        else if (recovery.trim()) body.recovery_code = recovery.trim();
        await finish(await api("/auth/login/2fa", { method: "POST", json: body }));
      }
    } catch (e2) {
      setErr(et(e2));
    }
    setBusy(false);
  }

  return (
    <form className="form" onSubmit={submit}>
      {!challenge ? (
        <>
          <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder={t("email")} aria-label={t("email")} />
          <input type="password" required autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder={t("password")} aria-label={t("password")} />
        </>
      ) : (
        <>
          <h3>{t("twofa_title")}</h3>
          <input inputMode="numeric" maxLength={6} autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} placeholder={t("twofa_code")} aria-label={t("twofa_code")} />
          <input value={recovery} onChange={(e) => setRecovery(e.target.value)} placeholder={t("twofa_recovery")} aria-label={t("twofa_recovery")} />
        </>
      )}
      {err && <p className="error" role="alert">{err}</p>}
      <button className="btn btn-sun" disabled={busy}>{t("login")}</button>
    </form>
  );
}

function Register() {
  const { t, et, lang } = useI18n();
  const { finish } = useAuth();
  const [step, setStep] = useState(1);
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [code, setCode] = useState("");
  const [deadline, setDeadline] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const left = useCountdown(deadline);

  async function start(e) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      await api("/auth/register", { method: "POST", json: { email, password: pw, language: lang } });
      setDeadline(Date.now() + OTP_SECONDS * 1000);
      setCode("");
      setStep(2);
    } catch (e2) {
      setErr(et(e2));
    }
    setBusy(false);
  }

  async function verify(e) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      await finish(await api("/auth/register/verify", { method: "POST", json: { email, code } }));
    } catch (e2) {
      setErr(et(e2));
      if (e2.code === "code_expired_restart" || e2.code === "registration_not_found") setStep(1);
    }
    setBusy(false);
  }

  async function resend() {
    setBusy(true);
    setErr("");
    try {
      await api("/auth/register/resend", { method: "POST", json: { email } });
      setDeadline(Date.now() + OTP_SECONDS * 1000); // nouveau code : minuteur relancé, ancien code invalide
      setCode("");
    } catch (e2) {
      setErr(et(e2));
    }
    setBusy(false);
  }

  if (step === 1) {
    return (
      <form className="form" onSubmit={start}>
        <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder={t("email")} aria-label={t("email")} />
        <input type="password" required minLength={10} maxLength={128} autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder={`${t("password")} (${t("password_hint")})`} aria-label={t("password")} />
        {err && <p className="error" role="alert">{err}</p>}
        <button className="btn btn-sun" disabled={busy}>{t("register")}</button>
      </form>
    );
  }
  return (
    <form className="form" onSubmit={verify}>
      <h3>{t("otp_title")}</h3>
      <p className="muted small">{t("otp_sent", { email })}</p>
      <input inputMode="numeric" pattern="\d{6}" maxLength={6} required autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} placeholder={t("otp_code")} aria-label={t("otp_code")} />
      <p className={left === 0 ? "error small" : "muted small"}>{left === 0 ? t("otp_expired") : t("otp_left", { time: mmss(left) })}</p>
      {err && <p className="error" role="alert">{err}</p>}
      <button className="btn btn-sun" disabled={busy || code.length !== 6}>{t("otp_verify")}</button>
      <button type="button" className="btn btn-ghost" disabled={busy} onClick={resend}>{t("otp_resend")}</button>
    </form>
  );
}

function TwoFactor({ enabled, onChange }) {
  const { t, et } = useI18n();
  const [setup, setSetup] = useState(null);
  const [code, setCode] = useState("");
  const [codes, setCodes] = useState(null);
  const [err, setErr] = useState("");

  async function begin() {
    setErr("");
    try { setSetup(await api("/auth/2fa/setup", { method: "POST" })); } catch (e) { setErr(et(e)); }
  }
  async function enable(e) {
    e.preventDefault();
    setErr("");
    try {
      const r = await api("/auth/2fa/enable", { method: "POST", json: { code } });
      setCodes(r.recovery_codes);
      setSetup(null);
      onChange();
    } catch (e2) { setErr(et(e2)); }
  }

  return (
    <section className="card">
      <h3>{t("twofa_title")}</h3>
      {codes && (
        <>
          <p className="small">{t("twofa_recovery_codes")}</p>
          <pre className="codes">{codes.join("\n")}</pre>
        </>
      )}
      {enabled && !codes && <p className="ok">{t("twofa_on")}</p>}
      {!enabled && !setup && <button className="btn btn-ghost" onClick={begin}>{t("twofa_setup")}</button>}
      {setup && (
        <form className="form" onSubmit={enable}>
          <p className="small">{t("twofa_secret")}</p>
          <code className="secret" dir="ltr">{setup.secret}</code>
          <input inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} placeholder={t("twofa_code")} aria-label={t("twofa_code")} />
          <button className="btn" disabled={code.length !== 6}>{t("twofa_enable")}</button>
        </form>
      )}
      {err && <p className="error" role="alert">{err}</p>}
    </section>
  );
}

function Profile() {
  const { t, et } = useI18n();
  const { user, logout, refresh } = useAuth();
  const [sessions, setSessions] = useState(null);
  const [err, setErr] = useState("");

  const load = () => api("/auth/sessions").then(setSessions).catch((e) => setErr(et(e)));
  useEffect(() => { load(); }, []); // eslint-disable-line

  async function revoke(id) {
    try { await api(`/auth/sessions/${id}`, { method: "DELETE" }); load(); } catch (e) { setErr(et(e)); }
  }

  return (
    <div className="page">
      <h2>{t("acc_title")}</h2>
      <p className="muted" dir="ltr">{user.email}</p>
      <div className="row">
        <Link className="btn btn-ghost" to="/favorites">{t("fav_title")}</Link>
        <Link className="btn btn-ghost" to="/history">{t("hist_title")}</Link>
      </div>
      <TwoFactor enabled={user.two_factor} onChange={refresh} />
      <section className="card">
        <h3>{t("sessions")}</h3>
        {!sessions && <Spinner />}
        <ul className="sessions">
          {(sessions || []).map((s) => (
            <li key={s.id}>
              <div>
                <div className="small">{(s.device || "—").slice(0, 60)}</div>
                <div className="muted small">{new Date(s.last_seen_at).toLocaleString()}</div>
              </div>
              {s.current ? <span className="badge">{t("session_current")}</span> : <button className="link-danger" onClick={() => revoke(s.id)}>{t("revoke")}</button>}
            </li>
          ))}
        </ul>
      </section>
      {err && <p className="error">{err}</p>}
      <button className="btn btn-ghost" onClick={logout}>{t("logout")}</button>
      <p><Link className="muted-link" to="/credits">{t("credits_title")}</Link></p>
    </div>
  );
}

export default function Account() {
  const { t, et, lang } = useI18n();
  const { user, ready, finish } = useAuth();
  const [tab, setTab] = useState("login");
  const [challenge, setChallenge] = useState(null);
  const [gerr, setGerr] = useState("");

  async function onGoogle(credential) {
    setGerr("");
    try {
      const r = await api("/auth/google", { method: "POST", json: { credential, language: lang } });
      if (r.requires_2fa) { setChallenge(r.challenge); setTab("login"); } else await finish(r);
    } catch (e) { setGerr(et(e)); }
  }
  if (!ready) return <div className="page"><Spinner /></div>;
  if (user) return <Profile />;
  return (
    <div className="page">
      <h2>{t("acc_title")}</h2>
      <div className="tabs" role="tablist">
        <button role="tab" aria-selected={tab === "login"} className={tab === "login" ? "on" : ""} onClick={() => setTab("login")}>{t("login")}</button>
        <button role="tab" aria-selected={tab === "register"} className={tab === "register" ? "on" : ""} onClick={() => setTab("register")}>{t("register")}</button>
      </div>
      {!challenge && (
        <>
          <GoogleButton onCredential={onGoogle} />
          {GOOGLE_CLIENT_ID && <p className="muted small divider">{t("or_divider")}</p>}
        </>
      )}
      {gerr && <p className="error" role="alert">{gerr}</p>}
      {tab === "login" ? <Login challenge={challenge} setChallenge={setChallenge} /> : <Register />}
    </div>
  );
}
