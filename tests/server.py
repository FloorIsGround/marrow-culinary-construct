#!/usr/bin/env python3
"""Test real hoppers, persisted stacks and break drops on a disposable Fleet world."""

import subprocess
from argparse import ArgumentParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATION = "culinaryconstruct:culinary_station"
ERRORS = (
    r"re:ERROR|FATAL|TRAP_|QUARANTINED|CMD_EXEC_FAIL|Unknown block type|Unknown item"
    r"|Unknown or incomplete command|Incorrect argument|Failed to parse|Can.t load tag|Couldn.t parse|Failed to load"
)


def fleet_mod(source):
    """Use the distributed content exactly when testing a packed module."""
    source = source.resolve()
    options = ["--mod", source]
    if (source / "content.mcnt").is_file():
        options.append("--registry-build")
    return options


def dimensions(send, verify, restart):
    """Prove identical block coordinates remain independent across unload and restart."""
    worlds = (("overworld", "Grove", 6), ("the_nether", "Ember", 3))

    def issue(world, text):
        send(f"execute in minecraft:{world} run {text}")

    def expect(world, name, condition):
        verify(f"{name}_{world}", f"in minecraft:{world} {condition}")

    for world, label, count in worlds:
        issue(world, "forceload add 803 -517")
        issue(world, "fill 800 94 -520 806 99 -514 stone")
        issue(world, "fill 801 95 -519 805 98 -515 air")
        issue(world, f"setblock 803 96 -517 {STATION}")
        issue(world, "setblock 803 97 -517 hopper[facing=down]")
        issue(world, f'item replace block 803 97 -517 container.0 with bread[custom_name="{label}"] {count}')
        issue(world, "item replace block 803 97 -517 container.1 with apple")
        issue(world, "setblock 802 96 -517 piston[facing=east]")
        issue(world, "setblock 801 96 -517 redstone_block")
    for world, _, _ in worlds:
        issue(world, "data get block 803 97 -517 Items")
        expect(world, "fed", "unless items block 803 97 -517 container.* *")
        expect(world, "fixed", f"if block 803 96 -517 {STATION} if block 804 96 -517 air")
        issue(world, "forceload remove 803 -517")
    send("save-all flush")
    for _ in range(4):
        send("time query gametime")
    for world, _, _ in worlds:
        expect(world, "away", "unless loaded 803 96 -517")
        issue(world, "forceload add 803 -517")
        issue(world, "setblock 803 95 -517 hopper[facing=down]")
    for world, label, count in worlds:
        # Stop the hopper with a signal, then verify the combined counts
        # after restart once the signal is removed.
        issue(world, "setblock 803 95 -518 redstone_block")
        issue(world, "data get block 803 95 -517 Items")
        expect(world, "reloaded", f'if items block 803 95 -517 container.* bread[custom_name="{label}"]')
    send("save-all flush")
    restart()
    for world, _, _ in worlds:
        issue(world, "forceload query 803 -517")
        expect(world, "restored", f"if block 803 96 -517 {STATION}")
        issue(world, "setblock 803 95 -518 air")
    for world, label, count in worlds:
        issue(world, "data get block 803 95 -517 Items")
        expect(
            world,
            "contents",
            f'if items block 803 95 -517 container.0 bread[custom_name="{label}",count={count}] '
            "if items block 803 95 -517 container.1 apple[count=1] "
            "unless items block 803 95 -517 container.2 * "
            "unless items block 803 95 -517 container.* culinaryconstruct:sandwich",
        )
        issue(world, "forceload remove 803 -517")


def bank(send, verify, restart):
    """Keep 64 adjacent stations independent, including while each has a full hopper chain."""

    def settle(y):
        # After synchronous chunk generation, a backlogged server can
        # process a burst of console commands in a single tick. Check
        # that all nine transfers actually had time to run.
        send("execute store result score start cycle run time query gametime")
        for i in range(8):
            send(f"data get block {i} {y} {i} Items")
        send("execute store result score elapsed cycle run time query gametime")
        send("scoreboard players operation elapsed cycle -= start cycle")
        verify("transfer_ticks", "if score elapsed cycle matches 80..")

    send("forceload add 3 3")
    send("scoreboard objectives add cycle dummy")
    send("fill 0 218 0 7 218 7 smooth_stone")
    send(f"fill 0 220 0 7 220 7 {STATION}")
    send(
        'fill 0 221 0 7 221 7 hopper[facing=down]{Items:[{Slot:0b,id:"minecraft:bread",count:5},'
        '{Slot:1b,id:"minecraft:cooked_beef",count:3},{Slot:2b,id:"minecraft:apple",count:1},'
        '{Slot:3b,id:"minecraft:dirt",count:2}]}'
    )
    settle(221)
    for z in range(8):
        row = " ".join(
            f"if items block {x} 221 {z} container.3 dirt[count=2] "
            f"unless items block {x} 221 {z} container.* bread "
            f"unless items block {x} 221 {z} container.* cooked_beef "
            f"unless items block {x} 221 {z} container.* apple"
            for x in range(8)
        )
        verify(f"row{z}", row)
    send("save-all flush")
    restart()
    send("forceload query 3 3")
    send("fill 0 219 0 7 219 7 hopper[facing=down]")
    settle(219)
    for z in range(8):
        row = " ".join(
            f"if block {x} 220 {z} {STATION} if items block {x} 221 {z} container.3 dirt[count=2] "
            f"if items block {x} 219 {z} container.0 bread[count=5] "
            f"if items block {x} 219 {z} container.1 cooked_beef[count=3] "
            f"if items block {x} 219 {z} container.2 apple[count=1] "
            f"unless items block {x} 219 {z} container.3 * unless items block {x} 219 {z} container.4 *"
            for x in range(8)
        )
        verify(f"row{z}", row)
    verify("drops", "unless entity @e[type=item,x=3,y=220,z=3,distance=..18]")


def run():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--hosts", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mod", type=Path, default=ROOT / "mod")
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--bank", action="store_true", help="exercise 64 adjacent stations and 128 hoppers")
    suite.add_argument("--dimensions", action="store_true", help="use the cross-dimension unload test")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    cmd = [
        "marrow-fleet",
        "run",
        "--kind",
        "server",
        "--hosts",
        args.hosts,
        "--marrow-runtime",
        "0.3.26",
        *fleet_mod(args.mod),
        "--out-dir",
        str(args.output.resolve()),
        "--level-type",
        "default",
        "--level-seed",
        "42",
        "--timeout",
        "480",
        "--stop-timeout",
        "100",
        "--cmd-delay",
        "1.85" if args.bank else "1.05",
        "--post-cmd-wait",
        "2",
        "--restart",
        "--stage1-expect-log",
        "Culinary Station ready",
        "--restart-expect-log",
        "Culinary Station ready",
        "--stage1-forbid-log",
        ERRORS,
        "--restart-forbid-log",
        ERRORS,
    ]
    stage = "stage1"

    def send(text):
        cmd.extend(["--server-cmd" if stage == "stage1" else "--restart-cmd", text])

    def verify(name, condition, entity=False):
        tag = f"CC_{stage}_{name}_OK"
        send(f"execute {condition} run say {tag}")
        cmd.extend([f"--{stage}-expect-log", f"] {tag}" if entity else f"[Server] {tag}"])

    def restart():
        nonlocal stage
        stage = "restart"

    if args.dimensions or args.bank:
        run_test = dimensions if args.dimensions else bank
        run_test(send, verify, restart)
        raise SystemExit(subprocess.call(cmd))

    def put(x, y, slot, stack):
        send(f"item replace block {x} {y} 1 container.{slot} with minecraft:{stack}")

    def feed(x, *stacks):
        send(f"setblock {x} 220 1 {STATION}")
        send(f"setblock {x} 221 1 hopper[facing=down]")
        for i, stack in enumerate(stacks):
            put(x, 221, i, stack)

    send("forceload add 0 0")
    send("forceload add -81 -97")
    send("scoreboard objectives add portions dummy")
    send(f"setblock -81 220 -97 {STATION}")
    send("setblock -82 220 -97 hopper[facing=east]")
    send('item replace block -82 220 -97 container.0 with carrot[custom_name="Ruby"] 3')
    send("item replace block -82 220 -97 container.1 with stone 2")
    send("fill 0 217 0 15 217 3 stone")
    feed(1, "bread 2", "apple 2", "dirt", "cod_bucket", "salmon_bucket")
    feed(4, "bowl", "carrot", 'potion[potion_contents={potion:"minecraft:swiftness"}]')
    feed(7, "bread", "cooked_beef")
    feed(10, "bowl", "milk_bucket", "apple")
    # Wait for real hopper transfers after forced-chunk creation, which can
    # drain several console commands in one tick on a busy machine.
    send("time query gametime")
    send("data get block 10 221 1 Items")
    send("data get block 7 221 1 Items")
    send("data get block 1 221 1 Items")
    send("data get block 4 221 1 Items")
    verify(
        "invalid_kept",
        "if items block 1 221 1 container.* minecraft:dirt[count=1] "
        "if items block 1 221 1 container.* minecraft:cod_bucket[count=1] "
        "if items block 1 221 1 container.* minecraft:salmon_bucket[count=1] "
        "unless items block 1 221 1 container.* minecraft:bread "
        "unless items block 1 221 1 container.* minecraft:apple",
    )
    for x in (4, 7, 10):
        verify(f"accepted_{x}", f"unless items block {x} 221 1 container.* *")
    send("setblock 7 219 1 hopper[facing=down]")
    send("setblock 7 221 1 air")
    send("setblock 7 218 1 stone")
    send("data get block 7 219 1 Items")
    verify(
        "no_hopper_preview",
        "if items block 7 219 1 container.* minecraft:bread[count=1] "
        "if items block 7 219 1 container.* minecraft:cooked_beef[count=1] "
        "unless items block 7 219 1 container.* culinaryconstruct:sandwich",
    )
    verify(
        "side_filter",
        "if items block -82 220 -97 container.1 stone[count=2] "
        "unless items block -82 220 -97 container.* carrot",
    )
    send("save-all flush")
    restart()
    send("forceload query 0 0")
    for x in (1, 4, 10):
        verify(f"station_{x}", f"if block {x} 220 1 {STATION}")
    verify("remote_station", f"if block -81 220 -97 {STATION}")
    send("setblock -81 219 -97 hopper[facing=down]")
    send("setblock 1 219 1 hopper[facing=down]")
    send("setblock 4 219 1 hopper[facing=down]")
    send("setblock 10 220 1 air destroy")
    send("data get block 4 219 1 Items")
    send("data get block 1 219 1 Items")
    send("execute as @e[type=item,x=10,y=218,z=1,distance=..4] run data get entity @s Item")
    verify(
        "side_patch",
        'if items block -81 219 -97 container.0 carrot[count=3,custom_name="Ruby"] '
        "if items block -82 220 -97 container.1 stone[count=2]",
    )
    verify(
        "saved_input_counts",
        "if items block 1 219 1 container.* minecraft:bread[count=2] "
        "if items block 1 219 1 container.* minecraft:apple[count=2] "
        "unless items block 1 219 1 container.* culinaryconstruct:sandwich",
    )
    verify(
        "saved_components",
        "if items block 4 219 1 container.* minecraft:bowl[count=1] "
        "if items block 4 219 1 container.* minecraft:carrot[count=1] "
        'if items block 4 219 1 container.* minecraft:potion[potion_contents={potion:"minecraft:swiftness"}] '
        "unless items block 4 219 1 container.* culinaryconstruct:food_bowl",
    )
    for stack in ("minecraft:apple", "minecraft:bowl", "minecraft:milk_bucket", STATION):
        verify(
            f"break_{stack.split(':')[1]}",
            f"as @e[type=item,x=10,y=218,z=1,distance=..4] if items entity @s contents {stack}[count=1]",
            entity=True,
        )
    send("scoreboard players set drops portions 0")
    send("execute as @e[type=item,x=10,y=218,z=1,distance=..4] run scoreboard players add drops portions 1")
    verify("exact_drops", "if score drops portions matches 4")
    verify("no_dropped_preview", 'unless entity @e[type=item,nbt={Item:{id:"culinaryconstruct:food_bowl"}}]')
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    run()
