# Attic Greek Paradigm of the Day

The home page opens the dated edition for the current calendar date in `America/Detroit`. Each edition is a standalone page at `/YYYY-MM-DD/` with its own permanent URL. The site needs only static hosting. Its schedule runs from December 10, 2026 through December 31, 2031 and repeats a curated rotation of twelve paradigms.

The visible paradigm is a PNG with a narrower version for phones. The cards cover singular and plural forms. Each edition includes a text equivalent for screen readers and Open Graph metadata pointing to a 1200 × 630 PNG for link previews. The social card shows the singular table when the full paradigm has separate tables by number. Link to the dated edition when sharing it.

## Build locally

Run these commands from this directory. Use the deployed site’s origin when generating a release.

```sh
python3 -m pip install -r requirements.txt
python3 build.py --origin http://127.0.0.1:8765
python3 -m http.server 8765 --bind 127.0.0.1 --directory dist
```

The build uses Gentium Plus if installed in the macOS user Fonts folder, with Palatino as the fallback for Greek. Set `GREEK_FONT`, `ITALIC_FONT`, `SANS_FONT`, and `BOLD_FONT` to font paths for other environments or to override the defaults. View `/2026-12-10/` for the first edition.

The forms in `paradigms.py` were checked against Donald J. Mastronarde’s Berkeley *Ancient Greek Tutorials*. Each edition links to the corresponding collection at AtticGreek.org and to Berkeley’s earlier version. The site uses newly typeset cards. Preserve the existing date assignments if you extend the schedule so previously shared URLs keep their content.
