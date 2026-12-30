#!/usr/bin/env python3
"""Replay the food table with the active Minecraft registry in an isolated server build."""

import csv
import re
import shutil
import subprocess
from argparse import ArgumentParser
from pathlib import Path

from server import ERRORS, ROOT, STATION

HERE = Path(__file__).resolve().parent


def check(condition, message="Invalid recipe fixture"):
    if not condition:
        raise ValueError(message)


def probe():
    with (HERE / "recipes.csv").open(encoding="utf-8") as file:
        rows = list(csv.reader(file))[1:]
    check(1 <= len(rows) <= 256)
    items = sorted({s for row in rows for s in row[:6] if s})
    index = {name: n for n, name in enumerate(items, 1)}
    index[""] = 0
    lines = [
        (HERE / "tasting.blood").read_text(),
        "priv fn tasting_input(i: u32) -> Stack needs { marrow.WorldWrite } {",
        "    let s = Stack { id: 0, count: 1, meta: 0 }",
        "    match i {",
    ]
    for name in items:
        check(re.fullmatch(r"[a-z_]+(\+[a-z_]+)?", name))
        item, _, potion = name.partition("+")
        lines.append(f'        {index[name]} => {{ s.id = key("minecraft:{item}")')
        if potion:
            patch = r"{\"minecraft:potion_contents\":{potion:\"minecraft:" + potion + r"\"}}"
            lines.append(
                "            s.meta = marrow.WorldWrite.component_intern_snbt("
                f'0, marrow.SNBT_ITEM_COMPONENTS, "{patch}")'
            )
        lines.append("        },")
    lines.extend(
        [
            "        _ => { return empty() },",
            "    }",
            "    s",
            "}",
            "",
            (
                "priv fn tasting_batch(x: i32) needs { marrow.Core, marrow.WorldRead,"
                " marrow.WorldWrite, marrow.Data, marrow.Save } {"
            ),
            "    match x {",
        ]
    )
    # Small batches keep each server event and its log bounded.
    batches = range(0, len(rows), 8)
    for start in batches:
        batch = start // 8
        lines.append(f"        {batch} => {{")
        for line_no, row in enumerate(rows[start : start + 8], start + 2):
            check(len(row) == 11 and row[0] in ("bread", "bowl"))
            ids = ", ".join(str(index[name]) for name in row[:6])
            count, food, points, quality, admission = row[6:]
            check(all(re.fullmatch("[0-9]{1,3}", value) for value in (count, food, quality)))
            check(re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,6})?", points))
            check(admission in ("accept", "reject"))
            accept = "true" if admission == "accept" else "false"
            lines.extend(
                [
                    (
                        f"            if !check_serving([{ids}], {count}, {food}, {float(points)}, "
                        f"{quality}, {accept}) {{"
                    ),
                    f'                marrow.Core.log(.Error, "Unexpected serving at recipes.csv line {line_no}")',
                    "                return",
                    "            }",
                ]
            )
        lines.extend([f'            marrow.Core.log(.Info, "Tasting {batch} passed")', "        },"])
    lines.extend(["        _ => {},", "    }", "}", ""])
    return "\n".join(lines), len(rows), len(batches)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="fresh directory outside mod/")
    parser.add_argument("--hosts", required=True)
    parser.add_argument("--mod", type=Path, default=ROOT / "mod", help="source or unpacked source layers")
    args = parser.parse_args()
    root = args.output.resolve()
    source = args.mod.resolve()
    check((source / "marrow.blood").is_file(), "Expected a module directory")
    check(root != source and source not in root.parents, "Choose a separate output directory")
    root.mkdir(parents=True, exist_ok=False)
    test_mod = root / "tasting"
    shutil.copytree(source, test_mod, ignore=shutil.ignore_patterns("tests", "content.mcnt"))
    world = test_mod / "src/world.blood"
    code = world.read_text()
    check(code.count("pub fn on_block_place()") == 1, "Review the block placement hook")
    world.write_text(code.replace("pub fn on_block_place()", "pub fn place_during_test()"))
    fixture, total, batches = probe()
    (test_mod / "src/tasting.blood").write_text(fixture)
    cmd = [
        "marrow-fleet",
        "run",
        "--kind",
        "server",
        "--hosts",
        args.hosts,
        "--out-dir",
        root / "live",
        "--marrow-runtime",
        "0.3.26",
        "--mod",
        test_mod,
        "--server-cmd",
        "forceload add 0 0 31 15",
        "--cmd-delay",
        "0.75",
        "--post-cmd-wait",
        "3",
        "--timeout",
        "480",
        "--expect-log",
        "Culinary Station ready",
        "--forbid-log",
        ERRORS + "|Unexpected serving",
    ]
    for n in range(batches):
        cmd.extend(["--server-cmd", f"setblock {n} 220 4 {STATION}", "--expect-log", f"Tasting {n} passed"])
    subprocess.run(cmd, check=True)
    print(f"Verified {total} cases with live item components.")


if __name__ == "__main__":
    main()
