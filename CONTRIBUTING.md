# Contributing to AniPresence

## Extensions

Use the [Visual builder walkthrough](https://github.com/Stxrqzy/anipresence-extension-template/blob/main/VISUAL_BUILDER.md)
or the SDK CLI. Developer Studio's **Prepare submission** creates a local
handoff. Review `SUBMISSION.md`, copy the contents of `source/` into
`extensions/<manifest-id>/` in your fork and add the ID-to-publisher mapping
to `publishers.json`. Include the digest and results in the PR. Leave the
generated archive and reports out of the extension folder.

Use Extensions for installable integrations and AniPresence Plugin SDK for the
framework. Keep fixtures synthetic or explicitly sanitized. Do not submit
cookies, bridge tokens, account credentials, private pages or copyrighted media.

1. Choose an unoccupied extension ID and a publisher identity you can prove you own.
2. Declare exact required page/embedded domains and minimum capabilities.
3. Explain aliases, extraction order, SPA behavior, player choice and limitations.
4. Include successful, no-match, unrelated-domain and relevant navigation fixtures.
5. Run validate/test/package with the reviewed SDK version and attach JSON results.
6. Explain every added permission and domain in a version's changelog.

Maintainers verify publisher ownership outside self-declared manifest strings.
Review compares package bytes/digest, permissions, compatibility, fixture scope,
license, source attribution and maintenance contact. Live-site results must be
labelled separately from deterministic tests. Download/rating metrics are never
invented.

An abandoned extension remains attributed to its original author. Ownership
transfer requires documented maintainer review and consent where available;
do not silently replace packages under someone else's identity. A malicious or
compromised version is revoked by ID/version (or ID/*) in a newer signed registry.
Revocation also blocks rollback to affected versions.

## Creative submissions

1. In AniPresence 4.2 Settings choose **Manage** for a theme, presence preset
   or dashboard layout. Customize it, **Save current as package**, preview
   and **Export**. Keep the local original. For the public copy replace
   `publisher: "local"` with your lowercase GitHub username and `local-…`
   with a new ID. The username must also fit the SDK identity format:
   3–39 characters, starting with a letter, then lowercase ASCII letters,
   digits or single interior hyphens. Maintainers independently verify ownership.
2. Use `theme`, `preset` or `layout` as the singular kind. IDs are 3–57
   characters with the same slug syntax; `<kind>-<id>` must fit 64 characters.
   Built-in IDs for the same kind and the `local-` prefix are reserved.
3. Submit one UTF-8 JSON file, at most 4,000,000 bytes, in each version
   folder. Use a new `major.minor.patch` version for updates, keep previous
   versions and do not include archives, links, scripts or extra files.
   The filename for the example below is
   `creative/theme/moon-light/1.0.0/content.apcontent`:

   ```json
   {
     "schema": 1, "kind": "theme", "id": "moon-light", "version": "1.0.0",
     "publisher": "night-owl", "name": "Moon Light",
     "description": "A cool blue accent for evening viewing.",
     "data": {"base": "Winter Frost", "accent": "#4aa5f0", "images": {}}
   }
   ```

4. Add `"theme-moon-light": "night-owl"` under `publishers` in
   `creative-publishers.json`. The signed record uses the prefixed ID;
   the file and directory use the unprefixed ID. Do not edit the extension
   mapping, signing workflows, revocations or generated Pages files.
5. In the PR include ownership evidence, license and artwork attribution,
   a preview or description of the result, desktop version, local checks
   and changes since the last release. Review exported images, templates
   and URLs for private or unlicensed content. The registry uses the desktop
   decoder and canonical encoder, then hashes those exact public bytes.

## Review and release

The generated PR workflow has read-only permissions, no signing secrets and no
pull_request_target trigger. It never executes scripts from the extension.
Signing/publishing must run separately from a reviewed protected branch in a
protected environment, with maintainer approval and an independently pinned key.
