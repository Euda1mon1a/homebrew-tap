"""Check each formula against GitHub, PyPI where applicable, and its downloaded bytes."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
OWNER = "Euda1mon1a"
PACKAGES = {
    "object-healer": "object-healer",
    "marquetry": "marquetry-svg",
    "slipper": None,
    "photogrep": "photogrep",
    "cac-sign": "cac-sign",
}


def get_json(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def verify(name, package):
    formula = (ROOT / "Formula" / f"{name}.rb").read_text()
    url, = re.findall(r'^  url "([^"]+)"$', formula, re.M)
    expected, = re.findall(r'^  sha256 "([0-9a-f]{64})"$', formula, re.M)
    release = get_json(f"https://api.github.com/repos/{OWNER}/{name}/releases/latest")
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("expected a stable GitHub release")
    version = tag[1:]
    filename = url.rsplit("/", 1)[1]
    if package:
        listing = get_json(f"https://pypi.org/pypi/{package}/json")
        info = listing["info"]
        if info["name"] != package or info["version"] != version:
            raise ValueError(f"GitHub reports {tag}, PyPI reports {info['name']} {info['version']}")
        if f"https://github.com/{OWNER}/{name}" not in info["project_urls"].values():
            raise ValueError("PyPI links to a different project")
        matches = [item for item in listing["urls"] if item["filename"] == filename and not item["yanked"]]
        if len(matches) != 1 or matches[0]["digests"]["sha256"] != expected:
            raise ValueError(f"{filename} does not match the current PyPI release")
    if url.startswith("https://files.pythonhosted.org/"):
        if not package or url != matches[0]["url"]:
            raise ValueError("unexpected PyPI file URL")
    else:
        asset = f"https://github.com/{OWNER}/{name}/releases/download/{tag}/{filename}"
        if url != asset or asset not in {a["browser_download_url"] for a in release["assets"]}:
            raise ValueError("unexpected GitHub release asset")
    with urlopen(url, timeout=60) as response:
        digest = hashlib.file_digest(response, "sha256").hexdigest()
    if digest != expected:
        raise ValueError("download hash differs from the formula")
    print(f"{name} {version} verified {filename}")


def main():
    actual = {p.stem for p in (ROOT / "Formula").glob("*.rb")}
    if actual != set(PACKAGES):
        raise SystemExit(f"Check package mappings for {sorted(actual ^ set(PACKAGES))}")
    failed = False
    for name, package in PACKAGES.items():
        try:
            verify(name, package)
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"{name} failed verification — {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
