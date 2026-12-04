import { HashRouter, NavLink, Route, Routes, Link } from "react-router-dom";
import { AuthProvider } from "./auth.jsx";
import { LANGS, LangProvider, useI18n } from "./i18n.jsx";
import { Icon, Logo } from "./ui.jsx";
import Home from "./pages/Home.jsx";
import Scan from "./pages/Scan.jsx";
import Result from "./pages/Result.jsx";
import Plants from "./pages/Plants.jsx";
import PlantDetail from "./pages/PlantDetail.jsx";
import MapPage from "./pages/MapPage.jsx";
import Account from "./pages/Account.jsx";
import { Favorites, History } from "./pages/Lists.jsx";
import Credits from "./pages/Credits.jsx";

function Header() {
  const { lang, setLang } = useI18n();
  return (
    <header className="topbar">
      <Link to="/" className="brand" aria-label="GreenLens DZ">
        <Logo size={26} />
        <span>GreenLens DZ</span>
      </Link>
      <div className="langs" role="group" aria-label="language">
        {LANGS.map((l) => (
          <button key={l} className={l === lang ? "on" : ""} onClick={() => setLang(l)} aria-pressed={l === lang}>
            {l.toUpperCase()}
          </button>
        ))}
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
      <NavLink to="/plants" className={cls}><Icon name="book" /><span>{t("nav_plants")}</span></NavLink>
      <NavLink to="/scan" className="nav-scan" aria-label={t("nav_scan")}>
        <span className="lens"><span className="lens-dot" /></span>
        <span className="scan-label">{t("nav_scan")}</span>
      </NavLink>
      <NavLink to="/map" className={cls}><Icon name="map" /><span>{t("nav_map")}</span></NavLink>
      <NavLink to="/account" className={cls}><Icon name="user" /><span>{t("nav_account")}</span></NavLink>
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
                <Route path="/plants" element={<Plants />} />
                <Route path="/plants/:id" element={<PlantDetail />} />
                <Route path="/map" element={<MapPage />} />
                <Route path="/account" element={<Account />} />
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
