#!/usr/bin/env python3
"""Remote-client checks. Each run creates a new world and offline test players."""

import json
import subprocess
from argparse import ArgumentParser
from pathlib import Path

from client import BOWL, ROOT, SANDWICH, STATION, strict_errors
from server import ERRORS, fleet_mod


class Peer:
    def __init__(self, name):
        self.name = name
        self.steps = []

    def step(self, kind, **fields):
        self.steps.append({"type": kind, **fields})

    def wait(self, ms=700):
        self.step("wait", ms=ms)

    def ready(self, path, value):
        self.step("assert_state", path=path, equals=value, timeout_ms=45000)

    def cmd(self, text, **fields):
        self.step("server_cmd", text=text, **fields)

    def verify(self, tag, terms):
        token = f"CC_{tag}_OK"
        self.cmd(f"execute {terms} run say {token}", expect_log=f"[Server] {token}", timeout_ms=12000)

    def item(self, slot, item):
        self.cmd(f"item replace entity {self.name} hotbar.{slot} with {item}")

    def count(self, tag, item, expected, who="@a"):
        # /clear with a limit of zero counts the matching items without removal.
        self.cmd(f"execute store result score stock portions run clear {who} {item} 0")
        self.verify(tag, f"if score stock portions matches {expected}")

    def position(self, x=8.5, z=5.2, yaw=0, pitch=18):
        self.cmd(f"tp {self.name} {x} 220 {z} {yaw} {pitch}")
        self.ready("client.player.pos.1", 220)
        self.ready("client.player.pos.0", x)
        self.ready("client.player.pos.2", z)
        self.wait(650)

    def key(self, key, action="tap"):
        self.step("key", key=key, action=action)
        self.wait(300)

    def hand(self, slot):
        self.step("select_hotbar", slot=slot)
        self.ready("client.player.selected_slot", slot)
        self.wait(350)

    def shot(self, name):
        self.step("screenshot", file=name + ".png")

    def state(self, name):
        self.step("state", save_as=name + ".json")

    def barrier(self, name):
        self.step("barrier", name=name, timeout_ms=180000)

    def pointer(self, x, y, button=None, shift=False):
        if shift:
            self.key("left_shift", "down")
        pos = {"x": x + 232, "y": y + 99, "space": "gui"}
        if button is None:
            self.step("mouse_move", **pos)
        else:
            self.step("click", button=button, mods=["shift"] if shift else [], **pos)
        self.wait(650)
        if shift:
            self.key("left_shift", "up")

    def bar(self, i, button="left", shift=True):
        self.pointer(16 + i * 18, 145, button, shift)

    def output(self, button="left", shift=False):
        self.pointer(160, 52, button, shift)

    def name_meal(self, label):
        self.pointer(85, 24, "left")
        self.step("type_text", text=label)
        self.wait(800)

    def interact(self):
        self.step("interact", pos=[8, 220, 8], face="north")

    def open(self):
        self.hand(8)
        self.interact()
        self.ready("client.marrow_screen_open", True)
        self.ready("client.gui_size", [640, 360])
        self.wait()

    def close(self):
        self.key("escape")
        self.ready("client.marrow_screen_open", False)
        self.wait()

    def healthy(self):
        for key in ("trap_count", "quarantined_count", "failed_mods", "dropped_commands"):
            self.ready(key, 0)


def setup(c, block=STATION):
    c.cmd("difficulty normal")
    c.cmd("gamemode survival @a")
    c.cmd("scoreboard objectives add portions dummy")
    c.position()
    c.cmd(f"setblock 8 220 8 {block}")
    c.wait(1000)


def hungry(c, slot):
    # Look away from the station before using the held food.
    c.position(yaw=145, pitch=-8)
    c.hand(slot)
    # Stop before starvation. Otherwise a damage tick followed by natural
    # regeneration can spend saturation before the test samples the meal.
    c.cmd(f"effect give {c.name} minecraft:hunger 3 255 true")
    c.wait(5100)
    c.cmd(f"execute store result score appetite portions run data get entity {c.name} foodLevel")
    c.verify("hungry", "if score appetite portions matches ..12")


def consume(c):
    c.step("use_item", hold_ticks=38)
    c.wait(3000)


def supper():
    c = Peer("Cook")
    setup(c, "crafting_table")
    c.item(0, "bamboo_slab")
    c.item(1, "crafting_table")
    c.hand(8)
    c.interact()
    c.ready("client.menu.title_key", "container.crafting")

    def click(slot):
        c.step("click_menu_slot", slot=slot)
        c.wait(500)

    click(37)
    click(1)
    c.ready("client.menu.slots.0.count", 0)
    click(38)
    click(4)
    c.ready("client.menu.slots.0.item", STATION)
    c.ready("client.menu.slots.0.count", 1)
    c.shot("recipe")
    click(0)
    click(37)
    c.close()
    c.verify(
        "crafted",
        f"if items entity Cook hotbar.0 {STATION}[count=1] "
        "unless items entity Cook hotbar.* minecraft:crafting_table",
    )
    c.cmd("setblock 8 220 8 air")
    c.wait()
    c.step("place", pos=[8, 219, 8], face="up", hotbar_slot=0)
    c.wait(1100)
    c.verify("placed", f"if block 8 220 8 {STATION} unless items entity Cook hotbar.* {STATION}")
    for i, item in enumerate(
        [
            "bowl",
            "milk_bucket",
            "apple",
            'potion[potion_contents={potion:"minecraft:swiftness"}]',
            "rabbit_stew",
            "honey_bottle",
        ]
    ):
        c.item(i, item)
    c.open()
    for i in range(6):
        c.bar(i)
    c.name_meal("Country stew")
    c.pointer(143, 28)
    c.shot("stew")
    c.pointer(160, 52)
    c.key("left_shift", "down")
    c.shot("ingredients")
    c.key("left_shift", "up")
    c.output("right")
    c.verify(
        "returns",
        "if items entity Cook hotbar.0 bucket[count=1] "
        "if items entity Cook hotbar.1 glass_bottle[count=2] if items entity Cook hotbar.2 bowl[count=1]",
    )
    c.close()
    c.verify(
        "cursor",
        f'if items entity Cook hotbar.3 {BOWL}[count=1,custom_name="Country stew"] '
        "unless items entity Cook hotbar.* minecraft:milk_bucket unless items entity Cook hotbar.* minecraft:potion",
    )
    c.count("one_meal", BOWL, 1)
    c.cmd("data get entity Cook Inventory")
    hungry(c, 3)
    c.cmd("effect give Cook minecraft:slowness 45 0")
    c.verify("negative_before", 'if data entity Cook active_effects[{id:"minecraft:slowness"}]')
    c.shot("in-hand")
    consume(c)
    c.cmd("data get entity Cook foodLevel")
    c.cmd("data get entity Cook foodSaturationLevel")
    c.cmd("data get entity Cook active_effects")
    c.verify(
        "fed",
        "if entity @a[nbt={foodLevel:20,foodSaturationLevel:20.0f}] "
        'if data entity Cook active_effects[{id:"minecraft:speed"}] '
        'unless data entity Cook active_effects[{id:"minecraft:slowness"}] '
        f"unless items entity Cook hotbar.* {BOWL}",
    )
    c.count("bowls", "bowl", 2)
    c.count("bottles", "glass_bottle", 2)
    c.count("buckets", "bucket", 1)
    c.shot("fed")
    c.healthy()
    return [c]


def race():
    a, b = Peer("Cook"), Peer("Diner")
    for c in (a, b):
        c.barrier("joined")
    setup(a)
    a.position(x=7.6)
    a.item(0, "bread")
    a.item(1, "cooked_beef")
    for c in (a, b):
        c.barrier("stock")
    b.position(x=9.4)
    for c in (a, b):
        c.open()
        c.barrier("two_menus")
    a.bar(0)
    a.bar(1)
    for c in (a, b):
        c.barrier("filled")
        c.wait()
        c.name_meal("Lunch for " + c.name)
        c.shot("before-race")
        c.barrier("same_revision")
        c.output(shift=True)
        c.wait()
        c.shot("after-race")
        c.close()
        c.barrier("counting")
    a.count("exactly_one_batch", SANDWICH, 2)
    a.verify(
        "paid",
        "unless items entity Cook hotbar.* minecraft:bread "
        "unless items entity Cook hotbar.* minecraft:cooked_beef",
    )
    a.cmd(
        f'execute if items entity Cook hotbar.8 {SANDWICH}[count=2,custom_name="Lunch for Cook"] '
        "run scoreboard players set winner portions 1"
    )
    a.cmd(
        f'execute if items entity Diner hotbar.8 {SANDWICH}[count=2,custom_name="Lunch for Diner"] '
        "run scoreboard players set winner portions 1"
    )
    a.verify("private_labels", "if score winner portions matches 1")
    a.cmd("clear @a")
    a.item(0, "bread 5")
    a.item(1, "apple 3")
    for c in (a, b):
        c.barrier("next_order")
        c.open()
        c.barrier("reopened")
    a.bar(0)
    a.bar(1)
    for c in (a, b):
        c.barrier("second_fill")
    b.position(x=14.5, z=1.1)
    b.output(shift=True)
    b.ready("client.marrow_screen_open", False)
    b.verify("out_of_reach", f"unless items entity Diner hotbar.* {SANDWICH}")
    for c in (a, b):
        c.barrier("far_click")
    a.pointer(52, 52, "right")
    a.shot("carrying")
    b.position(x=9.4)
    for c in (a, b):
        c.barrier("break")
    b.cmd("setblock 8 220 8 air destroy")
    a.ready("client.marrow_screen_open", False)
    a.wait()
    a.count("returned_cursor", "apple", 2)
    a.cmd("execute as @e[type=item,x=8,y=220,z=8,distance=..9] run data get entity @s Item")
    a.verify(
        "unpaid",
        'unless entity @e[type=item,nbt={Item:{id:"culinaryconstruct:sandwich"}}] '
        f"unless items entity Cook hotbar.* {SANDWICH} "
        'if entity @e[type=item,nbt={Item:{id:"minecraft:bread",count:5}}] '
        'if entity @e[type=item,nbt={Item:{id:"minecraft:apple",count:1}}]',
    )
    for c in (a, b):
        c.healthy()
        c.barrier("complete")
    return [a, b]


def restart():
    c = Peer("Cook")
    setup(c)
    for i, item in enumerate(
        ["bowl 3", 'potion[potion_contents={potion:"minecraft:swiftness"}]', "carrot 4", "bread 12"]
    ):
        c.item(i, item)
    c.open()
    c.bar(0)
    c.bar(1)
    c.bar(2)
    c.verify(
        "station_inputs",
        "unless items entity Cook hotbar.* carrot unless items entity Cook hotbar.* potion "
        "unless items entity Cook hotbar.* bowl if items entity Cook hotbar.3 bread[count=12]",
    )
    c.state("before-restart")
    c.name_meal("Temporary")
    c.bar(3, "right", False)
    c.shot("cursor")
    c.step("disconnect", timeout_ms=120000)
    c.step("reconnect", timeout_ms=180000)
    c.ready("client.player.pos.1", 220)
    c.count("logout_cursor", "bread", 12)
    c.open()
    c.shot("restored")
    c.close()
    c.step("restart_server", mode="clean", flush=True, timeout_ms=180000)
    c.step("reconnect", timeout_ms=180000)
    c.ready("client.player.pos.1", 220)
    c.cmd("difficulty normal")
    c.cmd("gamemode survival Cook")
    c.verify("survival_again", "if entity @a[gamemode=survival]")
    c.count("saved_bread", "bread", 12)
    c.verify("saved_station", f"if block 8 220 8 {STATION}")
    c.open()
    c.shot("after-restart")
    c.output()
    c.bar(4, "left", False)
    c.output(shift=True)
    c.close()
    c.cmd("data get entity Cook Inventory")
    c.verify(
        "saved_potion",
        f"if items entity Cook hotbar.4 {BOWL}[count=1,!custom_name] "
        f"if items entity Cook hotbar.8 {BOWL}[count=2] if items entity Cook hotbar.0 glass_bottle[count=1]",
    )
    c.count("three_portions", BOWL, 3)
    hungry(c, 4)
    consume(c)
    c.verify(
        "lasting_effect",
        'if data entity Cook active_effects[{id:"minecraft:speed"}] '
        f"unless items entity Cook hotbar.4 {BOWL}",
    )
    c.count("first_bowl", "bowl", 1)
    c.hand(8)
    consume(c)
    c.count("another_bowl", "bowl", 2)
    c.count("one_left", BOWL, 1)
    c.cmd("setblock 8 219 8 hopper")
    c.wait(1600)
    c.verify(
        "one_carrot",
        "if items block 8 219 8 container.0 minecraft:carrot[count=1] "
        f"unless items block 8 219 8 container.* {BOWL} "
        "unless items block 8 219 8 container.* minecraft:bowl",
    )
    c.healthy()
    return [c]


def capacity():
    c = Peer("Cook")
    setup(c)
    for i, item in enumerate(["bowl", "milk_bucket", "apple"]):
        c.item(i, item)
    c.open()
    for i in range(3):
        c.bar(i)
    c.cmd("give Cook minecraft:stone 2304")
    c.wait(1100)
    c.count("full_pack", "stone", 2304)
    c.output(shift=True)
    c.output("right")
    c.shot("rejected")
    c.verify(
        "rejected",
        f"unless items entity Cook inventory.* {BOWL} unless items entity Cook hotbar.* {BOWL} "
        "unless items entity Cook hotbar.* minecraft:bucket",
    )
    c.item(3, "air")
    c.wait()
    c.output()
    c.verify("vessel_first", "if items entity Cook hotbar.3 minecraft:bucket[count=1]")
    c.item(4, "air")
    c.wait()
    c.close()
    c.count("full_recipe_once", BOWL, 1)
    c.count("single_vessel", "bucket", 1)
    c.count("untouched_stone", "stone", 2176)
    c.cmd("clear Cook")
    for i, item in enumerate(["bread 64", "cooked_beef 2", "apple 4", "carrot 7"]):
        c.item(i, item)
    c.open()
    for i in range(4):
        c.bar(i)
    c.output(shift=True)
    c.shot("variable-batch")
    c.bar(8)
    c.close()
    c.count("changing_recipes", SANDWICH, 11)
    c.verify(
        "groups",
        f"if items entity Cook hotbar.8 {SANDWICH}[count=4] "
        f"if items entity Cook hotbar.7 {SANDWICH}[count=4] "
        f"if items entity Cook hotbar.6 {SANDWICH}[count=3]",
    )
    c.cmd("setblock 8 220 8 air destroy")
    c.wait(850)
    c.verify(
        "unused_base",
        'if entity @e[type=item,nbt={Item:{id:"minecraft:bread",count:57}}] '
        'unless entity @e[type=item,nbt={Item:{id:"culinaryconstruct:sandwich"}}]',
    )
    c.healthy()
    return [c]


def automation():
    """An open menu must see committed hopper changes, including the last removal."""
    c = Peer("Cook")
    setup(c)
    c.open()
    c.cmd("setblock 8 221 8 hopper[facing=down]")
    c.cmd("item replace block 8 221 8 container.0 with bread 2")
    c.cmd("item replace block 8 221 8 container.1 with cooked_beef 2")
    c.cmd("item replace block 8 221 8 container.2 with lava_bucket")
    c.wait(3100)
    c.verify(
        "hopper_filled",
        "if items block 8 221 8 container.2 lava_bucket "
        "unless items block 8 221 8 container.* bread unless items block 8 221 8 container.* cooked_beef",
    )
    c.name_meal("Lunch line")
    c.pointer(148, 32)
    c.shot("hopper")
    c.output("right")
    c.bar(1, "left", False)
    c.verify("one_paid", f'if items entity Cook hotbar.1 {SANDWICH}[count=2,custom_name="Lunch line"]')
    c.cmd("setblock 8 219 8 hopper")
    c.wait(2000)
    c.shot("drained")
    c.output(shift=True)
    c.close()
    c.count("one_purchase", SANDWICH, 2)
    c.verify(
        "one_each_left",
        "if items block 8 219 8 container.* bread[count=1] "
        "if items block 8 219 8 container.* cooked_beef[count=1] "
        f"unless items block 8 219 8 container.* {SANDWICH}",
    )
    c.cmd("setblock 8 221 8 air")
    c.cmd("setblock 8 219 8 polished_deepslate")
    c.cmd("setblock 8 220 8 air")
    c.cmd(f"setblock 8 220 8 {STATION}")
    c.open()
    c.output()
    c.close()
    c.count("no_replacement_copy", SANDWICH, 2)
    c.healthy()
    return [c]


def gestures():
    """Number keys, offhand, split stacks and rejected items on a live connection."""
    c = Peer("Cook")
    setup(c)
    c.item(0, "bread 3")
    c.item(1, "carrot 3")
    c.item(2, "apple 2")
    c.item(3, "stone 2")
    c.cmd("item replace entity Cook weapon.offhand with cooked_beef")
    c.open()
    c.pointer(16, 52)
    c.key("1")
    c.pointer(52, 52)
    c.key("2")
    c.pointer(70, 52)
    c.key("f")
    c.pointer(124, 52)
    c.key("4")
    c.shot("keys")
    c.verify(
        "swapped",
        "unless items entity Cook hotbar.* minecraft:bread "
        "unless items entity Cook hotbar.* minecraft:carrot unless items entity Cook weapon.offhand * "
        "if items entity Cook hotbar.3 minecraft:stone[count=2]",
    )
    c.pointer(160, 52)
    c.key("5")
    c.verify("number_take", f"if items entity Cook hotbar.4 {SANDWICH}[count=2]")
    c.pointer(160, 52)
    c.key("f")
    c.verify("offhand_take", f"if items entity Cook weapon.offhand {SANDWICH}[count=1]")
    c.bar(2, "right", False)
    c.pointer(124, 52, "right")
    c.shot("sparse")
    c.output("right")
    c.bar(5, "left", False)
    c.close()
    c.count("all_paid", SANDWICH, 5)
    c.count("one_remaining", "apple", 1)
    c.count("stone_untouched", "stone", 2)
    c.cmd("setblock 8 220 8 air destroy")
    c.wait()
    c.verify(
        "empty",
        'unless entity @e[type=item,nbt={Item:{id:"minecraft:carrot"}}] '
        'unless entity @e[type=item,nbt={Item:{id:"minecraft:apple"}}] '
        'unless entity @e[type=item,nbt={Item:{id:"minecraft:bread"}}]',
    )
    c.healthy()
    return [c]


def death():
    """A cursor survives an abrupt close without duplicating the station's remaining stacks."""
    c = Peer("Cook")
    setup(c)
    c.item(0, "bread 4")
    c.item(1, "apple 5")
    c.open()
    c.bar(0)
    c.bar(1)
    c.pointer(52, 52, "right")
    c.shot("split")
    c.cmd("kill Cook")
    c.wait(2200)
    c.cmd("data get entity Cook Inventory")
    c.cmd("execute as @e[type=item,x=8,y=220,z=8,distance=..9] run data get entity @s Item")
    c.verify(
        "death_cursor",
        'if entity @e[type=item,nbt={Item:{id:"minecraft:apple",count:3}}] '
        'unless entity @e[type=item,nbt={Item:{id:"culinaryconstruct:sandwich"}}]',
    )
    c.cmd("setblock 8 219 8 hopper")
    c.wait(4000)
    c.verify(
        "paid_nothing",
        "if items block 8 219 8 container.* bread[count=4] "
        "if items block 8 219 8 container.* apple[count=2] "
        f"unless items block 8 219 8 container.* {SANDWICH}",
    )
    c.healthy()
    return [c]


def components():
    """Pass a custom food through the menu. Reject hidden inventories and unsafe remainders."""
    c = Peer("Cook")
    setup(c)
    bowl = 'bowl[custom_name="Blue china",custom_data={mark:17}]'
    food = "paper[food={nutrition:5,saturation:4.25f},consumable={}]"
    unsafe = [
        'carrot[container=[{slot:0,item:{id:"minecraft:diamond"}}]]',
        'apple[use_remainder={id:"minecraft:diamond",count:9}]',
        "cod_bucket",
        "tropical_fish_bucket",
        "lava_bucket",
        "glass_bottle",
    ]
    c.item(0, bowl + " 2")
    c.item(1, food + " 2")
    for i, item in enumerate(unsafe, 2):
        c.item(i, item)
    c.open()
    for i in range(8):
        c.bar(i)
    c.verify("plain_food", "unless items entity Cook hotbar.* paper unless items entity Cook hotbar.* bowl")
    c.verify(
        "unsafe_untouched",
        " ".join(f"if items entity Cook hotbar.{i} {item}" for i, item in enumerate(unsafe, 2)),
    )
    label = "Sunrise picnic with wild raspberries"
    c.name_meal(label + " and honey")
    c.pointer(172, 30)
    c.shot("long-name")
    c.output(shift=True)
    c.close()
    c.cmd("data get entity Cook Inventory")
    c.verify(
        "component_food",
        f'if items entity Cook hotbar.8 {BOWL}[count=2,custom_name="{label[:35]}",'
        "food={nutrition:5,saturation:4.25f}]",
    )
    c.count("no_invented_items", "diamond", 0)
    hungry(c, 8)
    consume(c)
    c.count("one_back", bowl, 1)
    c.count("one_left", BOWL, 1)
    consume(c)
    c.count("both_back", bowl, 2)
    c.count("none_left", BOWL, 0)
    c.verify(
        "still_intact",
        " ".join(f"if items entity Cook hotbar.{i} {item}" for i, item in enumerate(unsafe, 2)),
    )
    c.healthy()
    return [c]


def effects():
    """Milk clears prior effects first even in the last slot. Then test a risky sandwich."""
    c = Peer("Cook")
    setup(c)
    for i, item in enumerate(
        [
            'splash_potion[potion_contents={potion:"minecraft:swiftness"}]',
            'lingering_potion[potion_contents={potion:"minecraft:night_vision"}]',
            "milk_bucket",
            "bowl",
            "carrot",
        ]
    ):
        c.item(i, item)
    c.open()
    for i in (3, 0, 1, 4, 2):
        c.bar(i)
    c.output(shift=True)
    c.close()
    c.verify("last_milk", f"if items entity Cook hotbar.8 {BOWL}[count=1]")
    c.count("two_potions", "glass_bottle", 2)
    c.count("empty_bucket", "bucket", 1)
    hungry(c, 8)
    c.cmd("effect give Cook minecraft:slowness 45 0")
    consume(c)
    c.cmd("data get entity Cook active_effects")
    c.verify(
        "clean_slate",
        'if data entity Cook active_effects[{id:"minecraft:speed"}] '
        'if data entity Cook active_effects[{id:"minecraft:night_vision"}] '
        'unless data entity Cook active_effects[{id:"minecraft:slowness"}]',
    )
    c.count("empty_bowl", "bowl", 1)
    c.count("no_stew", BOWL, 0)
    c.cmd("effect clear Cook")
    c.cmd("clear Cook")
    c.position()
    for i, item in enumerate(["bread", "pufferfish", "golden_apple"]):
        c.item(i, item)
    c.open()
    for i in range(3):
        c.bar(i)
    c.output(shift=True)
    c.close()
    c.verify("risk", f"if items entity Cook hotbar.8 {SANDWICH}[count=1]")
    c.cmd("data get entity Cook Inventory")
    hungry(c, 8)
    c.cmd("execute store result score start portions run data get entity Cook foodLevel")
    c.verify("room", "if score start portions matches ..10")
    consume(c)
    effects = ("absorption", "regeneration", "hunger", "poison", "nausea")
    required = ",".join('{id:"minecraft:' + effect + '"}' for effect in effects)
    c.verify("all_five", "if entity @a[nbt={active_effects:[" + required + "]}]")
    c.cmd("data get entity Cook active_effects")
    c.cmd("execute store result score fed portions run data get entity Cook foodLevel")
    c.cmd("scoreboard players operation fed portions -= start portions")
    c.verify("ten_points", "if score fed portions matches 10")
    c.count("no_sandwich", SANDWICH, 0)
    c.shot("effects")
    c.healthy()
    return [c]


def settings():
    """Exercise the five server options with a client and a live hopper."""
    c = Peer("Cook")
    setup(c)
    denied = ["golden_carrot", "pumpkin_pie", "potato", "water_bucket"]
    c.item(0, "bread")
    c.item(1, "apple")
    for i, item in enumerate(denied, 2):
        c.item(i, item)
    c.open()
    for i in range(6):
        c.bar(i)
    c.verify(
        "limits", " ".join(f"if items entity Cook hotbar.{i} {item}" for i, item in enumerate(denied, 2))
    )
    c.pointer(160, 52)
    c.key("left_shift", "down")
    c.shot("nutrition")
    c.key("left_shift", "up")
    c.output(shift=True)
    c.close()
    c.cmd("data get entity Cook Inventory")
    c.verify(
        "portions",
        f"if items entity Cook hotbar.8 {SANDWICH}[count=3] "
        'if data entity Cook Inventory[{Slot:8b}].components."minecraft:food"{nutrition:3}',
    )
    c.item(0, "bowl")
    c.item(1, "bread")
    c.open()
    c.bar(0)
    c.bar(1)
    c.close()
    c.verify(
        "bread_tag", "if items entity Cook hotbar.1 bread[count=1] unless items entity Cook hotbar.0 bowl"
    )
    c.cmd("setblock 8 221 8 hopper")
    for i, item in enumerate(["bread", *denied[:3], "carrot"]):
        c.cmd(f"item replace block 8 221 8 container.{i} with {item}")
    c.wait(2400)
    c.verify(
        "filter",
        "if items block 8 221 8 container.0 bread "
        "if items block 8 221 8 container.1 golden_carrot "
        "if items block 8 221 8 container.2 pumpkin_pie "
        "if items block 8 221 8 container.3 potato "
        "unless items block 8 221 8 container.* carrot",
    )
    c.open()
    c.output(shift=True)
    c.close()
    c.count("carrot_bowl", BOWL, 1)
    c.count("all_sandwiches", SANDWICH, 3)
    c.healthy()
    return [c]


def hands():
    """Use the normal right mouse action on the station with both hands occupied in turn."""
    c = Peer("Cook")
    setup(c)
    c.position(pitch=21)
    c.hand(8)
    for n, (slot, item) in enumerate(
        (
            ("hotbar.8", "water_bucket"),
            ("hotbar.8", "lava_bucket"),
            ("weapon.offhand", "water_bucket"),
            ("weapon.offhand", "stone"),
            ("hotbar.8", "splash_potion"),
            ("hotbar.8", "snowball"),
            ("hotbar.8", "powder_snow_bucket"),
        )
    ):
        if n:
            c.cmd("clear Cook")
        c.cmd(f"item replace entity Cook {slot} with {item}")
        c.wait()
        c.step("use_item", hold_ticks=2)
        c.ready("client.marrow_screen_open", True)
        c.wait()
        c.verify(f"open{n}", f"if items entity Cook {slot} {item} if block 8 220 7 air")
        c.close()
        c.verify(f"closed{n}", f"if items entity Cook {slot} {item} if block 8 220 7 air")

    # With the menu closed, an ordinary use away from the station still works.
    c.cmd("clear Cook")
    c.item(8, "water_bucket")
    c.position(yaw=180, pitch=65)
    c.step("use_item", hold_ticks=2)
    c.wait()
    c.verify("poured", "if items entity Cook hotbar.8 bucket if block 8 220 4 water")
    c.healthy()
    return [c]


def batch():
    """Stress the paid result with a full station and five successive recipe changes."""
    c = Peer("Cook")
    setup(c)
    foods = ["bread", "cooked_beef", "apple", "carrot", "baked_potato", "beetroot"]
    for i, item in enumerate(foods):
        c.item(i, f"{item} 64")
    c.open()
    for i in range(6):
        c.bar(i)
    # The edit control must stop before the extra four characters.
    label = "The Very Best Lunch in the Village!"
    assert len(label) == 35
    c.name_meal(label + "Oops")
    c.pointer(147, 65)
    c.shot("limit")
    c.output(shift=True)
    c.wait(1600)
    c.close()
    c.count("three_stacks", f'{SANDWICH}[custom_name="{label}"]', 192)
    c.count("no_others", SANDWICH, 192)
    for i, food in enumerate(foods):
        c.count(f"consumed{i}", food, 0)
    c.cmd("clear Cook")
    for i, item in enumerate(foods):
        c.item(i, f"{item} {i or 6}")
    c.open()
    for i in range(6):
        c.bar(i)
    c.name_meal("Mixed bags")
    c.output(shift=True)
    c.close()
    # The successive hunger totals are 26, 18, 14, 11 and 6.
    c.count("five_recipes", f'{SANDWICH}[custom_name="Mixed bags"]', 10)
    c.count("all", SANDWICH, 10)
    c.open()
    c.pointer(16, 52, "left", True)
    c.output(shift=True)
    c.close()
    c.count("leftover", "bread", 1)
    c.count("still_ten", SANDWICH, 10)
    c.verify("no_drops", "unless entity @e[type=item,distance=..24,x=8,y=220,z=8]")
    c.healthy()
    return [c]


def overflow():
    """Follow a partial merge and a full-stack cursor drop all the way back into inventory."""
    c = Peer("Cook")
    setup(c)
    c.item(0, "apple 17")
    c.item(1, "apple 61")
    c.open()
    c.bar(0)
    c.cmd("give Cook stone 2240")
    c.wait()
    c.count("occupied", "stone", 2240)
    c.pointer(52, 52, "left")
    c.close()
    c.count("merged_only", "apple", 64)
    c.verify(
        "unmerged_only",
        'if entity @e[type=item,nbt={Item:{id:"minecraft:apple",count:14}}] '
        "if items entity Cook hotbar.1 apple[count=64]",
    )
    c.item(0, "air")
    c.cmd("tp Cook @e[type=item,sort=nearest,limit=1]")
    c.wait(1600)
    c.count("all_apples", "apple", 78)
    c.verify("picked_up", "unless entity @e[type=item,x=8,y=220,z=8,distance=..16]")
    c.position()
    c.cmd("clear Cook")
    c.item(0, "bread")
    c.item(1, "cooked_beef")
    c.open()
    c.bar(0)
    c.bar(1)
    c.cmd("give Cook stone 2304")
    c.wait()
    c.count("full", "stone", 2304)
    c.name_meal("Takeaway")
    c.output()
    c.close()
    c.verify(
        "whole_batch",
        'if entity @e[type=item,nbt={Item:{id:"culinaryconstruct:sandwich",count:2}}] '
        f"unless items entity Cook hotbar.* {SANDWICH} unless items entity Cook inventory.* {SANDWICH}",
    )
    c.item(2, "air")
    c.cmd("tp Cook @e[type=item,sort=nearest,limit=1]")
    c.wait(1600)
    c.verify("label", f'if items entity Cook hotbar.2 {SANDWICH}[count=2,custom_name="Takeaway"]')
    c.count("two_paid", SANDWICH, 2)
    c.cmd("setblock 8 220 8 air")
    c.wait()
    c.verify("no_extras", "unless entity @e[type=item,x=8,y=220,z=8,distance=..16]")
    c.count("stone_left", "stone", 2240)
    c.healthy()
    return [c]


def stacked():
    """Account for decorated bowls even when eating a stack with no free space."""
    c = Peer("Cook")
    setup(c)
    china = 'bowl[custom_name="Red rim",custom_data={pattern:2}]'
    c.item(0, f"{china} 2")
    c.item(1, "carrot 2")
    c.open()
    c.bar(0)
    c.bar(1)
    c.name_meal("Garden snack")
    c.output(shift=True)
    c.close()
    c.cmd("give Cook stone 2240")
    c.wait()
    c.count("full", "stone", 2240)
    c.verify("one_stack", f'if items entity Cook hotbar.8 {BOWL}[count=2,custom_name="Garden snack"]')
    c.count("no_early_bowls", "bowl", 0)
    hungry(c, 8)
    consume(c)
    c.count("one_left", BOWL, 1)
    c.count("still_full", "stone", 2240)
    c.cmd("execute as @e[type=item,x=8,y=220,z=8,distance=..16] run data get entity @s Item")
    c.verify(
        "first_dropped",
        'if entity @e[type=item,x=8,y=220,z=8,distance=..16,nbt={Item:{id:"minecraft:bowl",count:1}}] '
        f'if items entity Cook hotbar.8 {BOWL}[count=1,custom_name="Garden snack"]',
    )
    c.count("nothing_duplicated", "bowl", 0)
    consume(c)
    c.count("no_meals_left", BOWL, 0)
    c.verify("last_in_hand", f"if items entity Cook hotbar.8 {china}")
    c.cmd("tp Cook @e[type=item,sort=nearest,limit=1]")
    c.wait(1800)
    c.count("matching_pair", china, 2)
    c.count("only_two", "bowl", 2)
    c.count("kept_all_stone", "stone", 2240)
    c.cmd("setblock 8 220 8 air")
    c.wait()
    c.verify("no_extras", "unless entity @e[type=item,x=8,y=220,z=8,distance=..16]")
    c.healthy()
    return [c]


def tableware():
    """Charge every filling, return every container, then recover both base bowls by eating."""
    c = Peer("Cook")
    setup(c)
    ingredients = ["honey_bottle 2", "mushroom_stew", "rabbit_stew", "beetroot_soup", "suspicious_stew"]
    for i, item in enumerate(["bowl 2", *ingredients]):
        c.item(i, item)
    c.open()
    for i in range(6):
        c.bar(i)
    c.output(shift=True)
    c.close()
    c.count("bowls_at_craft", "bowl", 4)
    c.count("bottles_at_craft", "glass_bottle", 2)
    c.count("two_meals", BOWL, 2)
    c.verify(
        "two_recipes",
        'if data entity Cook Inventory[{Slot:8b}].components."minecraft:food"{nutrition:28} '
        'if data entity Cook Inventory[{Slot:7b}].components."minecraft:food"{nutrition:6}',
    )
    for item in ingredients:
        kind = item.split()[0]
        c.count(f"charged_{kind}", kind, 0)
    hungry(c, 7)
    c.cmd("effect give Cook minecraft:poison 45 0 true")
    consume(c)
    c.verify("honey_no_cure", 'if data entity Cook active_effects[{id:"minecraft:poison"}]')
    c.cmd("effect clear Cook")
    c.count("fifth_bowl", "bowl", 5)
    c.count("one_left", BOWL, 1)
    hungry(c, 8)
    consume(c)
    c.count("last_bowl", "bowl", 6)
    c.count("no_food", BOWL, 0)
    c.count("still_two", "glass_bottle", 2)
    c.cmd("setblock 8 220 8 air")
    c.wait()
    c.verify("nothing_inside", "unless entity @e[type=item,x=8,y=220,z=8,distance=..16]")
    c.healthy()
    return [c]


def picnic():
    """Pass named meals through a real chest, a server restart and a second player's inventory."""
    a, b = Peer("Cook"), Peer("Diner")
    china = 'bowl[custom_name="Green china",custom_data={owner:3}]'
    soup = f'{BOWL}[count=1,custom_name="Orchard stew"]'
    club = f'{SANDWICH}[count=2,custom_name="For the road"]'

    def meet(label):
        for c in (a, b):
            c.barrier(label)

    def chest(c):
        c.hand(6)
        c.interact()
        c.ready("client.menu.title_key", "container.chest")
        c.wait()

    def move(c, source, target):
        for slot in (source, target):
            c.step("click_menu_slot", slot=slot)
            c.wait(500)

    meet("joined")
    setup(a)
    meet("daylight")
    b.position(x=14.5)
    for i, item in enumerate(
        [china, 'potion[potion_contents={potion:"minecraft:swiftness"}]', "apple", "bread", "cooked_beef"]
    ):
        a.item(i, item)
    a.open()
    for i in range(3):
        a.bar(i)
    a.name_meal("Orchard stew")
    a.output(shift=True)
    a.close()
    a.open()
    a.bar(3)
    a.bar(4)
    a.name_meal("For the road")
    a.output(shift=True)
    a.close()
    a.verify("cooked", f"if items entity Cook hotbar.8 {soup} if items entity Cook hotbar.7 {club}")
    a.cmd("setblock 8 220 8 chest")
    a.wait()
    chest(a)
    move(a, 62, 0)
    move(a, 61, 1)
    a.close()
    contents = f"if items block 8 220 8 container.0 {soup} if items block 8 220 8 container.1 {club}"
    a.verify("packed", contents)
    a.count("no_meals_at_home", BOWL, 0)
    a.count("no_lunch_at_home", SANDWICH, 0)
    a.position(x=12.5)
    meet("packed")
    b.position()
    for c in (a, b):
        c.step("disconnect", timeout_ms=120000)
    meet("offline")
    a.step("restart_server", mode="clean", flush=True, timeout_ms=180000)
    meet("saved")
    for c in (a, b):
        c.step("reconnect", timeout_ms=180000)
        c.ready("client.player.pos.1", 220)
    meet("back")
    # The disposable server resets its default difficulty on restart.
    b.cmd("difficulty normal")
    b.cmd("gamemode survival @a")
    b.verify(
        "survival", "if entity @a[name=Diner,gamemode=survival] if entity @a[name=Cook,gamemode=survival]"
    )
    b.verify("still_packed", contents)
    b.count("kept_the_bottle", "glass_bottle", 1, "Cook")
    chest(b)
    b.ready("client.menu.slots.0.item", BOWL)
    b.ready("client.menu.slots.1.count", 2)
    b.step("mouse_move", x=248, y=121, space="gui")
    b.key("left_shift", "down")
    b.shot("packed-meals")
    b.key("left_shift", "up")
    move(b, 0, 62)
    move(b, 1, 61)
    b.close()
    b.verify(
        "collected",
        f"if items entity Diner hotbar.8 {soup} if items entity Diner hotbar.7 {club} "
        "unless items block 8 220 8 container.* *",
    )
    hungry(b, 8)
    consume(b)
    b.verify("carried_effect", 'if data entity Diner active_effects[{id:"minecraft:speed"}]')
    b.count("china", china, 1, "Diner")
    b.count("no_more_stew", BOWL, 0)
    b.hand(7)
    consume(b)
    b.count("saved_for_later", SANDWICH, 1)
    b.count("one_return", "bowl", 1)
    b.verify("intact", f'if items entity Diner hotbar.7 {SANDWICH}[count=1,custom_name="For the road"]')
    for c in (a, b):
        c.healthy()
    meet("complete")
    return [a, b]


SUITES = {
    "picnic": picnic,
    "tableware": tableware,
    "stacked": stacked,
    "overflow": overflow,
    "batch": batch,
    "hands": hands,
    "settings": settings,
    "effects": effects,
    "components": components,
    "death": death,
    "gestures": gestures,
    "automation": automation,
    "capacity": capacity,
    "restart": restart,
    "race": race,
    "supper": supper,
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--hosts", required=True)
    parser.add_argument("--mod", type=Path, default=ROOT / "mod")
    parser.add_argument("--render", default="auto", choices=("auto", "software", "headless"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    cmd = [
        "marrow-fleet",
        "run",
        "--kind",
        "multiplayer",
        "--marrow-runtime",
        "0.3.26",
        *fleet_mod(args.mod),
        "--hosts",
        args.hosts,
        "--out-dir",
        args.output.resolve(),
        "--level-type",
        "default",
        "--level-seed",
        "42",
        "--mp-width",
        "1280",
        "--mp-height",
        "720",
        "--timeout",
        "650",
        "--stop-timeout",
        "90",
        "--render",
        args.render,
        "--cmd-delay",
        "0.28",
        "--post-cmd-wait",
        "2",
        "--server-cmd",
        "forceload add 8 8",
        "--server-cmd",
        "fill 0 219 0 15 219 15 polished_deepslate",
        "--server-cmd",
        "setworldspawn 8 220 5",
        "--server-cmd",
        "time set 3000",
        "--forbid-log",
        strict_errors(args.render),
        "--server-forbid-log",
        ERRORS,
        "--expect-log",
        "Culinary Station ready",
        "--server-expect-log",
        "Culinary Station ready",
    ]
    if args.suite == "settings":
        cmd.extend(["--mod-config", ROOT / "tests" / "culinary-construct.bcfg"])
    for peer in SUITES[args.suite]():
        path = args.output.resolve() / f"{peer.name}.json"
        path.write_text(json.dumps({"name": args.suite, "steps": peer.steps}, indent=2) + "\n")
        cmd.extend(["--client", f"{peer.name}={path}"])
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
