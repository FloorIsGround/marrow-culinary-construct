#!/usr/bin/env python3
"""Exercise the real integrated client with mouse and keyboard events."""

import json
import subprocess
from argparse import ArgumentParser
from pathlib import Path

from cottage import gallery, specials
from server import fleet_mod

ROOT = Path(__file__).resolve().parents[1]
STATION = "culinaryconstruct:culinary_station"
SANDWICH = "culinaryconstruct:sandwich"
BOWL = "culinaryconstruct:food_bowl"
FAIL = (
    r"re:TRAP_|QUARANTINED|FATAL|/ERROR\]: (?!Failed to fetch (?:user properties|Realms feature flags))"
    r"|Unresolved texture references|Missing (?:texture|model)|Unable to load model|"
    r"Unknown (?:block|item)|CMD_EXEC_FAIL"
    r"|Failed to parse (?!into SignedJWT)|Couldn.t (?:load|parse)|Can.t load tag|Incorrect argument"
    r"|Unknown or incomplete command"
)


def strict_errors(render):
    if render != "software":
        return FAIL
    # The software pool tries Vulkan before falling back to OpenGL.
    return FAIL.replace("(?!Failed to fetch", "(?!Failed to create backend Vulkan|Failed to fetch")


class Scenario:
    def __init__(self, name, scale, width=1280, height=720):
        self.width = width
        self.height = height
        self.steps = []
        self.scale = scale
        self.spec = {
            "id": "culinary_" + name,
            "mc_versions": ["26.4.1"],
            "timeout_ms": 300000,
            "strict_input": True,
            "strict_logs": True,
            "allow_log_patterns": [
                "Failed to fetch user properties",
                "Failed to fetch Realms feature flags",
                "MinecraftClientHttpException",
            ],
            "options": {"guiScale": scale, "bobView": False, "renderDistance": 5, "clouds": "false"},
            "world": {
                "name": "lunch",
                "preset": "superflat",
                "seed": 120265299357559,
                "mode": "creative",
                "cheats": True,
                "time": "noon",
                "weather": "clear",
                "difficulty": "peaceful",
            },
            "steps": self.steps,
            "assertions": [
                {"type": "ring_counters", "dropped_commands": 0},
                {"type": "state_eq", "field": "trap_count", "value": 0},
                {"type": "state_eq", "field": "quarantined_count", "value": 0},
                {
                    "type": "logs_absent",
                    "patterns": [
                        "TRAP_",
                        "CMD_EXEC_FAIL",
                        "Unresolved texture references",
                        "Missing texture",
                        "Unable to load model",
                        "Unknown item",
                    ],
                },
            ],
        }

    def cmd(self, text):
        self.steps.append({"type": "cmd", "text": "/" + text})

    def act(self, kind, **params):
        self.steps.append({"type": "act", "body": {"type": kind, **params}})

    def wait(self, ticks=10):
        self.steps.append({"type": "wait", "ticks": ticks})

    def state(self, field, value):
        self.steps.append({"type": "wait_state", "field": field, "value": value, "timeout_ms": 12000})

    def block(self, pos, name):
        self.steps.append({"type": "block_state", "pos": pos, "block": name})

    def shot(self, name):
        self.wait(10)
        self.steps.append({"type": "screenshot", "save": name + ".png", "non_blank": True})

    def key(self, key, action="tap"):
        self.act("key", key=key, action=action)
        self.wait(5)

    def item(self, index, item):
        self.cmd(f"item replace entity @p hotbar.{index} with {item}")

    def menu(self):
        self.act("select_hotbar", slot=8)
        self.wait()
        self.act("interact", pos=[0, -60, 0], face="north")
        self.state("client.marrow_screen_open", True)
        self.state("client.gui_scale", self.scale)
        self.wait(8)

    def coordinates(self, x, y):
        left = ((self.width + self.scale - 1) // self.scale - 176) // 2
        top = ((self.height + self.scale - 1) // self.scale - 161) // 2
        return [x + left, y + top]

    def drag(self, button, centers):
        self.act(
            "drag",
            space="gui",
            button=button,
            step_ticks=4,
            points=[self.coordinates(x, 52) for x in centers],
        )
        self.wait(28)

    def pointer(self, x, y, button=None, shift=False):
        x, y = self.coordinates(x, y)
        if shift:
            self.key("left_shift", "down")
        pos = {"x": x, "y": y, "space": "gui"}
        if button is None:
            self.act("mouse_move", **pos)
        else:
            self.act("click", button=button, mods=["shift"] if shift else [], **pos)
        self.wait(9)
        if shift:
            self.key("left_shift", "up")

    def shift(self, index):
        self.pointer(16 + 18 * index, 145, "left", True)

    def label(self, name):
        self.pointer(87, 24, "left")
        self.act("type_text", text=name)
        self.wait(12)

    def close(self):
        self.key("escape")
        self.state("client.marrow_screen_open", False)
        self.wait()

    def check(self, condition, z):
        self.cmd(f"execute {condition} run setblock 0 -60 {z} minecraft:redstone_block")
        self.wait(8)
        self.block([0, -60, z], "minecraft:redstone_block")


def station(s):
    s.cmd("fill -5 -61 -6 5 -61 6 spruce_planks")
    s.cmd("tp @p 0.5 -60 -2.2 0 23")
    s.item(0, STATION)
    s.wait()
    s.act("place", pos=[0, -61, 0], face="up", hotbar_slot=0)
    s.wait(12)
    s.block([0, -60, 0], STATION)
    s.cmd("gamemode survival @p")
    s.cmd("clear @p")
    for i, item in enumerate(["bread 2", "apple 2", "cooked_beef 2", "dirt", "water_bucket"]):
        s.item(i, item)
    s.menu()
    s.shift(3)
    s.shift(0)
    s.pointer(13, 18)
    s.shot("base")
    s.shift(1)
    s.shift(2)
    s.shift(4)
    s.pointer(160, 52, "left")
    s.pointer(18, 39)
    s.shot("invalid")
    s.pointer(88, 52, "left", True)
    s.label("Orchard lunch")
    s.pointer(158, 52)
    s.shot("preview")
    s.pointer(160, 52, "right")
    s.pointer(16, 145, "left")
    s.pointer(160, 52, "left", True)
    s.close()
    s.cmd("data get entity @p Inventory")
    s.check(
        f'if items entity @p hotbar.0 {SANDWICH}[count=4,custom_name="Orchard lunch"] '
        "if items entity @p hotbar.3 minecraft:dirt if items entity @p hotbar.8 minecraft:water_bucket "
        "unless items entity @p hotbar.* minecraft:bread unless items entity @p hotbar.* minecraft:apple",
        4,
    )
    s.menu()
    s.pointer(173, 80)
    s.shot("empty")
    s.close()
    s.check("if items entity @p hotbar.8 water_bucket if block 0 -60 -1 air", 5)
    s.cmd("setblock 0 -60 0 air destroy")
    s.wait()
    s.block([0, -60, 0], "minecraft:air")


def hands(s):
    """Opening a menu must not also pour a bucket or throw a projectile."""
    s.cmd("fill -6 -61 -6 6 -61 6 stone")
    s.cmd("tp @p 0.5 -60 -2.2 0 23")
    s.cmd("gamemode survival @p")
    s.cmd(f"setblock 0 -60 0 {STATION}")
    s.wait()
    for n, (side, held) in enumerate(
        (
            ("hotbar.8", "water_bucket"),
            ("hotbar.8", "snowball"),
            ("weapon.offhand", "water_bucket"),
            ("hotbar.8", "splash_potion"),
            ("hotbar.8", "lava_bucket"),
            ("weapon.offhand", "lava_bucket"),
            ("hotbar.8", "powder_snow_bucket"),
            ("hotbar.8", "water_bucket"),
        )
    ):
        if n:
            s.cmd("clear @p")
        s.cmd(f"item replace entity @p {side} with minecraft:{held}")
        s.menu()
        s.close()
        check = f"if items entity @p {side} minecraft:{held} if block 0 -60 -1 air"
        s.cmd(f"execute {check} run setblock {n - 4} -60 5 redstone_block")
        s.wait()
        s.block([n - 4, -60, 5], "minecraft:redstone_block")
    s.block([0, -60, 0], STATION)


def survival(s):
    """Real left and right drags, paid crafting, then mining with an axe."""
    s.cmd("fill -5 -61 -6 5 -61 6 polished_deepslate")
    s.cmd("tp @p 0.5 -60 -2.2 0 23")
    s.cmd("gamemode survival @p")
    for i, item in enumerate([STATION, "bread 3", "carrot 6", "apple 5", "diamond_axe"]):
        s.item(i, item)
    s.wait()
    s.act("place", pos=[0, -61, 0], face="up", hotbar_slot=0)
    s.wait(12)
    s.block([0, -60, 0], STATION)
    s.menu()
    s.shift(1)
    s.pointer(52, 145, "left")
    s.drag("left", [52, 70, 88])
    s.pointer(150, 63)
    s.shot("even")
    s.label("Ginger")
    s.key("backspace")
    s.act("type_text", text="r snap")
    s.wait(12)
    s.pointer(160, 52, "left", True)
    s.wait()
    s.shot("paid")
    s.pointer(70, 145, "left")
    s.drag("right", [52, 70, 88, 106])
    s.pointer(70, 145, "left")
    s.pointer(148, 40)
    s.shot("one-each")
    s.close()
    s.cmd("data get entity @p Inventory")
    s.check(
        f'if items entity @p hotbar.8 {SANDWICH}[count=4,custom_name="Ginger snap"] '
        "if items entity @p hotbar.3 apple[count=1] unless items entity @p hotbar.* carrot",
        4,
    )
    s.act("select_hotbar", slot=4)
    s.wait()
    s.act("dig", pos=[0, -60, 0], face="north", expected_ticks=16, timeout_ticks=90)
    s.wait(50)
    s.block([0, -60, 0], "minecraft:air")
    s.check(
        'unless entity @e[type=item,nbt={Item:{id:"culinaryconstruct:sandwich"}}] '
        'if entity @e[type=item,nbt={Item:{id:"minecraft:bread",count:1}}] '
        'if entity @e[type=item,nbt={Item:{id:"culinaryconstruct:culinary_station",count:1}}]',
        5,
    )
    s.cmd("tp @p 0.5 -60 0.5 0 0")
    s.wait(40)
    s.check(
        f"if items entity @p hotbar.* {STATION}[count=1] if items entity @p hotbar.* apple[count=5] "
        "if items entity @p hotbar.* bread[count=1]",
        -5,
    )


SUITES = {"hands": hands, "survival": survival, "station": station, "gallery": gallery, "specials": specials}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--hosts")
    parser.add_argument("--scale", type=int, default=2, choices=(1, 2, 3, 4))
    parser.add_argument(
        "--size",
        type=int,
        nargs=2,
        default=(1280, 720),
        metavar=("WIDTH", "HEIGHT"),
        help="framebuffer size for a local mc-driver scenario",
    )
    parser.add_argument("--mod", type=Path, default=ROOT / "mod")
    parser.add_argument("--render", default="auto", choices=("auto", "headless", "software"))
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if not args.validate_only and not args.hosts:
        parser.error("specify --hosts for live tests")
    if not args.validate_only and tuple(args.size) != (1280, 720):
        parser.error("use --validate-only to generate custom-size mc-driver scenarios")
    if args.size[0] < args.scale * 320 or args.size[1] < args.scale * 240:
        parser.error("Minecraft requires a viewport of at least 320 by 240 GUI units")
    s = Scenario(args.suite, args.scale, *args.size)
    if args.render == "software":
        s.spec["allow_log_patterns"].append("Failed to create backend Vulkan")
    SUITES[args.suite](s)
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.output.resolve() / f"{args.suite}.json"
    path.write_text(json.dumps(s.spec, indent=2) + "\n")
    validation = subprocess.check_output(
        ["marrow", "e2e", "--scenario", path, "--strict-input", "--validate", "--json"]
    )
    info = json.loads(validation)
    if info["failed"] or not info["total_steps"] == info["passed"] > 0:
        raise SystemExit("Incomplete scenario validation")
    print(f"Validated {info['passed']} steps in {args.suite}", flush=True)
    if args.validate_only:
        return
    command = [
        "marrow-fleet",
        "run",
        "--kind",
        "client",
        "--hosts",
        args.hosts,
        "--marrow-runtime",
        "0.3.26",
        *fleet_mod(args.mod),
        "--scenario",
        path,
        "--render",
        args.render,
        "--expect-log",
        "Culinary Station ready",
        "--forbid-log",
        strict_errors(args.render),
        "--timeout",
        "480",
        "--out-dir",
        args.output.resolve(),
    ]
    for step in s.steps:
        if step["type"] == "screenshot":
            command.extend(["--expect-shot", step["save"]])
    raise SystemExit(subprocess.call(command))


if __name__ == "__main__":
    main()
