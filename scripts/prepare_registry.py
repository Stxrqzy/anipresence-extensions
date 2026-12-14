"""Build creative data and preflight unsigned releases against verified Pages state."""
import argparse
import hashlib
import sys
import time
from pathlib import Path

from anipresence_sdk.packages import MAX_ARCHIVE
from anipresence_sdk.trust import MAX_REGISTRY
from anipresence_sdk.validation import canonical, read_json, version

# -I excludes the script directory. Only add the protected tooling checkout;
# contribution paths are always data, never Python import roots.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_registry import (BASE_URL, CHANNELS, CREATIVE, KINDS, check_history,
                              check_publisher, creative_identity, read_regular, require)


def desktop_codec(desktop):
    sys.path.insert(0, str(desktop.resolve(strict=True)))
    from src.core import creative
    require(Path(creative.__file__).resolve() == desktop.resolve() / "src/core/creative.py",
            "Creative validator must come from the pinned desktop checkout")
    return creative


def directories(root, *, placeholder=False):
    require(not root.is_symlink() and root.is_dir(), "Expected directory: " + root.name)
    for entry in sorted(root.iterdir()):
        if placeholder and entry.name == ".gitkeep":
            require(not read_regular(entry, 8).strip(), "Nonempty placeholder")
            continue
        require(not entry.is_symlink() and entry.is_dir(), "Unexpected entry: " + entry.name)
        yield entry


def read_revocations(source):
    items = read_json(read_regular(source / "creative-revocations.json", MAX_REGISTRY), MAX_REGISTRY)
    require(isinstance(items, list) and len(items) <= 2000, "Invalid creative revocation list")
    revoked = set()
    for item in items:
        require(isinstance(item, dict) and set(item) == {"id", "version", "reason"}
                and isinstance(item["reason"], str) and 1 <= len(item["reason"]) <= 1000,
                "Invalid creative revocation")
        creative_identity(item["id"])
        if item["version"] != "*":
            version(item["version"])
        key = item["id"], item["version"]
        require(key not in revoked, "Duplicate creative revocation")
        revoked.add(key)
    return items, revoked


def build_creative(source, output, sequence, codec):
    require(not source.is_symlink() and source.is_dir(), "Invalid source")
    require(1 <= sequence <= 2**53 - 1, "Invalid creative sequence")
    mapping = read_json(read_regular(source / "creative-publishers.json", MAX_REGISTRY), MAX_REGISTRY)
    require(isinstance(mapping, dict) and set(mapping) == {"schema", "publishers"}
            and type(mapping["schema"]) is int and mapping["schema"] == 1
            and isinstance(mapping["publishers"], dict) and len(mapping["publishers"]) <= 2000,
            "Invalid creative publisher mapping")
    owners = mapping["publishers"]
    revocations, revoked = read_revocations(source)
    reserved = {(p["kind"], p["id"]) for p in codec.builtins()}
    output.mkdir()
    records = []
    seen = set()
    count = 0
    for kind in directories(source / "creative"):
        require(kind.name in KINDS, "Unsupported creative kind: " + kind.name)
        for slug in directories(kind, placeholder=True):
            identity = kind.name + "-" + slug.name
            creative_identity(identity)
            require((kind.name, slug.name) not in reserved, "Reserved built-in: " + identity)
            check_publisher(owners.get(identity))
            for release in directories(slug):
                count += 1
                require(count <= 2000, "Too many creative versions")
                version(release.name)
                require({p.name for p in release.iterdir()} == {"content.apcontent"},
                        "Each version must contain only content.apcontent")
                package = codec.decode(read_regular(release / "content.apcontent", MAX_ARCHIVE))
                require((package["kind"], package["id"], package["version"]) ==
                        (kind.name, slug.name, release.name), "Creative path and package disagree")
                require(package["publisher"] == owners[identity], "Creative publisher mismatch")
                seen.add(identity)
                if (identity, release.name) in revoked or (identity, "*") in revoked:
                    continue
                data = codec.encode(package)
                require(0 < len(data) <= MAX_ARCHIVE, "Oversized creative package")
                filename = f"{identity}-{release.name}.apcontent"
                with (output / filename).open("xb") as stream:
                    stream.write(data)
                records.append({"id": identity, "version": release.name, "publisher": owners[identity],
                                "url": BASE_URL + filename, "size": len(data),
                                "sha256": hashlib.sha256(data).hexdigest()})
    require(set(owners) == seen, "Creative publisher mapping must match submitted IDs")
    issued = int(time.time())
    payload = {"schema": 1, "sequence": sequence, "channel": "stable", "issued": issued,
               "expires": issued + 30 * 86400, "packages": records, "revocations": revocations}
    raw = canonical(payload)
    # Include space for the SDK's envelope and newline in the wire-size check.
    envelope = {"payload": payload, "key_id": "anipresence-registry-v1", "signature": "A" * 88}
    require(len(canonical(envelope)) + 1 <= MAX_REGISTRY, "Creative catalogue too large")
    (output / "payload.json").write_bytes(raw + b"\n")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("site", type=Path)
    parser.add_argument("catalogue", choices=CHANNELS)
    parser.add_argument("--sequence", type=int, help="Required when preparing to sign")
    parser.add_argument("--desktop", type=Path, help="Pinned desktop checkout for creative validation")
    args = parser.parse_args()
    if args.catalogue == CREATIVE:
        if not args.desktop:
            parser.error("Creative builds require --desktop")
        candidate = build_creative(args.source, args.output, 1 if args.sequence is None else args.sequence,
                                   desktop_codec(args.desktop))
    else:
        candidate = read_json(read_regular(args.output / "payload.json", MAX_REGISTRY), MAX_REGISTRY)
    check_history(args.output, args.site, args.catalogue, candidate, sequence=args.sequence)
    print(f"Checked {args.catalogue}: {len(candidate['packages'])} packages")
