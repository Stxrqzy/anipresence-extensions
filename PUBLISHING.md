# Registry publishing operations

The signing workflow does not deploy to Pages. The separate **Publish signed registry to Pages** workflow accepts a successful main-branch signing run ID, channel and sequence. It verifies the independently configured public key, the signed catalogue, all referenced package hashes and sizes, channel and sequence, and exact package URLs before deployment. No signing private key is used by the publisher.

The `registry-published` branch stores the site under `site/`. Do not edit this branch manually, delete it, or force-push it. Protect it against deletion and force pushes without requiring pull requests or status checks on that branch: the workflow needs fast-forward writes. Restrict Pages deployment to main. Publication runs are serialized. The same exact signed catalogue may be retried after a deployment failure; a different catalogue with the same or lower sequence is rejected. Package filenames are immutable across both channels and old files are retained. The branch is public and must contain no secrets.

## Catalogue selection

| Workflow `channel` | Signed file | Payload channel | Package files |
| --- | --- | --- | --- |
| `stable` | `stable.json` | `stable` | `<id>-<version>.apext` |
| `preview` | `preview.json` | `preview` | `<id>-<version>.apext` |
| `creative-stable` | `creative-stable.json` | `stable` | `<kind>-<id>-<version>.apcontent` |

Each file has an **independent** sequence. All use SDK `trust.verify` and the
existing `anipresence-registry-v1` key. Use
`https://stxrqzy.github.io/anipresence-extensions/packages/` as the exact
`ANIPRESENCE_PACKAGE_BASE_URL`. The creative builder fixes this URL in code.
Its public catalogue is
`https://stxrqzy.github.io/anipresence-extensions/creative-stable.json`.

## First creative publication

1. Land the protected `scripts/` tooling and empty creative source tree before
   enabling the new workflow steps. PR validation checks out tools from the
   **base SHA**, never the PR. Set `ANIPRESENCE_SDK_REF` to a reviewed full
   desktop SHA with the SDK, `src/core/creative.py` and its imports. CI uses
   a separate checkout for `src` because pip installs only the SDK. Keep
   Python 3.12 and the pinned Qt image decoder consistent between builds.
2. Check `registry-published:site/`, existing sequences and the protected
   `extension-signing` owner's approval rules. Dispatch **Rebuild and sign an
   approved registry** on main with `creative-stable`, the approved full main
   commit and sequence `1` only if never previously published. Review the
   source and publisher proofs before approving the environment. Signing
   rebuilds from source with main's pinned tooling and no PR artifacts.
3. Inspect `signed-registry-creative-stable-<sequence>`. Dispatch **Publish
   signed registry to Pages** on main with the signing run ID, the same
   selection and sequence. Verify the public catalogue and package URLs;
   check the existing extension files and catalogue remain available.

## Pages prerequisites

1. Enable Pages with GitHub Actions as the source.
2. Review and merge the publishing workflow.
3. Run it from main with a successful signing run ID, channel and sequence.
4. Check that the Pages deployment succeeded and inspect the public catalogue.

## Updates and renewal

Review and merge extension changes on main, then run the signing workflow with the approved commit and a strictly higher sequence for the channel. Publish the resulting artifact using its run ID. Renew every channel before its 30-day validity period ends, even if nothing changed. Signing and renewal remain manually approved; do not bypass the signing environment. Publish within the artifact retention window (14 days). Keep a record of the last sequence for each channel. Do not reset state. If a publish fails after the state commit, retry the same signed artifact and sequence. Older package files are preserved for availability, but client installation authority is governed by the current signed catalogue and revocations, not merely by file retention.

The read-only **Catalogue renewal reminder** runs daily at 09:23 UTC and
can also be dispatched manually. It checks persisted signatures and reports
failure when a published catalogue has seven days or less remaining, including
expired catalogues. Enable Actions failure notifications for the owner and
verify the actual Pages deployment after each release. This job has no
signing environment and cannot renew, publish or create issues.

## Revocations and preflight

Append `{"id":"theme-moon-light","version":"1.0.0","reason":"withdrawn"}`
to `creative-revocations.json` or use `"*"` for every version. Keep every
previous `(id, version)` entry; publish a higher sequence. Revoked creative
records are omitted, retained files stay immutable, and removing a listed
version requires revocation. The extension channels use `revocations.json`.
Both the pre-sign check and the publisher reject removed revocations,
reused sequences with different bytes and changed package bytes. The publisher
allows an exact signed retry, including after a failed Pages deployment.

For local unsigned checks, use a Python 3.12 virtual environment, a separate
reviewed desktop checkout at `../desktop` and the existing `registry-published`
checkout at `../state`. Use a new output directory:

```sh
python -I -m pip install ../desktop PySide6-Essentials==6.11.1
python -I scripts/test_registry.py ../desktop
python -I scripts/prepare_registry.py . ../checked-creative ../state/site creative-stable --desktop ../desktop
python -I scripts/renewal.py ../state/site
```

## Limits

Publication does not automatically renew or garbage-collect. The creative
catalogue includes every submitted, unrevoked version; extension channels
list the current source version. A verified catalogue is not proof of live
website compatibility. Test installation, updates and revocations before release.
