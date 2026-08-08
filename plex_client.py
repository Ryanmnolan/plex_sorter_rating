import requests
from config import PLEX_URL, PLEX_TOKEN


def get_metadata(rating_key):
    """Fetch full metadata for an item from Plex, including Guid list and file paths."""
    url = f"{PLEX_URL}/library/metadata/{rating_key}"
    resp = requests.get(
        url,
        params={"X-Plex-Token": PLEX_TOKEN},
        headers={"Accept": "application/json"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["MediaContainer"]["Metadata"][0]


def get_file_paths(metadata):
    """Extract all file paths (Media.Part.file) referenced by this metadata item."""
    paths = []
    for media in metadata.get("Media", []):
        for part in media.get("Part", []):
            if "file" in part:
                paths.append(part["file"])
    return paths


def get_library_sections():
    """List all Plex library sections, e.g. [{'key': '1', 'title': 'Movies', 'type': 'movie'}, ...]."""
    url = f"{PLEX_URL}/library/sections"
    resp = requests.get(
        url,
        params={"X-Plex-Token": PLEX_TOKEN},
        headers={"Accept": "application/json"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["MediaContainer"].get("Directory", [])


def get_all_items(section_key, type_code):
    """
    List every item of a given Plex type code in a library section.
    type_code: 1 = movie, 4 = episode (Plex's internal type codes).
    Using type=4 on a show section returns every episode across every show
    in one call, each with a 'grandparentRatingKey' pointing at its show.
    """
    url = f"{PLEX_URL}/library/sections/{section_key}/all"
    resp = requests.get(
        url,
        params={"X-Plex-Token": PLEX_TOKEN, "type": type_code},
        headers={"Accept": "application/json"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["MediaContainer"].get("Metadata", [])
