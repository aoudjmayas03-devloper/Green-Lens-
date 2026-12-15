from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote

import httpx

GBIF_API = "https://api.gbif.org/v1"


def research_species(scientific_name: str) -> dict:
    """Enrichit un candidat avec la taxonomie GBIF et les observations algériennes.

    Les services externes sont facultatifs : une panne de source ne bloque jamais
    l'identification par Pl@ntNet.
    """
    query = scientific_name.strip()
    result = {
        "queried_name": query,
        "matched": False,
        "accepted_name": None,
        "rank": None,
        "family": None,
        "algeria_occurrences": None,
        "sources": [
            {
                "name": "GBIF",
                "url": f"https://www.gbif.org/species/search?q={quote(query)}",
            },
            {
                "name": "Plants of the World Online (Kew)",
                "url": f"https://powo.science.kew.org/results?q={quote(query)}",
            },
        ],
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(2.5, connect=1.5), follow_redirects=True) as client:
            response = client.get(f"{GBIF_API}/species/match", params={"name": query})
            response.raise_for_status()
            match = response.json()
            taxon_key = match.get("usageKey") or match.get("acceptedUsageKey")
            if not taxon_key or match.get("matchType") == "NONE":
                return result

            result.update(
                {
                    "matched": True,
                    "accepted_name": match.get("scientificName") or match.get("canonicalName"),
                    "rank": match.get("rank"),
                    "family": match.get("family"),
                    "kingdom": match.get("kingdom"),
                    "phylum": match.get("phylum"),
                    "class": match.get("class"),
                    "order": match.get("order"),
                    "genus": match.get("genus"),
                    "species": match.get("species"),
                    "match_confidence": match.get("confidence"),
                    "gbif_taxon_key": taxon_key,
                    "sources": [
                        {
                            "name": "GBIF",
                            "url": f"https://www.gbif.org/species/{taxon_key}",
                        },
                        *result["sources"][1:],
                    ],
                }
            )
            occurrences = client.get(
                f"{GBIF_API}/occurrence/search",
                params={"taxonKey": taxon_key, "country": "DZ", "limit": 0},
            )
            occurrences.raise_for_status()
            result["algeria_occurrences"] = occurrences.json().get("count", 0)
    except (httpx.HTTPError, ValueError, TypeError):
        # Garder les liens de recherche même si GBIF est momentanément indisponible.
        result["lookup_unavailable"] = True
    return result


def research_candidates(scientific_names: list[str]) -> dict[str, dict]:
    """Recherche en parallèle un maximum de trois candidats."""
    names = list(dict.fromkeys(n.strip() for n in scientific_names if n.strip()))[:3]
    found: dict[str, dict] = {}
    if not names:
        return found
    with ThreadPoolExecutor(max_workers=min(3, len(names))) as pool:
        futures = {pool.submit(research_species, name): name for name in names}
        for future in as_completed(futures):
            name = futures[future]
            try:
                found[name.lower()] = future.result()
            except Exception:
                found[name.lower()] = {
                    "queried_name": name,
                    "matched": False,
                    "lookup_unavailable": True,
                    "sources": [],
                }
    return found
