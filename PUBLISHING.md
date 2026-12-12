# Registry publishing operations

The signing workflow does not deploy to Pages. The separate **Publish signed registry to Pages** workflow accepts a successful main-branch signing run ID, channel and sequence. It verifies the independently configured public key, the signed catalogue, all referenced package hashes and sizes, channel and sequence, and exact package URLs before deployment. No signing private key is used by the publisher.

The `registry-published` branch stores the site under `site/`. Do not edit this branch manually, delete it, or force-push it. Protect it against deletion and force pushes without requiring pull requests or status checks on that branch: the workflow needs fast-forward writes. Restrict Pages deployment to main. Publication runs are serialized. The same exact signed catalogue may be retried after a deployment failure; a different catalogue with the same or lower sequence is rejected. Package filenames are immutable across both channels and old files are retained. The branch is public and must contain no secrets.

## First publication

1. Enable Pages with GitHub Actions as the source.
2. Review and merge the publishing workflow.
3. Run it from main with a successful signing run ID, channel and sequence.
4. Check that the Pages deployment succeeded and inspect the public catalogue.

## Updates and renewal

Review and merge extension changes on main, then run the signing workflow with the approved commit and a strictly higher sequence for the channel. Publish the resulting artifact using its run ID. Renew every channel before its 30-day validity period ends, even if nothing changed. Signing and renewal remain manually approved; do not bypass the signing environment. Publish within the artifact retention window (14 days). Keep a record of the last sequence for each channel. Do not reset state. If a publish fails after the state commit, retry the same signed artifact and sequence. Older package files are preserved for availability, but client installation authority is governed by the current signed catalogue and revocations, not merely by file retention.

## Limits

This is an initial Pages publishing implementation. It does not automatically renew, garbage-collect, or add previous versions to the current signed catalogue. A verified catalogue is not proof of live website compatibility. Test installation, updates and revocations before enabling public distribution.
