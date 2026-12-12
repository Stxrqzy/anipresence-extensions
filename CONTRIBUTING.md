# Contributing an extension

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

The generated PR workflow has read-only permissions, no signing secrets and no
pull_request_target trigger. It never executes scripts from the extension.
Signing/publishing must run separately from a reviewed protected branch in a
protected environment, with maintainer approval and an independently pinned key.
