import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { api } from "./api.js";
import { useI18n } from "./i18n.jsx";
import { Spinner } from "./ui.jsx";

const COPY = {
  ar: {
    title: "التقرير النباتي المفصل", loading: "جارٍ جمع المعلومات والصور…",
    overview: "معلومات التصنيف", kingdom: "المملكة", phylum: "الشعبة", class: "الطائفة", order: "الرتبة", genus: "الجنس", species: "النوع", family: "الفصيلة", rank: "الرتبة التصنيفية",
    confidence: "درجة تطابق الاسم في GBIF", algeria: "سجلات الرصد في الجزائر",
    local: "معلومات موسوعة GreenLens DZ", habitat: "الموطن", habit: "الشكل النباتي",
    origin: "الأصل", flowering: "فترة الإزهار", names: "الأسماء المحلية واللغوية",
    images: "صور النبات", imageCredit: "المصدر والترخيص", sources: "مصادر موثوقة",
    google: "البحث عن معلومات في Google", googleImages: "صور إضافية في Google",
    gbif: "فتح صفحة GBIF", kew: "فتح موسوعة Kew", noImage: "لم نعثر على صورة مرخصة مناسبة حالياً.",
    noLocal: "لا توجد بطاقة محلية منشورة لهذا النبات بعد. المعلومات الخارجية وروابط المصادر ما زالت متاحة.",
    noData: "تعذّر تحميل بعض المعلومات الخارجية. يمكنك فتح صفحات المصادر مباشرة.",
    back: "العودة إلى نتيجة التعرف", disclaimer: "المعلومات لأغراض التعريف والاطلاع فقط. قد تختلف جودة البيانات بين المصادر، ولا تستخدمها لاتخاذ قرارات طبية أو غذائية."
  },
  fr: {
    title: "Rapport botanique détaillé", loading: "Recherche des informations et des images…",
    overview: "Classification", kingdom: "Règne", phylum: "Embranchement", class: "Classe", order: "Ordre", genus: "Genre", species: "Espèce", family: "Famille", rank: "Rang taxonomique",
    confidence: "Confiance de correspondance GBIF", algeria: "Observations en Algérie",
    local: "Encyclopédie GreenLens DZ", habitat: "Habitat", habit: "Port",
    origin: "Origine", flowering: "Floraison", names: "Noms locaux et linguistiques",
    images: "Images de la plante", imageCredit: "Source et licence", sources: "Sources fiables",
    google: "Rechercher des informations sur Google", googleImages: "Autres images sur Google",
    gbif: "Ouvrir GBIF", kew: "Ouvrir Kew", noImage: "Aucune image sous licence adaptée trouvée pour le moment.",
    noLocal: "Aucune fiche locale publiée pour cette plante. Les informations externes et les sources restent accessibles.",
    noData: "Certaines informations externes n'ont pas pu être chargées. Vous pouvez ouvrir directement les sources.",
    back: "Retour au résultat", disclaimer: "Informations fournies à titre documentaire. La qualité varie selon les sources ; ne les utilisez pas pour des décisions médicales ou alimentaires."
  },
  en: {
    title: "Detailed botanical report", loading: "Collecting plant information and images…",
    overview: "Taxonomic overview", kingdom: "Kingdom", phylum: "Phylum", class: "Class", order: "Order", genus: "Genus", species: "Species", family: "Family", rank: "Taxonomic rank",
    confidence: "GBIF name match confidence", algeria: "Recorded observations in Algeria",
    local: "GreenLens DZ encyclopedia", habitat: "Habitat", habit: "Growth form",
    origin: "Origin", flowering: "Flowering period", names: "Local and language names",
    images: "Plant images", imageCredit: "Source and license", sources: "Trusted sources",
    google: "Find information on Google", googleImages: "More images on Google",
    gbif: "Open GBIF", kew: "Open Kew", noImage: "No suitable openly licensed image was found.",
    noLocal: "There is no published local entry for this plant yet. External information and source links remain available.",
    noData: "Some external information could not be loaded. You can open the source pages directly.",
    back: "Back to identification result", disclaimer: "For reference only. Data quality varies by source; do not use this report for medical or food decisions."
  }
};

export default function PlantReport() {
  const { scientificName = "" } = useParams();
  const { state } = useLocation();
  const { lang, t } = useI18n();
  const c = COPY[lang] || COPY.en;
  const [research, setResearch] = useState(null);
  const [plant, setPlant] = useState(null);
  const [commonsImages, setCommonsImages] = useState([]);
  const [imagesLoading, setImagesLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const tasks = [
      api("/plants/research?name=" + encodeURIComponent(scientificName))
        .then((data) => { if (active) setResearch(data); })
        .catch(() => { if (active) setError(c.noData); }),
    ];
    if (state?.plantId) {
      tasks.push(api("/plants/" + encodeURIComponent(state.plantId))
        .then((data) => { if (active) setPlant(data); })
        .catch(() => {}));
    }
    Promise.allSettled(tasks).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [scientificName, state?.plantId, lang]); // eslint-disable-line

  const images = research?.images?.length ? research.images : commonsImages;
  const primaryImage = plant?.images?.[0]?.url || images[0]?.thumbnail || images[0]?.url;

  useEffect(() => {
    let active = true;
    if (!scientificName || research?.images?.length) {
      setCommonsImages([]);
      return () => { active = false; };
    }
    setImagesLoading(true);
    const searchCommons = async (term) => {
      const params = new URLSearchParams({
        action: "query",
        generator: "search",
        gsrsearch: term,
        gsrnamespace: "6",
        gsrlimit: "8",
        prop: "imageinfo",
        iiprop: "url|extmetadata",
        iiurlwidth: "1000",
        format: "json",
        origin: "*",
      });
      const response = await fetch("https://commons.wikimedia.org/w/api.php?" + params);
      if (!response.ok) throw new Error("commons_unavailable");
      const payload = await response.json();
      return Object.values(payload?.query?.pages || []).map((page) => {
        const info = page.imageinfo?.[0];
        if (!info?.url) return null;
        const metadata = info.extmetadata || {};
        const plain = (key) => {
          const raw = metadata[key]?.value;
          return raw ? String(raw).replace(/<[^>]*>/g, "").trim().slice(0, 300) : null;
        };
        return {
          title: page.title || scientificName,
          url: info.url,
          thumbnail: info.thumburl || info.url,
          artist: plain("Artist"),
          license: plain("LicenseShortName"),
          source_url: "https://commons.wikimedia.org/wiki/" + encodeURIComponent((page.title || "").replaceAll(" ", "_")),
        };
      }).filter(Boolean);
    };
    (async () => {
      try {
        let found = await searchCommons('"' + scientificName + '"');
        if (!found.length) found = await searchCommons(scientificName + " plant");
        if (active) setCommonsImages(found);
      } catch {
        if (active) setCommonsImages([]);
      } finally {
        if (active) setImagesLoading(false);
      }
    })();
    return () => { active = false; };
  }, [scientificName, research?.images?.length]);
  const acceptedName = research?.scientific_name || scientificName;

  return (
    <div className="page">
      <Link className="muted-link" to="/result">{c.back}</Link>
      <h2 className="report-title">{c.title}</h2>
      <section className="card report-hero">
        {primaryImage
          ? <img src={primaryImage} alt={acceptedName} referrerPolicy="no-referrer" />
          : <div className="report-image-placeholder muted">{loading ? <Spinner /> : c.noImage}</div>}
        <h2 className="sci">{acceptedName}</h2>
        {research?.family && <p className="muted small">{research.family}</p>}
        <div className="report-links">
          {research?.google_search_url && <a href={research.google_search_url} target="_blank" rel="noreferrer">{c.google}</a>}
          {research?.google_images_url && <a href={research.google_images_url} target="_blank" rel="noreferrer">{c.googleImages}</a>}
          {research?.gbif_search_url && <a href={research.gbif_search_url} target="_blank" rel="noreferrer">{c.gbif}</a>}
          {research?.kew_search_url && <a href={research.kew_search_url} target="_blank" rel="noreferrer">{c.kew}</a>}
        </div>
      </section>

      {loading && <Spinner />}
      {error && <p className="muted small">{error}</p>}

      <section className="card report-section">
        <h3>{c.overview}</h3>
        <dl>
          {research?.kingdom && <><dt>{c.kingdom}</dt><dd>{research.kingdom}</dd></>}
          {research?.phylum && <><dt>{c.phylum}</dt><dd>{research.phylum}</dd></>}
          {research?.class && <><dt>{c.class}</dt><dd>{research.class}</dd></>}
          {research?.order && <><dt>{c.order}</dt><dd>{research.order}</dd></>}
          {research?.family || plant?.family ? <><dt>{c.family}</dt><dd>{research?.family || plant.family}</dd></> : null}
          {research?.genus && <><dt>{c.genus}</dt><dd><em>{research.genus}</em></dd></>}
          {research?.species && <><dt>{c.species}</dt><dd><em>{research.species}</em></dd></>}
          {research?.rank && <><dt>{c.rank}</dt><dd>{research.rank}</dd></>}
          {research?.match_confidence != null && <><dt>{c.confidence}</dt><dd>{research.match_confidence}%</dd></>}
          {research?.algeria_occurrences != null && <><dt>{c.algeria}</dt><dd>{research.algeria_occurrences}</dd></>}
        </dl>
      </section>

      {plant && <section className="card report-section">
        <h3>{c.local}</h3>
        <dl>
          {plant.habitat && <><dt>{c.habitat}</dt><dd>{plant.habitat}</dd></>}
          {plant.habit && <><dt>{c.habit}</dt><dd>{t("habit_" + plant.habit)}</dd></>}
          {plant.origin_status && <><dt>{c.origin}</dt><dd>{t("origin_" + plant.origin_status)}</dd></>}
          {plant.flowering_months?.length > 0 && <><dt>{c.flowering}</dt><dd>{plant.flowering_months.join(", ")}</dd></>}
        </dl>
        {plant.names?.length > 0 && <>
          <h3>{c.names}</h3>
          {plant.names.map((item) => <p key={item.lang + item.name}>
            <strong>{item.lang.toUpperCase()}:</strong> {item.name}
            {item.region ? " — " + item.region : ""}
            {item.description ? " · " + item.description : ""}
          </p>)}
        </>}
        <Link className="btn btn-sm" to={"/plants/" + plant.id}>{t("res_open_full_card")}</Link>
      </section>}

      {images.length > 0 && <section className="card report-section">
        <h3>{c.images}</h3>
        <div className="report-image-grid">
          {images.map((image) => <figure key={image.source_url}>
            <a href={image.source_url} target="_blank" rel="noreferrer">
              <img src={image.thumbnail || image.url} alt={image.title || acceptedName} loading="lazy" referrerPolicy="no-referrer" />
            </a>
            <figcaption className="report-meta">
              {image.artist && <span>{image.artist} · </span>}
              {image.license || "Wikimedia Commons"}
            </figcaption>
          </figure>)}
        </div>
      </section>}

      {!plant && !loading && <p className="muted small">{c.noLocal}</p>}
      {!images.length && !loading && !imagesLoading && <p className="muted small">{c.noImage}</p>}
      {imagesLoading && <p className="muted small">{c.loading}</p>}

      <section className="card report-section">
        <h3>{c.sources}</h3>
        <ul className="sources">
          {(research?.sources || []).map((source) => <li key={source.name}>
            <a href={source.url} target="_blank" rel="noreferrer">{source.name}</a>
          </li>)}
          {plant?.sources?.map((source, index) => <li key={source.url || index}>
            <strong>{source.title}</strong>{source.publisher ? " — " + source.publisher : ""}
            {source.url && <> · <a href={source.url} target="_blank" rel="noreferrer">{source.url}</a></>}
            {source.license ? <div className="report-meta">{t("pl_license")}: {source.license}</div> : null}
          </li>)}
        </ul>
      </section>
      <p className="note">{c.disclaimer}</p>
    </div>
  );
}
