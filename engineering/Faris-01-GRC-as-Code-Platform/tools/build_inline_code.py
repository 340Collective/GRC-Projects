#!/usr/bin/env python3
"""Keep the Jira creator's inline ZipFile code in the CloudFormation template equal to lambda/index.py.

--check (the default) exits 1 when the template block differs from the source.
--write replaces the template block with the source. It writes only to --template.

Standard library only. The default paths come from this file's location, so the
script runs from any directory:

    python3 -B engineering/Faris-01-GRC-as-Code-Platform/tools/build_inline_code.py --check
"""

import argparse
import difflib
import pathlib
import sys

FOLDER = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_TEMPLATE = REPO_ROOT / "infrastructure" / "cloudformation" / "grc-platform.yaml"
DEFAULT_SOURCE = FOLDER / "lambda" / "index.py"
MARKER = "        ZipFile: |"
INDENT = " " * 10


def _marker_index(lines):
    for index, line in enumerate(lines):
        if line == MARKER:
            return index
    raise ValueError(f"template has no '{MARKER.strip()}' line, so no inline ZipFile block")


def _strip_trailing_blank(lines):
    lines = list(lines)
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def _source_lines(source_text):
    return _strip_trailing_blank(source_text.split("\n"))


def expected_block(source_text):
    """Source lines as they appear in the template: indented, with blank lines left empty."""
    return [INDENT + line if line else "" for line in _source_lines(source_text)]


def template_block(template_text):
    """The ZipFile block's lines with the indent removed and trailing blank lines dropped."""
    lines = template_text.split("\n")
    body = []
    for line in lines[_marker_index(lines) + 1:]:
        if line == "":
            body.append("")
        elif line.startswith(INDENT):
            body.append(line[len(INDENT):])
        else:
            break
    return _strip_trailing_blank(body)


def problems(template_text, source_text):
    """Messages that locate each difference between the template block and the source.

    Returns an empty list when the two match.
    """
    try:
        current = template_block(template_text)
    except ValueError as error:
        return [str(error)]
    wanted = _source_lines(source_text)
    if current == wanted:
        return []
    first_block_line = _marker_index(template_text.split("\n")) + 2
    messages = []
    matcher = difflib.SequenceMatcher(a=current, b=wanted, autojunk=False)
    for tag, i1, _i2, j1, _j2 in matcher.get_opcodes():
        if tag != "equal":
            messages.append(
                f"template line {first_block_line + i1} ({tag}) differs from source line {j1 + 1}"
            )
    return messages


def write_block(template_text, source_text):
    """Template text with the ZipFile block replaced by the source.

    Exactly one blank line separates the block from the next key.
    """
    lines = template_text.split("\n")
    start = _marker_index(lines)
    end = start + 1
    while end < len(lines) and (lines[end] == "" or lines[end].startswith(INDENT)):
        end += 1
    block = [MARKER] + expected_block(source_text)
    return "\n".join(lines[:start] + block + [""] + lines[end:])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check or write the inline ZipFile block of the Jira creator template."
    )
    parser.add_argument(
        "--template", type=pathlib.Path, default=DEFAULT_TEMPLATE,
        help="CloudFormation template to check, or to change with --write",
    )
    parser.add_argument(
        "--source", type=pathlib.Path, default=DEFAULT_SOURCE,
        help="Lambda source file the block must match",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true",
        help="exit 1 when the template block differs from the source (default)",
    )
    mode.add_argument(
        "--write", action="store_true",
        help="replace the template block with the source",
    )
    args = parser.parse_args(argv)
    for path in (args.template, args.source):
        if not path.is_file():
            print(f"error: not a file: {path}", file=sys.stderr)
            return 2
    template_text = args.template.read_text(encoding="utf-8")
    source_text = args.source.read_text(encoding="utf-8")
    if args.write:
        try:
            updated = write_block(template_text, source_text)
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        args.template.write_text(updated, encoding="utf-8")
        print(f"wrote inline ZipFile block to {args.template}")
        return 0
    found = problems(template_text, source_text)
    for message in found:
        print(f"error: {message}", file=sys.stderr)
    if found:
        print("error: run tools/build_inline_code.py --write to regenerate the block", file=sys.stderr)
        return 1
    print(f"ok: template ZipFile block matches {args.source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
