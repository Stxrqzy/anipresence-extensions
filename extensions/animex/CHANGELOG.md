# Changelog

## 1.0.0

- Initial AnimeX detector for `/watch/` pages.
- Extracts series title, episode label and AniList ID from the document title
  and canonical watch URL, with URL-slug title fallback.
- Reads playback from the `plyr.animex.one` player iframe.
- Adds synthetic fixtures for movies, seasons, decimal episodes, numeric titles,
  anime info pages and unrelated domains.
