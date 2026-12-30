"""A survival-size bakery in the disposable superflat test world."""


def build(s):
    """Construct the set with ordinary vanilla blocks. Coordinates are relative to the floor."""

    def place(x, y, z, name):
        s.cmd(f"setblock {x} {y - 60} {z} {name}")

    def fill(x1, y1, z1, x2, y2, z2, name):
        s.cmd(f"fill {x1} {y1 - 60} {z1} {x2} {y2 - 60} {z2} {name}")

    s.cmd("time set 2000")
    s.cmd("tp @p 2.05 -60 -1.3 37 22")
    fill(-8, -1, -6, 7, -1, 6, "spruce_planks")
    for x in (-7, -4, 0, 4, 7):
        fill(x, -1, -6, x, -1, 6, "stripped_spruce_log[axis=z]")
    # Timber walls, sunny south window and a planted sill.
    fill(-6, 0, 4, 6, 5, 4, "smooth_sandstone")
    fill(-6, 0, -5, -6, 5, 3, "smooth_sandstone")
    fill(6, 0, -5, 6, 5, 3, "smooth_sandstone")
    fill(6, 0, -5, 6, 0, 3, "dark_oak_planks")
    fill(6, 4, -5, 6, 4, 3, "stripped_dark_oak_log[axis=z]")
    fill(6, 0, 1, 6, 5, 1, "dark_oak_log")
    fill(6, 1, -2, 6, 3, 0, "air")
    fill(7, 0, -3, 8, 1, 0, "oak_leaves[persistent=true]")
    fill(5, 0, -2, 5, 0, 2, "barrel[facing=west]")
    place(5, 1, 0, "potted_oxeye_daisy")
    fill(-6, 0, 4, 6, 0, 4, "dark_oak_planks")
    fill(-6, 0, -5, -6, 0, 3, "dark_oak_planks")
    for x in (-6, -3, 1, 5):
        fill(x, 0, 4, x, 5, 4, "dark_oak_log")
    for z in (-4, 0, 3):
        fill(-6, 0, z, -6, 5, z, "dark_oak_log")
    fill(-6, 4, 4, 6, 4, 4, "stripped_dark_oak_log[axis=x]")
    fill(-6, 4, -5, -6, 4, 3, "stripped_dark_oak_log[axis=z]")
    fill(-2, 1, 4, 0, 3, 4, "air")
    fill(-1, 1, 4, -1, 3, 4, "spruce_fence")
    fill(-5, 0, 5, 4, 0, 7, "azalea_leaves[persistent=true]")
    fill(-4, 1, 6, -3, 2, 7, "flowering_azalea_leaves[persistent=true]")
    fill(0, 1, 7, 3, 2, 7, "oak_leaves[persistent=true]")
    fill(-6, 5, -5, 6, 5, 5, "spruce_planks")
    for x in (-4, 2):
        fill(x, 4, -5, x, 4, 3, "dark_oak_log[axis=z]")
        place(x, 3, 2, "lantern[hanging=true]")
    fill(-6, 1, -3, -6, 3, -1, "air")
    fill(-6, 1, -2, -6, 3, -2, "spruce_fence")
    fill(-8, 0, -3, -7, 1, 2, "oak_leaves[persistent=true]")
    # Cabinet and open hearth.
    fill(-5, 0, 3, 5, 0, 3, "barrel[facing=north]")
    fill(-5, 0, -3, -5, 0, 2, "barrel[facing=east]")
    for x, block in enumerate(
        [
            "furnace[facing=north]",
            "smoker[facing=north]",
            "stripped_oak_log",
            "water_cauldron[level=3]",
            "stripped_oak_log",
            "bookshelf",
            "stripped_spruce_log",
            "crafting_table",
        ],
        -5,
    ):
        place(x, 0, 3, block)
    fill(-5, 1, 4, -4, 3, 4, "bricks")
    fill(-5, 2, 3, -4, 3, 3, "mud_bricks")
    fill(-5, 2, 2, -4, 2, 2, "brick_slab[type=top]")
    place(-5, 1, 3, "lantern")
    place(-3, 1, 3, "potted_fern")
    place(-1, 1, 3, "potted_red_tulip")
    place(0, 1, 3, "potted_azure_bluet")
    place(1, 1, 3, "lantern")
    fill(2, 2, 3, 5, 2, 3, "spruce_slab[type=top]")
    place(4, 1, 3, "potted_fern")
    place(2, 3, 3, "potted_fern")
    place(4, 3, 3, "flower_pot")
    place(-5, 1, 2, "pumpkin")
    place(-5, 1, 1, "melon")
    place(-5, 1, -1, "potted_dandelion")
    place(-5, 1, -3, "lantern")
    # Short island with the two visible tool racks at its near end.
    place(-2, 0, 0, "stripped_spruce_log")
    place(-1, 0, 0, "barrel[facing=north]")
    place(-2, 1, 0, "cake")
    place(-3, 0, -1, "red_carpet")
    fill(-4, 0, -3, -2, 0, -2, "red_carpet")
    place(0, 0, 0, "culinaryconstruct:culinary_station")
    s.wait(30)


def gallery(s):
    s.spec["options"].update(chatVisibility=2, notificationDisplayTime=0.5, graphicsMode=1)
    build(s)
    s.block([0, -60, 0], "culinaryconstruct:culinary_station")
    s.key("f1")
    s.state("hud_hidden", True)
    s.shot("counter")
    s.cmd("tp @p 1.85 -60 -0.93 43 26")
    s.wait()
    s.shot("close")
    s.cmd("tp @p 1.20 -60 -1.85 17 18")
    s.wait()
    s.shot("window")
    s.key("f1")
    s.state("hud_hidden", False)
    s.cmd("gamemode survival @p")
    for i, item in enumerate(
        ["bread 4", "cooked_beef", "baked_potato", "baked_potato", "carrot", "beetroot", "bowl 3", "apple 4"]
    ):
        s.item(i, item)
    for i, item in enumerate(
        [
            "fishing_rod",
            "iron_axe",
            "water_bucket",
            "milk_bucket",
            "honey_bottle 2",
            "sweet_berries 6",
            "cooked_salmon 2",
            "mushroom_stew",
            "pumpkin_pie 2",
        ]
    ):
        s.cmd(f"item replace entity @p inventory.{18 + i} with {item}")
    s.wait(35)
    s.menu()
    for i, x in enumerate((16, 52, 70, 88, 106, 124)):
        s.pointer(16 + 18 * i, 145, "left")
        s.pointer(x, 52, "left")
    s.label("The Market Club")
    s.pointer(175, 38)
    s.wait(60)
    s.shot("club")
    s.pointer(167, 52)
    s.key("left_shift", "down")
    s.shot("club-ingredients")
    s.key("left_shift", "up")
    s.pointer(160, 52, "left")
    s.pointer(16, 145, "left")
    s.pointer(16, 52, "left", True)
    s.close()
    s.check(
        'if items entity @p hotbar.0 culinaryconstruct:sandwich[count=3,custom_name="The Market Club"]', -4
    )
    s.act("select_hotbar", slot=0)
    s.cmd("tp @p 1.95 -60 -1.40 26 20")
    s.wait(90)
    s.shot("lunch")
    s.cmd("tp @p 1.58 -60 0.76 -167 -9")
    s.wait(18)
    s.key("f5")
    s.key("f5")
    s.key("f1")
    s.shot("cook")


def specials(s):
    """Build two rows of real station output. Frames receive copies from the player's hand."""
    s.spec["options"].update(chatVisibility=2, notificationDisplayTime=0.5, graphicsMode=1)
    build(s)
    s.cmd("fill -4 -60 -5 4 -56 -5 spruce_planks")
    for x in (-3, 3):
        s.cmd(f"fill {x} -60 -5 {x} -56 -5 dark_oak_log")
        s.cmd(f"setblock {x} -60 -4 barrel[facing=south]")
        s.cmd(f"setblock {x} -59 -4 potted_fern")
        s.cmd(f"setblock {x} -57 -4 lantern[hanging=true]")
        s.cmd(f"setblock {x} -56 -4 spruce_planks")
    s.cmd("fill -2 -57 -5 2 -57 -5 dark_oak_log[axis=x]")
    s.cmd("fill -2 -60 -5 2 -60 -5 dark_oak_log[axis=x]")
    s.cmd("fill -2 -60 -4 2 -60 -4 spruce_stairs[facing=north,half=top]")
    s.cmd("tp @p 1.20 -60 -1.85 17 18")
    s.cmd("gamemode survival @p")
    s.item(0, "glow_item_frame 10")
    s.cmd("tp @p 0.5 -60 -1.40 180 -7")
    s.wait(20)
    for y in (-58, -59):
        for x in range(-2, 3):
            s.act("place", pos=[x, y, -5], face="south", hotbar_slot=0)
            s.wait(8)
    s.check("unless items entity @p hotbar.0 glow_item_frame", 28)
    s.cmd("tp @p 1.20 -60 -1.85 17 18")
    club = ["sweet_berries", "cooked_beef", "carrot", "baked_potato", "melon_slice"]
    sides = [
        ["pumpkin_pie"],
        ["sweet_berries", "melon_slice"],
        ["baked_potato", "carrot", "cooked_salmon"],
        ["milk_bucket", "carrot", "potato", "beetroot"],
        [
            'potion[potion_contents={potion:"minecraft:swiftness"}]',
            "cooked_cod",
            "baked_potato",
            "beetroot",
            "carrot",
        ],
    ]
    for i in range(10):
        base = "bread" if i < 5 else "bowl"
        expected = "sandwich" if i < 5 else "food_bowl"
        fillings = club[: i + 1] if i < 5 else sides[i - 5]
        for at, item in enumerate([base, *fillings]):
            s.item(at, item)
        s.menu()
        for j in range(len(fillings) + 1):
            s.pointer(16 + 18 * j, 145, "left")
            s.pointer(16 if j == 0 else 34 + 18 * j, 52, "left")
        if i == 9:
            s.label("Harbour Chowder")
            s.pointer(172, 29)
            s.wait(25)
            s.shot("chowder")
            s.pointer(167, 52)
            s.key("left_shift", "down")
            s.shot("chowder-ingredients")
            s.key("left_shift", "up")
        s.pointer(160, 52, "left")
        s.pointer(142, 145, "left")
        s.close()
        s.check(f"if items entity @p hotbar.7 culinaryconstruct:{expected}", 8 + i)
        x, y = i % 5 - 1.5, -57.5 if i < 5 else -58.5
        target = f"@e[type=glow_item_frame,x={x},y={y},z=-3.98,distance=..0.4,limit=1]"
        s.cmd(f"item replace entity {target} contents from entity @p hotbar.7")
        s.check(f"if items entity {target} contents culinaryconstruct:{expected}", 18 + i)
        if i != 9:
            s.cmd(f"item replace entity @p inventory.{18 + i} from entity @p hotbar.7")
            s.item(7, "air")
    s.cmd("tp @p 0.5 -60 -0.34 180 -5")
    s.wait(25)
    s.key("f1")
    s.state("hud_hidden", True)
    s.shot("specials")
    s.cmd("tp @p 0.5 -60 -0.97 180 -7")
    s.wait(18)
    s.shot("frames")
    s.cmd("tp @p 0.5 -60 -1.80 180 -8")
    s.wait(7)
    s.cmd("setblock 0 -60 -1 spruce_slab[type=bottom]")
    s.cmd("tp @p 0.5 -59.5 -0.54 180 2")
    s.wait(18)
    s.shot("specials-front")
    s.cmd("setblock 0 -60 -1 air")
    s.cmd("tp @p 1.66 -60 0.76 -167 -6")
    s.key("f1")
    s.act("select_hotbar", slot=7)
    s.wait(60)
    s.key("f5")
    s.key("f5")
    s.key("f1")
    s.wait(15)
    s.shot("chef")
