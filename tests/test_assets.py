"""Tests sans accès réseau des validations des ressources graphiques."""

import hashlib
import unittest
from scripts.prepare_assets import git_blob, manifest, validate_svg


class AssetTests(unittest.TestCase):
    def test_git_blob(self):
        self.assertEqual(git_blob(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_svg_local(self):
        validate_svg(
            b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 L1 1" fill="url(#a)"/></svg>'
        )

    def test_svg_external(self):
        for content in [
            b'<script/>',
            b'<image href="https://example.org/a"/>',
            b'<path onclick="x()"/>',
            b'<style>@import "https://example.org/a";</style>',
            b'<path fill="url(https://example.org/a)"/>',
        ]:
            with self.subTest(content=content), self.assertRaises(ValueError):
                validate_svg(b'<svg xmlns="http://www.w3.org/2000/svg">' + content + b'</svg>')

    def test_svg_doctype(self):
        with self.assertRaises(ValueError):
            validate_svg(b'<!DOCTYPE svg><svg xmlns="http://www.w3.org/2000/svg"/>')

    def test_manifest(self):
        self.assertEqual(
            manifest({"a": b"data"})["files"]["a"]["sha256"], hashlib.sha256(b"data").hexdigest()
        )
        self.assertNotEqual(manifest({"a": b"data"}), manifest({"a": b"other"}))
