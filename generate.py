"""Generate Tailscale DERP rules using only the Python standard library."""

import json
import re
from ipaddress import IPv4Address, IPv6Address
from pathlib import Path
from urllib.request import urlopen

URL = "https://login.tailscale.com/derpmap/default"
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def hostname(value):
    if not isinstance(value, str) or not value.isascii():
        return None
    name = value.strip().lower().removesuffix(".")
    labels = name.split(".")
    if len(name) > 253 or len(labels) < 2:
        return None
    # A letter in the final label also excludes dotted IPv4 addresses.
    if not re.search("[a-z]", labels[-1]):
        return None
    if all(LABEL.fullmatch(label) for label in labels):
        return name
    return None


def generate(data, output):
    names, ipv4, ipv6 = set(), set(), set()
    for region in data["Regions"].values():
        for node in region["Nodes"]:
            if name := hostname(node.get("HostName")):
                names.add(name)
            for field, address, unique in (
                ("IPv4", IPv4Address, ipv4),
                ("IPv6", IPv6Address, ipv6),
            ):
                value = node.get(field)
                if not isinstance(value, str) or "%" in value:
                    continue
                try:
                    unique.add(address(value.strip()))
                except ValueError:
                    continue

    rules = {
        "HostName.txt": sorted(names, key=lambda name: name.split(".")[::-1]),
        "IPv4.txt": [f"{ip}/32" for ip in sorted(ipv4)],
        "IPv6.txt": [f"{ip}/128" for ip in sorted(ipv6)],
    }
    for filename, lines in rules.items():
        if not lines:
            raise ValueError(f"No valid entries for {filename}")

    output.mkdir(parents=True, exist_ok=True)
    for filename, lines in rules.items():
        (output / filename).write_bytes(("\n".join(lines) + "\n").encode("ascii"))
        print(f"{filename}: {len(lines)}")


if __name__ == "__main__":
    with urlopen(URL, timeout=30) as response:
        data = json.load(response)
    generate(data, Path("rules"))
