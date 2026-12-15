
import { useState } from "react";
import { HashRouter, NavLink, Route, Routes, Link } from "react-router-dom";
import { AuthProvider } from "./auth.jsx";
import { LANGS, LangProvider, useI18n } from "./i18n.jsx";
import { Icon, Logo } from "./ui.jsx";

import Home from "./Home.jsx";
import Scan from "./Scan.jsx";
import Result from "./Result.jsx";
import PlantDetail from "./PlantDetail.jsx";
import PlantReport from "./PlantReport.jsx";
import MapPage from "./MapPage.jsx";
import { Favorites, History } from "./Lists.jsx";
import Credits from "./Credits.jsx";


function Header() {
  const { lang, setLang } = useI18n();
  const [languageMenuOpen, setLanguageMenuOpen] = useState(false);
  const languageName = (l) => l === "ar" ? "العربية" : l === "fr" ? "Français" : "English";
  const languageCode = (l) => l === "ar" ? "ARB" : l === "fr" ? "FR" : "ENG";
  const flagCode = (l) => l === "ar" ? "dz" : l === "fr" ? "fr" : "gb";
  return (
    <header className="topbar">
      <Link to="/" className="brand" aria-label="GreenLens DZ">
        <Logo size={26} />
        <span>GreenLens DZ</span>
      </Link>
      <div className="language-picker">
        <button
          type="button"
          className="language-menu-trigger"
          aria-label="Choose language"
          aria-haspopup="menu"
          aria-expanded={languageMenuOpen}
          aria-controls="language-menu"
          onClick={() => setLanguageMenuOpen((open) => !open)}
        >
          <img className="language-flag-image" src={`https://flagcdn.com/w40/${flagCode(lang)}.png`} alt="" aria-hidden="true" />
          <strong>{languageCode(lang)}</strong>
          <span className={`language-chevron${languageMenuOpen ? " open" : ""}`} aria-hidden="true">▾</span>
        </button>
        {languageMenuOpen && (
          <div className="language-menu" id="language-menu" role="menu" aria-label="Languages">
            {LANGS.map((l) => (
              <button
                key={l}
                type="button"
                role="menuitemradio"
                aria-checked={l === lang}
                className={`language-menu-option${l === lang ? " selected" : ""}`}
                onClick={() => {
                  setLang(l);
                  setLanguageMenuOpen(false);
                }}
              >
                <img className="language-flag-image" src={`https://flagcdn.com/w40/${flagCode(l)}.png`} alt="" aria-hidden="true" />
                <span>{languageCode(l)} — {languageName(l)}</span>
                {l === lang && <span className="language-current-mark" aria-hidden="true">✓</span>}
              </button>
            ))}
          </div>
        )}
      </div>
    </header>
  );
}

function BottomNav() {
  const { t } = useI18n();
  const cls = ({ isActive }) => "nav-item" + (isActive ? " active" : "");
  return (
    <nav className="bottomnav" aria-label="main">
      <NavLink to="/" end className={cls}><Icon name="home" /><span>{t("nav_home")}</span></NavLink>
      <NavLink to="/scan" className="nav-scan" aria-label={t("nav_scan")}>
        <span className="lens"><span className="lens-dot" /></span>
        <span className="scan-label">{t("nav_scan")}</span>
      </NavLink>
      <NavLink to="/map" className={cls}><Icon name="map" /><span>{t("nav_map")}</span></NavLink>
    </nav>
  );
}

export default function App() {
  return (
    <HashRouter>
      <LangProvider>
        <AuthProvider>
          <div className="app">
            <Header />
            <main>
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/scan" element={<Scan />} />
                <Route path="/result" element={<Result />} />
                <Route path="/result/:id" element={<Result />} />
                <Route path="/plants/:id" element={<PlantDetail />} />
                <Route path="/report/:scientificName" element={<PlantReport />} />
                <Route path="/map" element={<MapPage />} />
                <Route path="/favorites" element={<Favorites />} />
                <Route path="/history" element={<History />} />
                <Route path="/credits" element={<Credits />} />
                <Route path="*" element={<Home />} />
              </Routes>
            </main>
            <BottomNav />
          </div>
        </AuthProvider>
      </LangProvider>
    </HashRouter>
  );
}
