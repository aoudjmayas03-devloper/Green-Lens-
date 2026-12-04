import { useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";
import { Logo, Msg, useRun } from "../ui.jsx";

export default function Login() {
  const { t } = useI18n();
  const { finish } = useAuth();
  const { run, busy, err } = useRun();
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [challenge, setChallenge] = useState(null);
  const [code, setCode] = useState("");
  const [recovery, setRecovery] = useState("");

  async function submit(e) {
    e.preventDefault();
    await run(async () => {
      if (!challenge) {
        const r = await api("/auth/login", { method: "POST", json: { email, password: pw } });
        if (r.requires_2fa) setChallenge(r.challenge);
        else await finish(r); // compte sans 2FA : l'écran d'activation obligatoire suivra
      } else {
        const body = { challenge };
        if (code.trim()) body.code = code.trim(); else if (recovery.trim()) body.recovery_code = recovery.trim();
        await finish(await api("/auth/login/2fa", { method: "POST", json: body }));
      }
    });
  }

  return (
    <div className="center-page">
      <Logo size={56} />
      <h1>{t("title")}</h1>
      <form className="form" onSubmit={submit}>
        {!challenge ? (
          <>
            <input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} placeholder={t("email")} aria-label={t("email")} />
            <input type="password" required autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder={t("password")} aria-label={t("password")} />
          </>
        ) : (
          <>
            <input inputMode="numeric" maxLength={6} autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} placeholder={t("twofa_code")} aria-label={t("twofa_code")} />
            <input value={recovery} onChange={(e) => setRecovery(e.target.value)} placeholder={t("twofa_recovery")} aria-label={t("twofa_recovery")} />
          </>
        )}
        <Msg err={err} />
        <button className="btn btn-sun" disabled={busy}>{t("login")}</button>
      </form>
    </div>
  );
}

// 2FA obligatoire : sans lui, aucune route d'administration n'est accessible côté serveur.
export function Enroll() {
  const { t } = useI18n();
  const { refresh, logout } = useAuth();
  const { run, busy, err } = useRun();
  const [setup, setSetup] = useState(null);
  const [code, setCode] = useState("");
  const [codes, setCodes] = useState(null);

  return (
    <div className="center-page">
      <Logo size={48} />
      <p className="banner">{t("twofa_required")}</p>
      {!setup && !codes && <button className="btn btn-sun" disabled={busy} onClick={() => run(async () => setSetup(await api("/auth/2fa/setup", { method: "POST" })))}>{t("twofa_start")}</button>}
      {setup && (
        <form className="form" onSubmit={(e) => { e.preventDefault(); run(async () => { const r = await api("/auth/2fa/enable", { method: "POST", json: { code } }); setCodes(r.recovery_codes); setSetup(null); }); }}>
          <p className="small">{t("twofa_secret")}</p>
          <code className="secret" dir="ltr">{setup.secret}</code>
          <input inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} placeholder={t("twofa_code")} aria-label={t("twofa_code")} />
          <button className="btn" disabled={busy || code.length !== 6}>{t("twofa_enable")}</button>
        </form>
      )}
      {codes && (
        <div className="form">
          <p className="small">{t("twofa_recovery_codes")}</p>
          <pre className="codes">{codes.join("\n")}</pre>
          <button className="btn btn-sun" onClick={refresh}>{t("twofa_continue")}</button>
        </div>
      )}
      <Msg err={err} />
      <button className="btn btn-ghost btn-sm" onClick={logout}>{t("logout")}</button>
    </div>
  );
}
