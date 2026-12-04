import { useEffect, useRef } from "react";
import { useI18n } from "./i18n.jsx";

export const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

let loader;
function loadGsi() {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (!loader) {
    loader = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = "https://accounts.google.com/gsi/client";
      s.async = true;
      s.onload = resolve;
      s.onerror = reject;
      document.head.appendChild(s);
    });
  }
  return loader;
}

// Bouton officiel « Continuer avec Google » ; le jeton est vérifié par le serveur, jamais par le navigateur.
export default function GoogleButton({ onCredential }) {
  const ref = useRef(null);
  const cb = useRef(onCredential);
  cb.current = onCredential;
  const { lang } = useI18n();

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return undefined;
    let dead = false;
    loadGsi()
      .then(() => {
        if (dead || !ref.current) return;
        window.google.accounts.id.initialize({ client_id: GOOGLE_CLIENT_ID, callback: (r) => cb.current(r.credential) });
        ref.current.innerHTML = "";
        window.google.accounts.id.renderButton(ref.current, { theme: "filled_black", size: "large", shape: "pill", text: "continue_with", locale: lang, width: 280 });
      })
      .catch(() => {});
    return () => { dead = true; };
  }, [lang]);

  if (!GOOGLE_CLIENT_ID) return null;
  return <div ref={ref} className="g-btn" />;
}
