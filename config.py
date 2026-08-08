import os

# --- Plex connection ---
PLEX_URL = os.environ.get("PLEX_URL", "http://localhost:32400")
PLEX_TOKEN = os.environ.get("PLEX_TOKEN", "")

# --- Rating lookup APIs ---
TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")   # https://www.themoviedb.org/settings/api
OMDB_API_KEY = os.environ.get("OMDB_API_KEY", "")   # https://www.omdbapi.com/apikey.aspx (IMDb data)

# --- Library paths AS SEEN BY THIS CONTAINER ---
# These must point at the same files Plex itself is scanning (via matching
# volume mounts), otherwise relative-path math below will be wrong.
MOVIE_LIBRARY_PATH = os.environ.get("MOVIE_LIBRARY_PATH", "/media/movies")
TV_LIBRARY_PATH = os.environ.get("TV_LIBRARY_PATH", "/media/tv")

# --- Where sorted files get moved to ---
DEST_MOVIE_PATH = os.environ.get("DEST_MOVIE_PATH", "/sorted/movies")
DEST_TV_PATH = os.environ.get("DEST_TV_PATH", "/sorted/tv")

WEBHOOK_PORT = int(os.environ.get("WEBHOOK_PORT", "5000"))

# If true, logs what WOULD happen without touching any files. Good for testing.
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"

# Folder name used when no rating could be determined
UNKNOWN_RATING_FOLDER = os.environ.get("UNKNOWN_RATING_FOLDER", "NR")
