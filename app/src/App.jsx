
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
  const [languageOpen, setLanguageOpen] = useState(false);
  const languageCodes = { ar: "AR", fr: "FR", en: "ENG" };
  const languageFlags = { ar: "🇩🇿", fr: "🇫🇷", en: "🇬🇧" };
  return (
    <header className="topbar">
      <Link to="/" className="brand" aria-label="GreenLens DZ">
        <Logo size={26} />
        <span>GreenLens DZ</span>
      </Link>
      <div className="language-picker">
        <button className="language-current" type="button" aria-expanded={languageOpen} aria-label="Choose language" onClick={() => setLanguageOpen((open) => !open)}>
          <span>{languageFlags[lang]}</span><strong>{languageCodes[lang]}</strong><span aria-hidden="true">⌄</span>
        </button>
        {languageOpen && <div className="language-menu" role="menu">
          {LANGS.map((l) => <button key={l} type="button" role="menuitem" className={l === lang ? "selected" : ""} onClick={() => { setLang(l); setLanguageOpen(false); }}>
            <span>{languageFlags[l]}</span><strong>{languageCodes[l]}</strong>
          </button>)}
        </div>}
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
