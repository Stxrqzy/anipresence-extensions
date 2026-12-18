"""Run with python -I scripts/test_registry.py <pinned desktop checkout>."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from anipresence_sdk.validation import ValidationError, canonical

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_registry import build_creative, desktop_codec
from publish_registry import BASE_URL, CREATIVE, KEYS, MAX_ARCHIVE, check_history, publish
from renewal import check_expiry


class RegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "contributions"
        (self.source / "creative").mkdir(parents=True)
        self.site = self.root / "site"
        self.owners = {}
        self.revocations([])
        self.theme = self.add("theme")

    def revocations(self, items):
        (self.source / "creative-revocations.json").write_bytes(canonical(items))

    def add(self, kind, slug="moon-light", version="1.0.0"):
        item = next(p for p in codec.builtins() if p["kind"] == kind)
        item.update(id=slug, version=version, publisher="night-owl")
        self.owners[f"{kind}-{slug}"] = item["publisher"]
        (self.source / "creative-publishers.json").write_bytes(
            canonical({"schema": 1, "publishers": self.owners}))
        path = self.source / "creative" / kind / slug / version / "content.apcontent"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(item, indent=2), encoding="utf-8")
        return path

    def build(self, number=1):
        folder = self.root / str(number)
        payload = build_creative(self.source, folder, number, codec)
        # Tests never sign. Exercise the real SDK schema with just the Ed25519
        # primitive mocked in specific tests; reject this envelope normally.
        envelope = {"payload": payload, "key_id": next(iter(KEYS)), "signature": ""}
        (folder / "creative-stable.json").write_bytes(canonical(envelope))
        return folder, payload

    def test_all_kinds_and_versions_are_canonical(self):
        self.add("theme", version="1.0.1")
        self.add("preset")
        self.add("layout")
        folder, payload = self.build()
        self.assertEqual(len(payload["packages"]), 4)
        self.assertEqual(payload["channel"], "stable")
        self.assertEqual(payload["expires"] - payload["issued"], 30 * 86400)
        for record in payload["packages"]:
            name = f"{record['id']}-{record['version']}.apcontent"
            data = (folder / name).read_bytes()
            item = codec.decode(data)
            self.assertEqual(data, codec.encode(item))
            self.assertEqual(record["id"], item["kind"] + "-" + item["id"])
            self.assertEqual(record["url"], BASE_URL + name)
            self.assertEqual(record["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(record["size"], len(data))

    def test_fail_closed_without_a_real_signature(self):
        folder, _ = self.build()
        with self.assertRaisesRegex(ValidationError, "signature"):
            publish(folder, self.site, CREATIVE, 1)
        self.assertFalse(self.site.exists())

    def test_desktop_validation_and_source_identity(self):
        original = json.loads(self.theme.read_bytes())
        for number, change in enumerate(({"data": {}}, {"id": "other-id"}, {"version": "2.0.0"},
                                         {"publisher": "someone-else"}, {"script": "unexpected"}), 1):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.theme.write_bytes(canonical(original | change))
                self.build(number)
        self.theme.write_bytes(b" " * (MAX_ARCHIVE + 1))
        with self.assertRaisesRegex(ValidationError, "limit"):
            self.build(6)

    def test_reserved_builtin_and_length(self):
        reserved = next(item for item in codec.builtins() if item["kind"] == "layout")
        self.add("layout", reserved["id"])
        with self.assertRaisesRegex(ValidationError, "Reserved"):
            self.build()
        self.add("layout", "a" * 58)
        with self.assertRaisesRegex(ValidationError, "record ID"):
            self.build(2)

    def test_no_extra_files_or_linked_data(self):
        extra = self.theme.with_name("extra.py")
        extra.write_text("not a package")
        with self.assertRaisesRegex(ValidationError, "only content"):
            self.build()
        extra.unlink()
        real = self.theme.rename(self.root / "real")
        try:
            self.theme.symlink_to(real)
        except OSError:
            self.skipTest("Filesystem does not allow symlinks")
        with self.assertRaisesRegex(ValidationError, "regular file"):
            self.build(2)

    def test_missing_or_invalid_publisher_mapping(self):
        for index, publisher in enumerate((None, "a" * 40, "a--b", "User", "a-b-", "local"), 1):
            owners = {} if publisher is None else {"theme-moon-light": publisher}
            (self.source / "creative-publishers.json").write_bytes(
                canonical({"schema": 1, "publishers": owners}))
            with self.subTest(publisher=publisher), self.assertRaisesRegex(ValidationError, "publisher"):
                self.build(index)

    @patch("anipresence_sdk.trust.Ed25519PublicKey")
    def test_coexistence_sequence_immutability_and_renewal(self, _):
        folder, payload = self.build()
        (folder / "stable.json").write_bytes(canonical({
            "payload": payload | {"sequence": 42, "packages": []},
            "key_id": next(iter(KEYS)), "signature": ""}))
        publish(folder, self.site, "stable", 42)
        stable = (self.site / "stable.json").read_bytes()
        publish(folder, self.site, CREATIVE, 1)
        publish(folder, self.site, CREATIVE, 1)  # exact retry
        self.assertEqual((self.site / "stable.json").read_bytes(), stable)
        self.assertFalse((self.site / "payload.json").exists())
        self.assertFalse(check_expiry(self.site, payload["issued"]))
        with patch("builtins.print"):  # Do not emit synthetic Actions error annotations.
            self.assertEqual(check_expiry(self.site, payload["expires"] - 7 * 86400), ["stable", CREATIVE])
        folder2, _ = self.build(2)
        publish(folder2, self.site, CREATIVE, 2)
        with self.assertRaisesRegex(ValidationError, "rollback"):
            publish(folder, self.site, CREATIVE, 1)
        self.theme.write_bytes(canonical(json.loads(self.theme.read_bytes()) | {"name": "Changed"}))
        folder3, _ = self.build(3)
        with self.assertRaisesRegex(ValidationError, "Immutable"):
            publish(folder3, self.site, CREATIVE, 3)

    @patch("anipresence_sdk.trust.Ed25519PublicKey")
    def test_revocations_are_sticky_and_old_bytes_survive(self, _):
        folder, payload = self.build()
        publish(folder, self.site, CREATIVE, 1)
        with self.assertRaisesRegex(ValidationError, "without revocation"):
            check_history(folder, self.site, CREATIVE, payload | {"packages": []})
        self.revocations([{"id": "theme-moon-light", "version": "*", "reason": "withdrawn"}])
        folder2, payload2 = self.build(2)
        self.assertFalse(payload2["packages"])
        publish(folder2, self.site, CREATIVE, 2)
        self.assertEqual(len(list((self.site / "packages").glob("*.apcontent"))), 1)
        with self.assertRaisesRegex(ValidationError, "Revocation removed"):
            check_history(folder, self.site, CREATIVE, payload)

    def test_misdirected_urls_and_tampering(self):
        folder, payload = self.build()
        record = payload["packages"][0]
        with self.assertRaisesRegex(ValidationError, "URL"):
            check_history(folder, self.site, "stable", payload)
        with self.assertRaisesRegex(ValidationError, "identity"):
            check_history(folder, self.site, CREATIVE,
                          payload | {"packages": [record | {"publisher": "other"}]})
        next(folder.glob("*.apcontent")).write_bytes(b"{}")
        with self.assertRaisesRegex(ValidationError, "digest"):
            check_history(folder, self.site, CREATIVE, payload)


if __name__ == "__main__":
    codec = desktop_codec(Path(sys.argv.pop(1)))
    unittest.main()
