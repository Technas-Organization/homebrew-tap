#!/usr/bin/env python3
"""Write Formula/technas.rb for one released version of technas-python.

    python3 scripts/update_formula.py 0.5.0

The formula installs the `technas` command in its own virtualenv. Every package it needs is a
pinned `resource` with its checksum: the Technas packages come from their GitHub tags, the others
from the source archives on PyPI. Nothing here needs a token.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ORG = "https://github.com/Technas-Organization"
# Packages of ours: distribution name -> repository.
OURS = {"technas-pay": "technas-pay-python", "technas-accounts": "technas-accounts-python"}
SKIP = {"pip", "setuptools", "wheel", "technas"}
PYTHON_FORMULA = "python@3.13"


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 (fixed https hosts)
        return response.read()


def tag_archive(repo: str, version: str) -> tuple[str, str]:
    url = f"{ORG}/{repo}/archive/refs/tags/v{version}.tar.gz"
    return url, hashlib.sha256(fetch(url)).hexdigest()


def pypi_sdist(name: str, version: str) -> tuple[str, str]:
    files = json.loads(fetch(f"https://pypi.org/pypi/{name}/{version}/json"))["urls"]
    for file in files:
        if file["packagetype"] == "sdist":
            return file["url"], file["digests"]["sha256"]
    raise SystemExit(f"{name} {version} has no source archive on PyPI")


def resolve(version: str) -> list[tuple[str, str]]:
    """What pip installs next to technas, as (name, version), sorted."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-m", "venv", tmp], check=True)
        pip = [str(Path(tmp) / "bin" / "python"), "-m", "pip", "--disable-pip-version-check"]
        # Only PyPI, whatever this machine's pip is configured with (the build steps read it too).
        env = {k: v for k, v in os.environ.items() if not k.startswith("PIP_")}
        env.update(PIP_CONFIG_FILE=os.devnull, PIP_INDEX_URL="https://pypi.org/simple")
        subprocess.run([*pip, "install", "--quiet",
                        f"technas @ {ORG}/technas-python/archive/refs/tags/v{version}.tar.gz"], check=True, env=env)
        listed = subprocess.run([*pip, "list", "--format=json"], check=True, capture_output=True, text=True, env=env)
    found = [(p["name"].lower().replace("_", "-"), p["version"]) for p in json.loads(listed.stdout)]
    return sorted(p for p in found if p[0] not in SKIP)


def formula(version: str) -> str:
    url, sha = tag_archive("technas-python", version)
    resources = []
    for name, wanted in resolve(version):
        r_url, r_sha = tag_archive(OURS[name], wanted) if name in OURS else pypi_sdist(name, wanted)
        resources.append(f'  resource "{name}" do\n    url "{r_url}"\n    sha256 "{r_sha}"\n  end\n')
    return f'''# Written by scripts/update_formula.py at each release of technas-python. Do not edit by hand.
class Technas < Formula
  include Language::Python::Virtualenv

  desc "Command-line tool and SDK for Technas: WhatsApp bots, payments, accounts, AI"
  homepage "{ORG}/technas-python"
  url "{url}"
  sha256 "{sha}"
  license "MIT"

  depends_on "{PYTHON_FORMULA}"

{chr(10).join(resources)}
  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match version.to_s, shell_output("#{{bin}}/technas --version")
  end
end
'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: update_formula.py X.Y.Z")
    version = sys.argv[1].lstrip("v")
    target = Path(__file__).resolve().parent.parent / "Formula" / "technas.rb"
    target.write_text(formula(version), encoding="utf-8")
    print(f"{target.name}: technas {version}")


if __name__ == "__main__":
    main()
