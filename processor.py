import logging

from plex_client import get_metadata, get_file_paths
from rating import get_content_rating
from mover import move_to_rating_folder
from config import DRY_RUN
import db

log = logging.getLogger("processor")

TYPE_MAP = {"movie": "movie", "episode": "tv", "show": "tv", "season": "tv"}

# Per-scan cache so we don't re-resolve the same show's rating (and re-hit
# TMDb/OMDb) for every single episode.
_show_rating_cache = {}


def _resolve_tv_rating(show_key):
    if show_key in _show_rating_cache:
        return _show_rating_cache[show_key]
    try:
        show_meta = get_metadata(show_key)
        rating = get_content_rating(show_meta, "tv")
    except Exception:
        log.exception("Rating lookup failed for show %s", show_key)
        rating = None
    _show_rating_cache[show_key] = rating
    return rating


def process_rating_key(rating_key, plex_type, source="webhook"):
    """
    Shared pipeline: fetch metadata, resolve rating, move file(s), log the
    result. Used by both the webhook handler and full-library scans so
    behavior and history logging stay consistent regardless of trigger.
    """
    media_type = TYPE_MAP.get(plex_type)
    if not media_type:
        return {"status": "skipped", "reason": f"unsupported type '{plex_type}'"}

    try:
        metadata = get_metadata(rating_key)
    except Exception as e:
        log.exception("Failed to fetch metadata for %s", rating_key)
        db.log_event(None, media_type, None, "error", f"metadata fetch failed: {e}", source)
        return {"status": "error", "message": str(e)}

    title = metadata.get("title", "unknown")
    file_paths = get_file_paths(metadata)

    if not file_paths:
        db.log_event(title, media_type, None, "skipped", "no file parts found", source)
        return {"status": "skipped", "title": title, "reason": "no file parts"}

    # TV content ratings live on the SHOW, not the episode - episodes rarely
    # carry their own Guid/rating data. Resolve the parent show's rating
    # (cached) for episodes instead of looking at the episode itself.
    if plex_type == "episode" and metadata.get("grandparentRatingKey"):
        rating = _resolve_tv_rating(metadata["grandparentRatingKey"])
    else:
        try:
            rating = get_content_rating(metadata, media_type)
        except Exception:
            log.exception("Rating lookup failed for %s", title)
            rating = None

    moved, errors = [], []
    for fp in file_paths:
        try:
            dest = move_to_rating_folder(fp, rating, media_type)
            if dest:
                moved.append(dest)
        except Exception as e:
            log.exception("Failed to move %s", fp)
            errors.append(str(e))

    if errors and not moved:
        status = "error"
    elif moved:
        status = "dry_run" if DRY_RUN else "moved"
    else:
        status = "skipped"

    message = "; ".join(errors) if errors else ", ".join(moved)
    db.log_event(title, media_type, rating, status, message, source,
                 rating_key=rating_key, plex_type=plex_type)

    return {"status": status, "title": title, "rating": rating, "moved": moved, "errors": errors}
