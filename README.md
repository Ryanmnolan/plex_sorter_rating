# Plex Rating Sorter

Listens for Plex webhooks when new media is added, looks up the movie/TV
content rating (TMDb, falling back to OMDb/IMDb), and moves the file into
`<rating>/<same relative path>` under a destination folder.

## Requirements

- **Plex Pass** (webhooks are a Plex Pass-only feature)
- A [TMDb API key](https://www.themoviedb.org/settings/api) (free)
- An [OMDb API key](https://www.omdbapi.com/apikey.aspx) (free, used as an IMDb-backed fallback)
- Your Plex token (Settings > find "X-Plex-Token" via [this guide](https://support.plex.tv/articles/204059436-finding-an-authentication-token-x-plex-token/))

## 1. Build the image

```bash
cd plex-rating-sorter
docker compose build
```

## 2. Configure

Edit `docker-compose.yml`:

- `PLEX_URL` / `PLEX_TOKEN` — how the container reaches your Plex server
- `TMDB_API_KEY` / `OMDB_API_KEY` — rating lookups
- Volume mounts — **the container-side paths must match what your Plex
  server sees for each library.** E.g. if Plex's Movies library is
  `/data/media/movies` on the Plex container, mount your Unraid share to
  that same path here (`/data/media/movies:/data/media/movies`), then set
  `MOVIE_LIBRARY_PATH` to match. This is what lets the sorter compute
  "this file's path relative to its library root" correctly.
- Leave `DRY_RUN=true` the first time — it logs what it *would* move
  without touching anything.

## 3. Run it

```bash
docker compose up -d
```

### On Unraid specifically

Easiest path: install the **Docker Compose Manager** plugin (via Community
Applications) and point it at this folder. Alternatively, build the image
locally (`docker build -t plex-rating-sorter .`) and add it manually
through Unraid's Docker tab using "Add Container", replicating the same
env vars and volume mappings from the compose file.

## 4. Point Plex at it

In Plex: **Settings > Webhooks > Add Webhook**, and enter:

```
http://<unraid-ip>:5000/webhook
```

## 5. Open the dashboard

```
http://<unraid-ip>:5000
```

Shows live scan progress, a rating breakdown, and a history table of every
file processed (moved / dry run / skipped / error), with filter tabs.

## 6. Sort your existing library (first-time scan)

New media added after setup gets sorted automatically via the webhook, but
existing files need a one-time pass. On the dashboard, pick which libraries
to include and click **Run full scan** — it walks every movie and every
episode of every show, resolving ratings and moving files, with a live
progress bar. You can also trigger it directly:

```bash
curl -X POST http://<unraid-ip>:5000/api/scan -H "Content-Type: application/json" -d '{}'
```

Leave `DRY_RUN=true` for this first run so you can check the dashboard's
Activity log for what it *would* move before committing to it. Once it
looks right, set `DRY_RUN=false`, restart the container, and run the scan
again (or just let the webhook handle new items from here).

## 7. Test the webhook path

Add a new movie or episode to your library and watch either the dashboard
Activity log or:

```bash
docker logs -f plex-rating-sorter
```

## Rating folders

Movies land in folders named after MPAA ratings (`G`, `PG`, `PG-13`, `R`,
`NC-17`), TV shows/episodes in TV Parental Guideline folders (`TV-Y`,
`TV-G`, `TV-PG`, `TV-14`, `TV-MA`). Anything unresolvable lands in `NR`
(configurable via `UNKNOWN_RATING_FOLDER`).

## Notes / limitations

- Only reacts to the `library.new` Plex webhook event.
- TV ratings are looked up per-show, so all episodes of a show should land
  in the same rating folder consistently.
- If a lookup fails for both TMDb and OMDb, the file goes to the `NR`
  folder rather than being skipped — check logs periodically for these.
- `shutil.move` is used, so moves across filesystems/shares work but are
  a copy+delete under the hood (slower for large files than a same-disk
  rename).
