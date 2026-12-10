"""Post the edition selected by the deployed site's rotation manifest."""

import argparse
import json
import os
import re
from datetime import date, datetime, time, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


HANDLE = "atticparadigmbot.bsky.social"
PDS = "https://bsky.social"
COLLECTION = "app.bsky.feed.post"
MAX_IMAGE = 2_000_000
TIMEOUT = 25
ALPHABET = "234567abcdefghijklmnopqrstuvwxyz"


def choose_edition(rotation, day):
    entries = rotation["paradigms"]
    offset = (day - date.fromisoformat(rotation["epoch"])).days
    return entries[offset % len(entries)]


def daily_key(day, zone):
    # Reserve one sortable AT Protocol record key per scheduled edition.
    instant = datetime.combine(day, time(0, 13), zone)
    value = (int(instant.timestamp()) * 1_000_000 << 10) | 417
    return "".join(ALPHABET[(value >> shift) & 31] for shift in range(60, -1, -5))


def xrpc(method, *, token=None, payload=None, query=None, blob=None):
    headers = {"User-Agent": "attic-paradigm-of-the-day"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if blob is not None:
        headers["Content-Type"] = "image/png"
    elif payload is not None:
        headers["Content-Type"] = "application/json"
        blob = json.dumps(payload).encode("utf-8")
    suffix = f"?{urlencode(query)}" if query else ""
    request = Request(f"{PDS}/xrpc/{method}{suffix}", data=blob, headers=headers)
    with urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response)


def record_exists(token, repo, key):
    query = {"repo": repo, "collection": COLLECTION, "rkey": key}
    try:
        xrpc("com.atproto.repo.getRecord", token=token, query=query)
    except HTTPError as error:
        details = json.load(error) if error.code == 400 else {}
        if error.code == 404 or details.get("error") == "RecordNotFound":
            return False
        raise
    return True


def fetch_image(url):
    with urlopen(url, timeout=TIMEOUT) as response:
        image = response.read(MAX_IMAGE + 1)
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image) > MAX_IMAGE:
        raise ValueError("Post images must be PNGs no larger than 2 MB.")
    return image


def post(base_url, selected_day=None, dry_run=False):
    base_url = base_url.rstrip("/")
    parsed = urlsplit(base_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.query or parsed.fragment:
        raise ValueError("Pass the public HTTPS URL for GitHub Pages, including its repository path.")

    with urlopen(f"{base_url}/rotation.json", timeout=TIMEOUT) as response:
        rotation = json.load(response)
    zone = ZoneInfo(rotation["timezone"])
    day = selected_day or datetime.now(zone).date()
    entry = choose_edition(rotation, day)
    slug = entry["slug"]
    if not re.fullmatch(r"[a-z]+-\d+", slug):
        raise ValueError("Unexpected paradigm identifier in the published rotation.")
    edition_url = f"{base_url}/paradigm/{slug}/?date={day}"
    photos = entry.get("post_images", [])
    if not 1 <= len(photos) <= 4:
        raise ValueError("The published edition must provide one to four post images.")
    for photo in photos:
        if not re.fullmatch(rf"images/{slug}-(?:desktop|post-[1-4])\.png", photo["path"]):
            raise ValueError("Unexpected image path in the published rotation.")
    intro = f"Attic Greek Paradigm of the Day\n\n{entry['lemma']} · {entry['pattern']}\n\n"
    text = intro + "View the dated edition"
    link = {
        "index": {"byteStart": len(intro.encode("utf-8")), "byteEnd": len(text.encode("utf-8"))},
        "features": [{"$type": "app.bsky.richtext.facet#link", "uri": edition_url}],
    }

    if dry_run:
        print(f"Would post to @{HANDLE}\n{text}\n{edition_url}")
        for photo in photos:
            image_url = f"{base_url}/{photo['path']}"
            fetch_image(image_url)
            print(f"Image: {image_url}")
        return

    password = os.environ.get("BLUESKY_APP_PASSWORD")
    if not password:
        raise ValueError("Set the GitHub Actions secret BLUESKY_APP_PASSWORD.")
    session = xrpc("com.atproto.server.createSession", payload={"identifier": HANDLE, "password": password})
    token, repo = session["accessJwt"], session["did"]
    key = daily_key(day, zone)
    if record_exists(token, repo, key):
        print(f"The edition for {day} is already posted.")
        return

    images = []
    for photo in photos:
        data = fetch_image(f"{base_url}/{photo['path']}")
        blob = xrpc("com.atproto.repo.uploadBlob", token=token, blob=data)["blob"]
        images.append({"image": blob, "alt": photo["alt"],
                       "aspectRatio": {"width": photo["width"], "height": photo["height"]}})
    record = {
        "$type": COLLECTION,
        "text": text,
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "facets": [link],
        "embed": {"$type": "app.bsky.embed.images", "images": images},
    }
    try:
        result = xrpc("com.atproto.repo.createRecord", token=token,
                      payload={"repo": repo, "collection": COLLECTION, "rkey": key, "record": record})
    except HTTPError as error:
        if error.code not in (400, 409) or not record_exists(token, repo, key):
            raise
        print(f"The edition for {day} is already posted.")
    else:
        print(f"Published {result['uri']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--dry-run", action="store_true", help="Check the deployed preview without signing in or posting")
    parser.add_argument("--date", type=date.fromisoformat, help="Preview a specific date in dry-run mode")
    args = parser.parse_args()
    if args.date and not args.dry_run:
        parser.error("--date requires --dry-run")
    post(args.base_url, args.date, args.dry_run)
