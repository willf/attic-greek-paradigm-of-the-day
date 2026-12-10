# Attic Greek Paradigm of the Day

A static site with 108 daily editions, one for each numbered section in Donald J. Mastronarde’s six [AtticGreek.org collections](http://atticgreek.org/paradigms/paradigmsNouns.html). The cards cover singular and plural forms and retain variant forms. Finite verb forms and their infinitives and participles share an edition where the source groups them together.

The homepage switches editions at midnight in `America/Detroit`. The 108 sections were shuffled once and repeat in the order saved in `rotation.txt`. For any valid `YYYY-MM-DD` date, the site takes the number of Gregorian calendar days from December 10, 2026 modulo the size of the collection. Open `/YYYY-MM-DD/` relative to the site root or add `?date=YYYY-MM-DD` to the homepage. The browser resolves it to a permanent URL of the form `/paradigm/noun-01/?date=2026-12-10`. Share that resolved URL on Bluesky. It has a pre-rendered 1200 × 630 preview image, and the page shows the complete paradigm with a screen-reader transcript.

## GitHub Pages

1. Put this directory’s contents at the root of the GitHub repository and push to `main`, the default branch.
2. In **Settings → Pages → Build and deployment**, set **Source** to **GitHub Actions**.
3. Run **Publish GitHub Pages** from the Actions tab, or push to `main` again. The workflow uses the Pages URL supplied by GitHub, including any repository path, so no URL needs to be hardcoded.

The site build is written to `dist/`. The Pages workflow publishes the generated files on pushes to `main`.

## Daily Bluesky post

1. In the settings for `@atticparadigmbot.bsky.social`, create a Bluesky **app password**. Add it in the GitHub repository under **Settings → Secrets and variables → Actions → New repository secret** with the name `BLUESKY_APP_PASSWORD`.
2. After the site has deployed, run **Post the daily paradigm to Bluesky** from the Actions tab with **dry_run** enabled to verify the text, link, and image. Clear **dry_run** for a live manual post.

The workflow is scheduled for **12:13 a.m. Eastern** daily. It reads the published rotation and attaches that day’s dated permalink and image as a Bluesky link card. A stable record key per date prevents a rerun from creating a second post. GitHub may queue scheduled runs, and it disables schedules in public repositories after 60 days without repository activity.

## Build locally

Install Python 3.12 or newer and the dependencies, then build and serve the site from this directory.

```sh
python3 -m pip install -r requirements.txt
python3 build.py --base-url http://127.0.0.1:8765
python3 -m http.server 8765 --bind 127.0.0.1 --directory dist
```

The local server serves `/?date=YYYY-MM-DD` for date testing. GitHub Pages also serves the custom `404.html`, which handles direct date paths outside the generated directory structure.

Gentium is bundled under the SIL Open Font License for reliable polytonic Greek rendering. Linux builds also use Liberation Sans (`fonts-liberation`), and macOS builds use Arial if Liberation Sans is unavailable. The `GREEK_FONT`, `SANS_FONT`, and `BOLD_FONT` environment variables can override the font paths.

The data snapshot is `paradigms.json`. To regenerate it, install `lxml` and use `python scripts/import_tables.py SOURCE_DIRECTORY > paradigms.json` with local copies of all six source HTML files. Keep the order in `rotation.txt` stable because it determines the assignments for dated links.
