#!/usr/bin/env python3
"""Pull latest main (optional) and install the `pontus` pack locally into Antigravity & ~/.agents/skills."""
import argparse
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PONTUS_SRC = REPO_ROOT / "pontus"
HOME = Path.home()
AGY_PLUGIN_DEST = HOME / ".gemini" / "config" / "plugins" / "pontus"
AGENTS_SKILLS_DEST = HOME / ".agents" / "skills"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pull", action="store_true", help="git pull --ff-only origin main before installing")
    args = ap.parse_args()

    if args.pull:
        subprocess.run(["git", "-C", str(REPO_ROOT), "pull", "--ff-only", "origin", "main"], check=True)

    # 1. Install full `pontus` plugin bundle into Antigravity (~/.gemini/config/plugins/pontus)
    AGY_PLUGIN_DEST.parent.mkdir(parents=True, exist_ok=True)
    if AGY_PLUGIN_DEST.exists():
        shutil.rmtree(AGY_PLUGIN_DEST)
    shutil.copytree(PONTUS_SRC, AGY_PLUGIN_DEST)

    # 2. Mirror individual skills into ~/.agents/skills/ for cross-agent compatibility
    AGENTS_SKILLS_DEST.mkdir(parents=True, exist_ok=True)
    installed_skills = []
    for skill_dir in sorted((PONTUS_SRC / "skills").iterdir()):
        if not skill_dir.is_dir():
            continue
        dest = AGENTS_SKILLS_DEST / skill_dir.name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(skill_dir, dest)
        installed_skills.append(skill_dir.name)

    sha = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    print(f"Installed pontus@{sha} -> {AGY_PLUGIN_DEST} and {AGENTS_SKILLS_DEST} ({', '.join(installed_skills)})")


if __name__ == "__main__":
    main()
