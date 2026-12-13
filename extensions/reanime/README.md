# Re:ANIME

Unofficial AniPresence extension for [Re:ANIME](https://reanime.cz/home).

It recognizes Re:ANIME watch pages (`/watch/<slug>?ep=<label>`), extracts the
series title, episode label and AniList ID, and reads playback from the
embedded FlixCloud player on `flixcloud.cc`.

## Install locally

1. Open AniPresence 4.0+, enable **Developer mode** and import this folder in
   Developer Studio (or install the built `.apext` package).
2. Explicitly enable **Re:ANIME** under Installed.
3. Open a Re:ANIME watch page and start playback. The desktop detection
   diagnostics should show the source as an Extension browser.

## Detection

- Domains: `reanime.cz` (watch pages), `flixcloud.cc` (embedded player).
- Capabilities: `anime.detect`, `metadata.read`, `player.read`.
- Title: `partOfSeries.name` from the page's Schema.org `TVEpisode` JSON-LD,
  with a document-title fallback and a watch-slug fallback.
- Episode: the `ep` query value, which stays correct when Re:ANIME switches
  episodes without a full page load. Falls back to the document title and then
  to `episodeNumber` in the JSON-LD.
- AniList ID: parsed from the AniList CDN cover in the JSON-LD (`bx<id>`).
  Re:ANIME does not put the AniList ID in its watch URL, and not every title
  has an AniList cover, so identification falls back to the series title.
- Player: the first `<video>` element reporting bounded playback state inside
  the `flixcloud.cc` iframe.

Only `/watch/` paths (including locale-prefixed `/it/watch/` and `/si/watch/`)
are evaluated. Anime detail pages such as `/anime/<slug>` are intentionally
ignored.

## Validate and package

```powershell
python -m anipresence_sdk validate . --json
python -m anipresence_sdk test . --json
python -m anipresence_sdk build . --output reanime.apext --json
```

The fixtures in `fixtures/` are synthetic except for public Re:ANIME URL,
title and cover shapes. They cover a normal episode, SPA episode changes with
stale JSON-LD, a locale-prefixed watch page, decimal episodes, a title-only
fallback, a watch page without an episode query, a title without an AniList
cover, an anime detail page and an unrelated domain.

## Live verification

Checked against live Re:ANIME watch pages on 2026-12-13:

- Watch URLs use `/watch/<slug>?ep=<label>` and update the document title and
  player iframe when switching episodes client-side.
- The page publishes a Schema.org `TVEpisode` JSON-LD block whose series name
  and AniList cover remain stable across episode changes; `episodeNumber` can
  lag behind the URL after an SPA navigation, so the URL query is preferred.
- The live player iframe was on `flixcloud.cc` and exposed a playing `<video>`.
- The bridge SDK collection plan read the player position and duration through
  the declared embedded domain.

Re:ANIME can rename domains, change its watch URL shape or move the player.
This extension is data-only and is not affiliated with Re:ANIME or AniPresence.

## License

MIT. See `LICENSE.txt`.
