import logging
import threading
import time

from plex_client import get_library_sections, get_all_items
from processor import process_rating_key

log = logging.getLogger("scan")

MOVIE_TYPE_CODE = 1
EPISODE_TYPE_CODE = 4

scan_state = {
    "running": False,
    "current": None,
    "processed": 0,
    "total": 0,
    "started_at": None,
    "finished_at": None,
    "last_error": None,
}
_scan_lock = threading.Lock()


def list_scannable_sections():
    """Movie and Show sections only, tagged with the type code used to list their items."""
    sections = get_library_sections()
    out = []
    for s in sections:
        if s.get("type") == "movie":
            out.append({"key": s["key"], "title": s["title"], "plex_type": "movie", "type_code": MOVIE_TYPE_CODE})
        elif s.get("type") == "show":
            out.append({"key": s["key"], "title": s["title"], "plex_type": "episode", "type_code": EPISODE_TYPE_CODE})
    return out


def _run(section_keys):
    try:
        sections = list_scannable_sections()
        if section_keys:
            sections = [s for s in sections if s["key"] in section_keys]

        work = []
        for s in sections:
            items = get_all_items(s["key"], s["type_code"])
            work.extend(
                (item["ratingKey"], s["plex_type"], item.get("title", "unknown"))
                for item in items
            )

        with _scan_lock:
            scan_state["total"] = len(work)
            scan_state["processed"] = 0

        for rating_key, plex_type, title in work:
            with _scan_lock:
                scan_state["current"] = title
            try:
                process_rating_key(rating_key, plex_type, source="scan")
            except Exception as e:
                log.exception("Error processing %s during scan", rating_key)
                with _scan_lock:
                    scan_state["last_error"] = str(e)
            with _scan_lock:
                scan_state["processed"] += 1

    except Exception as e:
        log.exception("Full scan failed")
        with _scan_lock:
            scan_state["last_error"] = str(e)
    finally:
        with _scan_lock:
            scan_state["running"] = False
            scan_state["finished_at"] = time.time()
            scan_state["current"] = None


def start_full_scan(section_keys=None):
    """Kicks off a background scan thread. Returns False if one is already running."""
    with _scan_lock:
        if scan_state["running"]:
            return False
        scan_state.update(
            {
                "running": True,
                "current": None,
                "processed": 0,
                "total": 0,
                "started_at": time.time(),
                "finished_at": None,
                "last_error": None,
            }
        )
    threading.Thread(target=_run, args=(section_keys,), daemon=True).start()
    return True


def get_scan_state():
    with _scan_lock:
        return dict(scan_state)
