import requests
from config import TMDB_API_KEY, OMDB_API_KEY

TMDB_BASE = "https://api.themoviedb.org/3"
OMDB_BASE = "https://www.omdbapi.com/"


def _extract_ids(metadata):
    """Pull imdb/tmdb/tvdb ids out of a Plex metadata item's Guid list."""
    ids = {}
    for g in metadata.get("Guid", []):
        gid = g.get("id", "")
        if gid.startswith("imdb://"):
            ids["imdb"] = gid.replace("imdb://", "")
        elif gid.startswith("tmdb://"):
            ids["tmdb"] = gid.replace("tmdb://", "")
        elif gid.startswith("tvdb://"):
            ids["tvdb"] = gid.replace("tvdb://", "")
    return ids


def _tmdb_find_by_imdb(imdb_id):
    if not TMDB_API_KEY:
        return None
    r = requests.get(
        f"{TMDB_BASE}/find/{imdb_id}",
        params={"api_key": TMDB_API_KEY, "external_source": "imdb_id"},
        timeout=15,
    )
    if r.status_code != 200:
        return None
    data = r.json()
    if data.get("movie_results"):
        return "movie", data["movie_results"][0]["id"]
    if data.get("tv_results"):
        return "tv", data["tv_results"][0]["id"]
    return None


def _tmdb_certification(tmdb_id, media_type):
    if not TMDB_API_KEY:
        return None
    if media_type == "movie":
        r = requests.get(
            f"{TMDB_BASE}/movie/{tmdb_id}/release_dates",
            params={"api_key": TMDB_API_KEY},
            timeout=15,
        )
        key = "release_dates"
    else:
        r = requests.get(
            f"{TMDB_BASE}/tv/{tmdb_id}/content_ratings",
            params={"api_key": TMDB_API_KEY},
            timeout=15,
        )
        key = "results"

    if r.status_code != 200:
        return None

    data = r.json()
    for entry in data.get(key, []):
        if entry.get("iso_3166_1") == "US":
            if media_type == "movie":
                for rd in entry.get("release_dates", []):
                    cert = rd.get("certification")
                    if cert:
                        return cert
            else:
                cert = entry.get("rating")
                if cert:
                    return cert
    return None


def _omdb_rating(imdb_id):
    if not OMDB_API_KEY or not imdb_id:
        return None
    r = requests.get(OMDB_BASE, params={"apikey": OMDB_API_KEY, "i": imdb_id}, timeout=15)
    if r.status_code != 200:
        return None
    data = r.json()
    rated = data.get("Rated")
    if rated and rated not in ("N/A", ""):
        return rated
    return None


def get_content_rating(metadata, media_type):
    """
    Returns a normalized rating string (e.g. 'PG-13', 'TV-MA') or None if unknown.
    media_type: 'movie' or 'tv'

    Order of attempts:
      1. TMDb certification using a tmdb id already present on the Plex item
      2. TMDb certification after resolving an imdb id -> tmdb id
      3. OMDb 'Rated' field (sourced from IMDb) as a fallback
    """
    ids = _extract_ids(metadata)
    tmdb_id = ids.get("tmdb")
    resolved_type = media_type

    if not tmdb_id and ids.get("imdb"):
        found = _tmdb_find_by_imdb(ids["imdb"])
        if found:
            resolved_type, tmdb_id = found

    if tmdb_id:
        cert = _tmdb_certification(tmdb_id, resolved_type)
        if cert:
            return cert.upper()

    omdb_cert = _omdb_rating(ids.get("imdb"))
    if omdb_cert:
        return omdb_cert.upper()

    return None
