#!/usr/bin/env python3
"""Check this checkout and rebuild exclusively from the two distributable layers."""

import hashlib
import json
import os
import re
import shutil
import subprocess
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod"
ID = "culinary-construct"
STATION = "culinaryconstruct:culinary_station"
LICENSES = {"LICENSE", "LICENSE-UPSTREAM", "NOTICE", "COPYING", "COPYING.LESSER.txt"}
DEFINITIONS = {
    "block": [STATION],
    "item": [STATION, "culinaryconstruct:food_bowl", "culinaryconstruct:sandwich"],
}
CAPS = {"WorldRead", "WorldWrite", "Net", "Input", "Hud", "Machine", "Save", "Assets"}
HOOKS = {
    "Init",
    "WorldLoad",
    "BlockPlace",
    "BlockBreakCommitted",
    "ChunkLoad",
    "ChunkUnload",
    "PortIo",
    "BlockInteract",
    "ItemAction",
    "PlayerLeave",
    "NetC2s",
    "NetS2c",
    "Hud2d",
    "ItemTooltip",
}


def require(condition, why):
    if not condition:
        raise SystemExit(why)


def sources():
    for path in MOD.rglob("*"):
        require(not path.is_symlink(), f"Symlink under mod/ {path}")
    for name in LICENSES:
        require((ROOT / name).read_bytes() == (MOD / name).read_bytes(), f"Notice mismatch in {name}")
    expected = {}
    for line in (ROOT / "docs/upstream.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    pngs = {p.relative_to(MOD).as_posix() for p in MOD.rglob("*.png")}
    require(
        len(pngs) == 21 and all(p.startswith("assets/culinaryconstruct/textures/") for p in pngs),
        "Review the in-game artwork",
    )
    require(set(expected) == pngs | (LICENSES - {"NOTICE", "LICENSE"}), "Unexpected original files")
    for name, digest in expected.items():
        require(hashlib.sha256((MOD / name).read_bytes()).hexdigest() == digest, f"Modified original {name}")
    for p in MOD.rglob("*.json"):
        json.loads(p.read_text(encoding="utf-8"))
    print("Verified 21 original textures and all license notices", flush=True)


def records(data):
    return {table["name"]: sorted(table["ids"]) for table in data["tables"] if table["count"]}


def verify_archive(layer, archive, tree, seen):
    size, entries = (64, 4096) if layer["kind"] == "code" else (128, 65534)
    require(archive.stat().st_size == layer["size"] <= size * 2**20, "Bad layer size")
    require(re.fullmatch(r"[a-f0-9]{64}", layer["blake3"]), "No BLAKE3 digest")
    if layer["kind"] == "assets":
        require(archive.name == f"{ID}-assets-{layer['blake3'][:8]}.zip", "Wrong asset layer name")
    else:
        require(archive.name == f"{ID}-0.1.0.marrow", "Wrong code layer name")
    with ZipFile(archive) as bundle:
        require(bundle.testzip() is None and len(bundle.namelist()) == layer["entries"] <= entries, "Bad ZIP")
        for member in bundle.namelist():
            path = Path(member)
            require(
                member not in seen
                and not path.is_absolute()
                and path.as_posix() == member
                and ".." not in path.parts
                and "\\" not in member,
                f"Unsafe or duplicate path {member}",
            )
            seen.add(member)
            if layer["kind"] == "code":
                require(
                    member in LICENSES or member == "content.mcnt" or path.suffix == ".blood",
                    f"Unexpected code file {member}",
                )
            else:
                require(
                    path.parts[0] in {"assets", "data"} and path.suffix in {".png", ".json"},
                    f"Unexpected asset {member}",
                )
            data = bundle.read(member)
            if member != "content.mcnt":
                require(data == (MOD / member).read_bytes(), f"Rewritten member {member}")
            dest = tree / member
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--sources-only", action="store_true")
    parser.add_argument("--output", type=Path, help="fresh output directory outside mod/")
    parser.add_argument("--db", type=Path, help="optional reusable compiler store")
    args = parser.parse_args()
    sources()
    if args.sources_only:
        return
    require(args.output, "Supply --output or use --sources-only")
    work = args.output.resolve()
    require(work != MOD and MOD not in work.parents, "Choose an output directory outside mod/")
    work.mkdir(parents=True, exist_ok=False)
    db = args.db.resolve() if args.db else work / "db"
    require(
        subprocess.check_output(["marrow", "--version"], text=True).strip() == "marrow 0.3.26",
        "Use Marrow 0.3.26",
    )
    require(
        subprocess.check_output(["blood", "--version"], text=True).startswith("blood 0.0.26 "),
        "Use Blood 0.0.26",
    )
    os.chdir(work)

    def run(name, *arguments):
        print(f"Running marrow {arguments[0]}", flush=True)
        result = subprocess.run(["marrow", *arguments, "--json"], stdout=subprocess.PIPE, check=False)
        Path(name + ".json").write_bytes(result.stdout)
        result.check_returncode()
        parsed = json.loads(result.stdout)
        require(parsed["ok"], f"See {name}.json")
        return parsed

    src = work / "source"
    shutil.copytree(MOD, src)
    run(
        "check",
        "check",
        src,
        "--blood",
        "--strict-wiring",
        "--sandbox",
        "--check-textures",
        "--check-animations",
        "--db",
        db,
    )
    tests = run("tests", "test", src, "--db", db)
    require(
        tests["picked"] == tests["passed"] > 0 and not tests["refused"] and not tests["skipped"],
        "Some tests did not pass",
    )
    # Keep tests in the public source checkout. The layer contains playable sources only.
    shutil.rmtree(src / "tests")
    layers = run("pack", "pack", src, "--no-shrink", "-o", "dist", "--db", db)["layers"]
    require(sorted(v["kind"] for v in layers) == ["assets", "code"], "Expected one code and one assets layer")
    tree = work / "unpacked"
    seen = set()
    for layer in layers:
        archive = Path("dist") / layer["file"]
        require(archive.parent == Path("dist"), "Unexpected archive path")
        verify_archive(layer, archive, tree, seen)
        if layer["kind"] == "code":
            info = run("package", "inspect", archive, "--content")
            manifest = info["manifest"]
            require(
                info["blake3"] == layer["blake3"]
                and manifest["id"] == ID
                and manifest["version"] == "0.1.0"
                and manifest["side"] == "Both"
                and manifest["mc"] == ["26.4.1"]
                and set(re.findall(r"\.(\w+)", manifest["caps"])) == CAPS,
                "Manifest or code digest mismatch",
            )
    source_files = {p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file()}
    require(seen == source_files | {"content.mcnt"}, f"Layer tree differs from source {seen ^ source_files}")
    content = run("export", "inspect", tree / "content.mcnt", "--content")
    require(
        content["digest_ok"] and content["valid_data_only"] and records(content) == DEFINITIONS,
        "Unexpected exported content",
    )
    native = work / f"{ID}.clot"
    run(
        "fuse",
        "fuse",
        tree,
        "--compile",
        "--release",
        "--no-export-content",
        "--sandbox",
        "--check-sides",
        "--db",
        db,
        "-o",
        native,
    )
    compiled = run("inspect", "inspect", native, "--content")
    require(
        compiled["digest_ok"]
        and compiled["mc"] == "26.4.1"
        and compiled["mod_count"] == 1
        and compiled["mods"][0]["id"] == ID
        and records(compiled["content"]) == DEFINITIONS
        and compiled["mrcp2"] == 1,
        "Unexpected replayed definitions or recipes",
    )
    module = compiled["mods"][0]
    require(
        set(re.findall(r"\.(\w+)", module["hooks"])) == HOOKS
        and set(re.findall(r"\.(\w+)", module["caps"])) == CAPS,
        "Fused event registrations or permissions differ from the reviewed set",
    )
    checks = run(
        "fuzz",
        "fuzz",
        "--clot",
        native,
        "--dll",
        os.environ["MARROW_LIB"],
        "--seed",
        "20261230",
        "--runs",
        "640",
        "--steps",
        "160",
        "--oracle",
        "strict",
        "--fault-rate",
        "0.125",
        "--out-repro",
        "repros",
    )
    require(
        checks["blocks_fuzzed"] == 1
        and checks["total_steps"] == 102400
        and not checks["traps"]
        and not checks["violations"],
        "Fuzz failure",
    )
    print(f"Passed {tests['passed']} tests and {checks['total_steps']} strict fuzz steps")
    print(f"Use {tree} for live testing. The two source archives are in {work / 'dist'}.")


if __name__ == "__main__":
    main()
