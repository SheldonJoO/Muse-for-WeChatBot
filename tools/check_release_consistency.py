#!/usr/bin/env python3
"""Release consistency without importing ilink.py (importing creates
its data dir).  Checks semver, contract version, that every update
URL points at this repository, upstream attribution, and -- when CI
runs on a v* tag -- that the tag equals VERSION."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "SheldonJoO/Muse-for-WeChatBot"


def main():
    with open(os.path.join(ROOT, "ilink.py")) as f:
        source = f.read()
    errors = []
    version = re.search(r'^VERSION = "(\d+\.\d+\.\d+)"$', source, re.M)
    if not version:
        errors.append("VERSION is not plain semver")
        version = None
    else:
        version = version.group(1)
    contract = re.search(r"^CONTRACT_VERSION = (\d+)$", source, re.M)
    if not contract or int(contract.group(1)) < 4:
        errors.append("CONTRACT_VERSION missing or below 4")
    if version and contract and int(version.split(".")[0]) != int(contract.group(1)):
        errors.append("major VERSION and CONTRACT_VERSION disagree")
    compact = re.sub(r'"\s*\n\s*"', "", source)
    for name in ("VERSION_CHECK_URL", "UPDATE_RAW_BASE",
                 "UPDATE_COMPARE_URL", "UPDATE_RELEASE_URL"):
        match = re.search(rf'^{name} = \(?"([^"]+)"', compact, re.M)
        if not match or REPO not in match.group(1):
            errors.append(f"{name} does not point at {REPO}")
    if "gfydfhcf/wechat-ilink-muse-bridge (MIT" not in source:
        errors.append("upstream MIT attribution missing from ilink.py")
    try:
        with open(os.path.join(ROOT, "LICENSE")) as f:
            if "gfydfhcf" not in f.read():
                errors.append("upstream copyright missing from LICENSE")
    except OSError:
        errors.append("LICENSE missing")
    ref = os.environ.get("GITHUB_REF", "")
    if ref.startswith("refs/tags/v") and version:
        if ref.removeprefix("refs/tags/v") != version:
            errors.append(f"tag {ref} does not equal VERSION {version}")
    for error in errors:
        print(f"RELEASE_CONSISTENCY_FAILED {error}")
    if errors:
        return 1
    print(f"RELEASE_CONSISTENCY_OK version={version} "
          f"contract=v{contract.group(1)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
