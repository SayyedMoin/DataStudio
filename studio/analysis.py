"""Create a new local analysis without touching existing files."""

import argparse
import re
from pathlib import PureWindowsPath

from studio.config import ROOT

FILES = ("query.sql", "explore.ipynb", "brief.md")


def create(name, root=ROOT):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name) or PureWindowsPath(name).is_reserved():
        raise ValueError(
            "Use 1-32 lowercase letters, digits, _ or -, starting with a letter. Avoid Windows device names."
        )
    dest = root / "analyses" / name
    if dest.parent.is_symlink() or dest.is_symlink():
        raise ValueError("Choose a local analyses directory.")
    dest.mkdir(parents=True, exist_ok=True)
    for file in FILES:
        source = (root / "templates" / file).read_bytes()
        try:
            with (dest / file).open("xb") as output:
                output.write(source)
        except FileExistsError:
            print("Kept", file)
    return dest


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("name")
    try:
        print("Open", create(cli.parse_args().name))
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
