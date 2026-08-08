import os
import shutil
import logging
from config import (
    MOVIE_LIBRARY_PATH,
    TV_LIBRARY_PATH,
    DEST_MOVIE_PATH,
    DEST_TV_PATH,
    DRY_RUN,
    UNKNOWN_RATING_FOLDER,
)

log = logging.getLogger("mover")


def _relative_and_dest_root(file_path, media_type):
    if media_type == "movie":
        lib_root, dest_root = MOVIE_LIBRARY_PATH, DEST_MOVIE_PATH
    else:
        lib_root, dest_root = TV_LIBRARY_PATH, DEST_TV_PATH

    try:
        rel = os.path.relpath(file_path, lib_root)
    except ValueError:
        rel = os.path.basename(file_path)

    if rel.startswith(".."):
        # File isn't actually under the configured library root - fall back
        # to just the filename so we don't write outside dest_root.
        rel = os.path.basename(file_path)

    return rel, dest_root


def move_to_rating_folder(file_path, rating, media_type):
    """
    Moves file_path into dest_root/<RATING>/<same relative path it had
    under the library root>, preserving show/season subfolders.
    Returns the destination path, or None if the source didn't exist.
    """
    rating_folder = (rating or UNKNOWN_RATING_FOLDER).replace("/", "-")
    rel, dest_root = _relative_and_dest_root(file_path, media_type)
    dest_path = os.path.join(dest_root, rating_folder, rel)

    if not os.path.exists(file_path):
        log.warning("Source file does not exist, skipping: %s", file_path)
        return None

    os.makedirs(os.path.dirname(dest_path), exist_ok=True)

    if DRY_RUN:
        log.info("[DRY RUN] Would move %s -> %s", file_path, dest_path)
        return dest_path

    shutil.move(file_path, dest_path)
    log.info("Moved %s -> %s", file_path, dest_path)
    return dest_path
