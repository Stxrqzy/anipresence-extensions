# Changelog

## 1.0.0

- Initial Re:ANIME detector for `/watch/` pages and locale-prefixed variants.
- Extracts the series title from Schema.org `partOfSeries.name`, with document
  title and watch-slug fallbacks.
- Reads the episode from the `ep` query so client-side episode changes are
  tracked correctly, with title and JSON-LD fallbacks.
- Reads the AniList ID from the AniList CDN cover in the JSON-LD when present.
- Reads playback from the `flixcloud.cc` player iframe.
- Adds synthetic fixtures for normal, SPA, locale-prefixed, decimal, fallback
  and negative cases.
