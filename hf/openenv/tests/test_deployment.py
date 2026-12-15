"""Source-integrity boundaries for the optional container export."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from build_deployment import read_source
from verify_container import verify_sources


class DeploymentSourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "snapshot"
        self.root.mkdir()
        data = b"public source fixture\n"
        (self.root / "module.py").write_bytes(data)
        self.manifest = {
            "working_tree_dirty": False,
            "files": [
                {
                    "path": "module.py",
                    "bytes": len(data),
                    "sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
                }
            ],
        }
        self.save_manifest()

    def save_manifest(self):
        (self.root / "deployment-manifest.json").write_text(json.dumps(self.manifest))

    def test_exact_source_inventory_verifies(self):
        self.assertEqual(verify_sources(self.root), self.manifest)

    def test_same_length_source_substitution_is_rejected(self):
        data = (self.root / "module.py").read_bytes().replace(b"public", b"secret")
        (self.root / "module.py").write_bytes(data)
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            verify_sources(self.root)

    def test_unlisted_source_file_is_rejected(self):
        (self.root / "unreviewed.py").write_text("pass\n")
        with self.assertRaisesRegex(ValueError, "unreviewed source"):
            verify_sources(self.root)

    def test_missing_source_file_is_rejected(self):
        (self.root / "module.py").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            verify_sources(self.root)

    def test_noncanonical_or_escaping_members_are_rejected(self):
        for name in ("../outside", "/etc/passwd", "nested//module.py", "./module.py"):
            with self.subTest(name=name):
                self.manifest["files"][0]["path"] = name
                self.save_manifest()
                with self.assertRaisesRegex(ValueError, "unsafe"):
                    verify_sources(self.root)

    def test_duplicate_members_are_rejected(self):
        self.manifest["files"].append(self.manifest["files"][0].copy())
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify_sources(self.root)

    def test_symlinked_import_cannot_replace_recorded_source(self):
        external = self.root.parent / "external.py"
        external.write_bytes((self.root / "module.py").read_bytes())
        (self.root / "module.py").unlink()
        (self.root / "module.py").symlink_to(external)
        with self.assertRaisesRegex(ValueError, "symlinked"):
            verify_sources(self.root)
        with self.assertRaisesRegex(ValueError, "symlink"):
            read_source(self.root, "module.py")

    def test_uncommitted_snapshot_is_not_qualified(self):
        self.manifest["working_tree_dirty"] = True
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "committed snapshot"):
            verify_sources(self.root)


if __name__ == "__main__":
    unittest.main()
