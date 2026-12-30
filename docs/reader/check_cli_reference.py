"""Check that the human CLI reference covers the installed parser exactly."""

import argparse
from pathlib import Path
import re

from gtdataloader.cli_commands import parser


def main():
    own = argparse.ArgumentParser(description=__doc__)
    own.add_argument("--project", type=Path, required=True)
    args = own.parse_args()
    text = (args.project / "docs/cli-reference.md").read_text(encoding="utf-8")
    root = parser()
    commands = next(a.choices for a in root._actions if isinstance(a, argparse._SubParsersAction))
    expected = {}
    for command, subparser in {"(корень)": root, **commands}.items():
        for action in subparser._actions:
            if action.option_strings:
                expected[(command, tuple(action.option_strings))] = action
    seen = set()
    for line in text.splitlines():
        match = re.match(r"^\| `([^`]+)` \| (.*?) \| (.*?) \| (.*?) \|", line)
        if not match:
            continue
        command, flag_cell, values, required = match.groups()
        if not re.fullmatch(r"`-[a-zA-Z0-9-]+`(?:, `-[a-zA-Z0-9-]+`)*", flag_cell):
            continue
        flags = tuple(re.findall(r"`(-[a-zA-Z0-9-]+)`", flag_cell))
        if not flags:
            continue
        key = command, flags
        assert key in expected and key not in seen, ("Unknown/duplicate reference row", key)
        action = expected[key]
        assert required == ("Да" if action.required else "Нет"), (key, "required")
        if action.choices:
            assert set(re.findall(r"`([^`]+)`", values)) == {str(c) for c in action.choices}, (key, "choices")
        if action.default not in {None, argparse.SUPPRESS} and action.dest not in {"help", "version"}:
            assert f"`{str(action.default).lower()}`" in values, (key, "default")
        seen.add(key)
    assert seen == set(expected), ("Missing reference rows", sorted(set(expected) - seen))
    print(f"CLI_REFERENCE_PASS commands={len(commands)} option_records={len(seen)}")


if __name__ == "__main__":
    main()
