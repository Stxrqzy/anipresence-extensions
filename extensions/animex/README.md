# AnimeX

Unofficial AniPresence extension for [AnimeX](https://animex.one/).

It recognizes AnimeX watch pages (`/watch/<slug>-<anilist-id>-episode-<label>`),
extracts the series title, episode label and AniList ID, and reads playback from
the AnimeX player iframe on `plyr.animex.one`.

## Install locally

1. Open AniPresence 4.0+, enable **Developer mode** for your account and import
   this folder in Developer Studio (or install the built `.apext` package).
2. Explicitly enable **AnimeX** under Installed.
3. Open an AnimeX watch page and start playback. The desktop detection
   diagnostics should show the source as an Extension browser.

## Detection

- Domains: `animex.one` (watch pages), `plyr.animex.one` (embedded player).
- Capabilities: `anime.detect`, `player.read`.
- Title: document title before the trailing `Episode <label>` text, with a
  URL-slug fallback.
- Episode: final segment of the watch URL. Decimal and special labels are kept
  as strings.
- AniList ID: numeric ID embedded in the watch URL, so identification does not
  depend on fuzzy title matching. The title fallback remains available if AnimeX
  changes that URL shape.
- Player: the first `<video>` element reporting bounded state inside the
  `plyr.animex.one` iframe.

Anime info pages such as `/anime/<slug>` are intentionally ignored; only
`/watch/` paths are evaluated.

## Validate and package

```powershell
python -m anipresence_sdk validate . --json
python -m anipresence_sdk test . --json
python -m anipresence_sdk build . --output animex.apext --json
```

The fixtures in `fixtures/` are synthetic except for public AnimeX URL/title
shapes. They cover movies, seasons, decimal episodes, titles ending in a number,
an anime info page, and an unrelated domain.

## Live verification

Checked against live AnimeX watch pages on 2026-12-12:

- Watch page title/URL extraction produced the expected series, episode and
  AniList ID.
- The live player iframe was `plyr.animex.one` and exposed a playing `<video>`.
- The bridge SDK collection plan read the player position/duration through the
  declared embedded domain.

AnimeX can rename domains, change its watch URL shape or move the player. This
extension is data-only and is not affiliated with AnimeX or AniPresence.

## License

MIT. See `LICENSE.txt`.
