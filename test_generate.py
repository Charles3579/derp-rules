import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from generate import generate, hostname


class RuleTests(unittest.TestCase):
    def test_hostname(self):
        for invalid in (
            "com", ".com", "cn", ".cn", "192.0.2.1", "::1", "a..org",
            "-a.org", "a-.org", "a_b.org", "https://a.org", "a.org:80",
            "a" * 64 + ".org", ".".join(["a" * 63] * 4), None,
        ):
            with self.subTest(value=invalid):
                self.assertIsNone(hostname(invalid))
        self.assertEqual(hostname("A-1.Example.COM."), "a-1.example.com")

    def test_rules(self):
        data = {"Regions": {
            "1": {"Nodes": [
                {"HostName": "A.org", "IPv4": "10.0.0.10", "IPv6": "2001:db8::10"},
                {"HostName": "a.org.", "IPv4": "10.0.0.10", "IPv6": "2001:0DB8::0010"},
            ]},
            "2": {"Nodes": [
                {"HostName": "b.com", "IPv4": "10.0.0.2", "IPv6": "2001:db8::2"},
                {"HostName": ".cn", "IPv4": "::1", "IPv6": "fe80::1%en0"},
            ]},
        }}
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            generate(data, output)
            self.assertEqual((output / "HostName.txt").read_text(), "b.com\na.org\n")
            self.assertEqual((output / "IPv4.txt").read_text(), "10.0.0.2/32\n10.0.0.10/32\n")
            self.assertEqual((output / "IPv6.txt").read_text(), "2001:db8::2/128\n2001:db8::10/128\n")

    def test_empty_output(self):
        node = {"HostName": "a.org", "IPv4": "10.0.0.1", "IPv6": "::1"}
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "rules"
            for field in node:
                data = {"Regions": {"1": {"Nodes": [{**node, field: "none"}]}}}
                with self.assertRaises(ValueError):
                    generate(data, output)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
