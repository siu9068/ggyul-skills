# Sources and license rules

## Candidate fields

`candidates.json` is `{"candidates": [...]}`; each row:

| Field | Meaning |
|---|---|
| `source`, `id` | Source name, and `<source>-<native id>` made safe for file names |
| `kind` | `video` or `image` |
| `title`, `creator` | HTML stripped |
| `url` | Direct file, or for `nasa` the item's `collection.json` and for `archive` its metadata URL (resolved at fetch) |
| `thumb`, `page` | Thumbnail URL, landing page for credits |
| `duration`, `width`, `height` | When the search API gives them; `null` otherwise (NASA video, archive.org) |
| `license`, `share_alike`, `license_url` | Normalised label, CC BY-SA flag, the license URL |
| `attribution` | `"<title>" by <creator>, <license> (<url>), via <source>` |
| `query` | The query that found it |

## License filter

`classify_license(name, url)` in `scripts/stock.py` keeps:

| Kept as | When the name or URL says |
|---|---|
| `CC0` | cc0, `publicdomain/zero` |
| `Public domain` | public domain, `publicdomain`, pdm, PD-* templates, NASA media |
| `CC BY <v>` | cc by, `licenses/by/` |
| `CC BY-SA <v>`, `share_alike: true` | by-sa |
| `Pexels License`, `Pixabay Content License` | rows from those APIs |

Anything with NC (non-commercial) or ND (no derivatives) is dropped, because a fitted clip is a
derivative and a published video may be commercial. Anything unrecognised is dropped too: GFDL, "All
rights reserved", a missing license, Openverse `sampling+`.

A license is what the source states. Two cases need a human look before a pick goes into a published video:

- archive.org licenses are set by the uploader. A cartoon or TV clip marked public domain may not be.
  Prefer items from collections of government or archival bodies (NARA, NASA, Prelinger).
- NASA media is not copyrighted, but NASA logos and insignia are restricted, and some items in the
  library are from partners (ESA, universities) with their own terms; the item page says so.

## Sources

| Source | Endpoint | Kinds | Notes |
|---|---|---|---|
| `wikimedia` | `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch=<q> filetype:video` (or `filetype:bitmap`) `&prop=imageinfo&iiprop=url\|size\|mime\|extmetadata&iiurlwidth=640` | both | License in `extmetadata.LicenseShortName` and `LicenseUrl`, creator in `Artist` (HTML). Video is usually ogv or webm, which ffmpeg reads. Images limited to jpeg, png, webp. Needs a User-Agent |
| `nasa` | `https://images-api.nasa.gov/search?q=<q>&media_type=video\|image&page_size=<n>` | both | No key. `href` lists the item's files; fetch takes `~large.mp4`, then `~orig.mp4` (often 200 MB or more), and for images `~orig.jpg`. Credit is `secondary_creator`, else the center |
| `archive` | `https://archive.org/advancedsearch.php?q=(<q>) AND mediatype:movies AND licenseurl:*&fl[]=identifier,title,creator,licenseurl&output=json`, then `https://archive.org/metadata/<id>` | video | Items without `licenseurl` are never returned. Fetch takes the widest `.mp4` derivative from `https://archive.org/download/<id>/<file>` |
| `openverse` | `https://api.openverse.org/v1/images/?q=<q>&license_type=commercial,modification` | image | Anonymous use is rate limited. Mostly Flickr; `width` is often 500 to 1024, too small for a full-frame 1080p still |
| `pexels` | `https://api.pexels.com/v1/videos/search?query=<q>` and `/v1/search`, header `Authorization: $PEXELS_API_KEY` | both | Fetch takes the narrowest mp4 at least 1920 wide. Not verified live here (no key) |
| `pixabay` | `https://pixabay.com/api/videos/?key=$PIXABAY_API_KEY&q=<q>` and `https://pixabay.com/api/?image_type=photo` | both | Fetch takes the `large` rendition. Not verified live here (no key) |

ESA, NOAA, the Library of Congress and similar sites state rights per item in page text rather than as a
license field, so they are not wired in. To use a file from one, add a candidate row to
`candidates.json` by hand with `"url": "file:///<absolute path>"` (or the direct https URL), its
license, creator and page, then run `fetch` on it as usual. Check its license against the table above first.
