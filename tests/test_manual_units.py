"""Validate explicitly configured standalone runner units."""

import unittest

import collector
import discover


class ManualUnitTests(unittest.TestCase):
    def test_supported_units(self):
        for name in (
            "peertube_remote_runner",
            "peertube_remote_runner__2",
            "peertube-runner",
            "my-runner_01",
        ):
            with self.subTest(name=name):
                config = {
                    "unit": name + ".service",
                    "instance": "https://video.example.org",
                }
                self.assertEqual(collector.validate_config(config), config)
                self.assertEqual(discover.manifest([config])["runners"][0]["id"], name)

    def test_unsafe_units(self):
        for name in (
            "../runner",
            "/tmp/runner",
            "-runner",
            "runner name",
            "runner@instance",
            "runner%20",
            "runner.name",
            "runner\\name",
            "runner\n",
            "peertube_remote_runner__12345678901",
            "peertube_remote_runner__abc",
            "r" * 129,
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                collector.validate_config(
                    {
                        "unit": name + ".service",
                        "instance": "https://video.example.org",
                    }
                )
