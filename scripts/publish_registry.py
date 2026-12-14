"""Publish only independently verified, immutable registry data; never sign."""
import argparse
import base64
import hashlib
import re
from pathlib import Path

from anipresence_sdk.trust import ID, verify, MAX_REGISTRY
from anipresence_sdk.packages import MAX_ARCHIVE
from anipresence_sdk.validation import ValidationError, read_json, version

KEYS = {"anipresence-registry-v1": base64.b64decode(
    "XHN9TJzMrzS6q3mcei3DWBYHF2+/XBjNp8JoNicxnFg=", validate=True)}
BASE_URL = "https://stxrqzy.github.io/anipresence-extensions/packages/"
CREATIVE = "creative-stable"
CHANNELS = {"stable": "stable", "preview": "preview", CREATIVE: "stable"}
KINDS = {"theme", "preset", "layout"}


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def read_regular(path, limit):
    require(not path.is_symlink() and path.is_file(), "Expected regular file: " + path.name)
    require(path.stat().st_size <= limit, "File exceeds limit: " + path.name)
    return path.read_bytes()


def creative_identity(identity):
    require(isinstance(identity, str) and ID.fullmatch(identity), "Invalid creative record ID")
    kind, _, slug = identity.partition("-")
    require(kind in KINDS and 3 <= len(slug) <= 57 and not slug.startswith("local-")
            and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug),
            "Expected kind-prefixed creative record ID with non-local slug")
    return kind, slug


def check_publisher(publisher):
    require(isinstance(publisher, str) and ID.fullmatch(publisher) and len(publisher) <= 39
            and "--" not in publisher and not publisher.endswith("-") and publisher != "local",
            "Expected a lowercase GitHub publisher compatible with the SDK")


def checked_catalogue(path, catalogue, allow_expired=False):
    raw = read_regular(path, MAX_REGISTRY)
    payload = verify(raw, KEYS, allow_expired=allow_expired)["payload"]
    require(payload["channel"] == CHANNELS[catalogue], "Catalogue channel mismatch")
    return raw, payload


def checked_package(directory, catalogue, record):
    identity = record["id"]
    require(ID.fullmatch(identity), "Invalid package ID")
    version(record["version"])
    extension = ".apcontent" if catalogue == CREATIVE else ".apext"
    filename = identity + "-" + record["version"] + extension
    require(record["url"] == BASE_URL + filename, "Unexpected package URL: " + filename)
    data = read_regular(directory / filename, MAX_ARCHIVE)
    require(len(data) == record["size"] and hashlib.sha256(data).hexdigest() == record["sha256"],
            "Package digest or size mismatch: " + filename)
    if catalogue == CREATIVE:
        kind, slug = creative_identity(identity)
        check_publisher(record["publisher"])
        package = read_json(data, MAX_ARCHIVE)
        require((package["kind"], package["id"], package["version"], package["publisher"]) ==
                (kind, slug, record["version"], record["publisher"]), "Creative identity mismatch")
    return filename, data


def check_history(incoming, site, catalogue, payload, *, sequence=None, signed_raw=None):
    """Shared, read-only preflight. Only publish() may write after signature verification."""
    require(payload["channel"] == CHANNELS[catalogue], "Catalogue channel mismatch")
    if sequence is not None:
        require(payload["sequence"] == sequence, "Requested sequence mismatch")
    require(not incoming.is_symlink() and incoming.is_dir(), "Invalid input directory")
    require(not site.is_symlink() and (not site.exists() or site.is_dir()), "Invalid site directory")
    package_dir = site / "packages"
    require(not package_dir.is_symlink() and (not package_dir.exists() or package_dir.is_dir()),
            "Invalid package directory")
    revoked = {(r["id"], r["version"]) for r in payload["revocations"]}
    owners = {}
    if catalogue == CREATIVE:
        for identity, _ in revoked:
            creative_identity(identity)
        for record in payload["packages"]:
            identity = record["id"]
            require(owners.setdefault(identity, record["publisher"]) == record["publisher"],
                    "Inconsistent creative publisher")
            require((identity, record["version"]) not in revoked and (identity, "*") not in revoked,
                    "Cannot publish revoked content")
    retained = {(r["id"], r["version"]) for r in payload["packages"]} | revoked
    for name in CHANNELS:
        old_path = site / (name + ".json")
        if old_path.exists() or old_path.is_symlink():
            old_raw, old = checked_catalogue(old_path, name, allow_expired=True)
            if name == catalogue:
                if sequence is not None:
                    require(sequence >= old["sequence"], "Catalogue rollback rejected")
                    if sequence == old["sequence"]:
                        require(signed_raw == old_raw, "Sequence already used for different catalogue")
                for item in old["revocations"]:
                    require((item["id"], item["version"]) in revoked, "Revocation removed")
            for record in old["packages"]:
                checked_package(package_dir, name, record)
                if name == catalogue == CREATIVE:
                    identity = record["id"]
                    require(owners.get(identity, record["publisher"]) == record["publisher"],
                            "Creative publisher changed")
                    require((identity, record["version"]) in retained
                            or (identity, "*") in revoked, "Creative version removed without revocation")
    # Bound memory: recheck bytes when copying instead of retaining all packages.
    for record in payload["packages"]:
        filename, data = checked_package(incoming, catalogue, record)
        dest = package_dir / filename
        if dest.exists() or dest.is_symlink():
            require(read_regular(dest, MAX_ARCHIVE) == data, "Immutable version conflict: " + filename)


def publish(incoming, site, catalogue, sequence):
    require(catalogue in CHANNELS, "Unsupported catalogue")
    raw, payload = checked_catalogue(incoming / (catalogue + ".json"), catalogue)
    check_history(incoming, site, catalogue, payload, sequence=sequence, signed_raw=raw)
    # Publish only explicitly verified files. Never copy evidence or raw input paths.
    package_dir = site / "packages"
    package_dir.mkdir(parents=True, exist_ok=True)
    for record in payload["packages"]:
        filename, data = checked_package(incoming, catalogue, record)
        dest = package_dir / filename
        if not dest.exists():
            with dest.open("xb") as stream:
                stream.write(data)
    (site / (catalogue + ".json")).write_bytes(raw)
    print(f"Verified {catalogue} sequence {sequence}: {len(payload['packages'])} packages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("incoming", type=Path)
    parser.add_argument("site", type=Path)
    parser.add_argument("channel", choices=CHANNELS)
    parser.add_argument("sequence", type=int)
    args = parser.parse_args()
    publish(args.incoming, args.site, args.channel, args.sequence)
