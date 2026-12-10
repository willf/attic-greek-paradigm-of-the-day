# Attic Greek Paradigm of the Day

The home page opens the dated edition for the current calendar date in `America/Detroit`. The twelve-paradigm rotation extends in both directions from December 10, 2026. It uses civil days in the proleptic Gregorian calendar. A date a day before the first paradigm in the rotation picks the last paradigm, and adding or subtracting twelve days picks the same one.

Existing `/YYYY-MM-DD/` editions retain their original URLs. Other date paths resolve in the browser through the custom `404.html` to `/paradigm/<slug>/?date=YYYY-MM-DD`. Share the resulting URL so Bluesky can read the paradigm’s image metadata from the static file. You can also open `/?date=YYYY-MM-DD` to resolve a date. That entry point works on a plain local HTTP server without custom error pages.

The visible paradigm is a PNG with a narrower version for phones. The cards cover singular and plural forms. Each edition includes a text equivalent for screen readers and Open Graph metadata pointing to a 1200 × 630 PNG for link previews. The social card shows the singular table when the full paradigm has separate tables by number. Link to the dated edition when sharing it.

## Build locally

Run these commands from this directory. Use the deployed site’s origin when generating a release.

```sh
python3 -m pip install -r requirements.txt
python3 build.py --origin http://127.0.0.1:8765
python3 -m http.server 8765 --bind 127.0.0.1 --directory dist
```

The build uses Gentium Plus if installed in the macOS user Fonts folder, with Palatino as the fallback for Greek. Set `GREEK_FONT`, `ITALIC_FONT`, `SANS_FONT`, and `BOLD_FONT` to font paths for other environments or to override the defaults. View `/2026-12-10/` for the first edition.

The forms in `paradigms.py` were checked against Donald J. Mastronarde’s Berkeley *Ancient Greek Tutorials*. Each edition links to the corresponding collection at AtticGreek.org and to Berkeley’s earlier version. The site uses newly typeset cards. Keep the rotation order and epoch stable so previously shared URLs keep their content.
