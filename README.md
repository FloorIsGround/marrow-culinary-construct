# Culinary Construct for Marrow

Make a sandwich from whatever is in your pack, or put a potion in tonight’s stew. This is an unofficial Blood port of [TheIllusiveC4’s Culinary Construct 5.2.1](https://www.curseforge.com/minecraft/mc-mods/culinary-construct/files/4814120) for **Minecraft 26.4.1** and **Marrow 0.3.26**.

<!-- release-gallery -->
![From one filling to five, with bowls and stews on the shelf below.](docs/media/specials.png)

[Download 0.1.0](https://github.com/FloorIsGround/marrow-culinary-construct/releases/tag/v0.1.0) · Install on both client and server · [Release checks](release/README.md)

<details>
<summary>More gameplay screenshots</summary>

![A player stands at the Culinary Station in a kitchen.](docs/media/cook.png)

A player stands at the Culinary Station in a kitchen.

![The Market Club makes three sandwiches. Hold Shift to see the five fillings.](docs/media/club-ingredients.png)

The Market Club makes three sandwiches. Hold Shift to see the five fillings.

![A potion of swiftness, cooked cod, baked potato, beetroot and carrot make Harbour Chowder.](docs/media/chowder.png)

A potion of swiftness, cooked cod, baked potato, beetroot and carrot make Harbour Chowder.

![The Culinary Station has a cutting board on top and utensils hanging on its sides.](docs/media/counter.png)

The Culinary Station has a cutting board on top and utensils hanging on its sides.

</details>

<!-- /release-gallery -->

## Your first meal

1. Put a **wooden slab directly above a crafting table** in a crafting grid. Place the Culinary Station and use it.
2. Put bread or a bowl on the left. Add food to any of the five middle slots. Stacks are fine. A serving takes one item from each occupied slot.
3. For stew, start with a bowl and add a water bucket, milk bucket or potion alongside the food. A red cross means the current combination cannot make a meal.
4. Give the result a name, up to 35 characters, or leave the field blank. Hover over the result and hold **Shift** to see each filling.
5. Take the result with either mouse button. **Shift-click** to make as many servings as fit. If one filling runs out, the next serving uses the ingredients that remain.

Sandwiches split the food value across a batch. Bowls always make one meal. More variety generally increases saturation. Repeating one filling can lower it. Effects from foods and potions carry over, including unpleasant ones. Milk clears existing effects before the meal applies new ones.

| Base | Fillings | Result with default settings |
| --- | --- | --- |
| Bread | Apple | One Tasty sandwich worth 9 hunger points |
| Bread | Steak | Two Tasty sandwiches worth 7 points each |
| Bowl | Apple | One Average bowl worth 4 points |
| Bowl | Carrot and a potion of swiftness | One stew worth 3 points that grants Speed |

### Containers and shared stations

The ingredients stay in the station when you leave. Everyone at a station sees the same inputs. Each player has a private name field. The server rechecks the ingredients when someone takes a meal.

Buckets, bottles and the bowls from soup ingredients come back at crafting time. The bowl you used as the base comes back after eating. If you eat from a stack with a full inventory, look for the empty bowl on the ground. Leave space in your inventory for the returns. If a complete serving and its containers cannot fit, the station leaves that serving untouched.

Hoppers can move the six inputs. The result slot is a preview, so a hopper underneath can **drain the ingredients**. Break the station to recover what is still inside.

## Server settings

Marrow stores these options in `config/culinary-construct.bcfg`. Change the file with the game or server stopped and start it again. The server controls recipes and shares its settings with clients.

| Key | Default | Meaning |
| --- | --- | --- |
| `maxFoodPerSandwich` | `10` | Hunger points per sandwich, from 1 to 100. A batch fits in one stack of up to 64. |
| `maxIngredientFood` | `-1` | Maximum hunger value of a filling, up to 100. Use −1 for no limit. |
| `maxIngredientSaturation` | `-1.0` | Maximum saturation modifier of a filling, up to 100. Use −1 for no limit. |
| `ingredientBlacklist` | empty | Comma-separated item IDs or `#` item tags, such as `minecraft:potato, #minecraft:fishes`. |
| `showNutritionInfo` | `false` | Show hunger and saturation per serving in the Shift tooltip. |

The limits apply to the filling row. A bread excluded from that row can still be a base. Packs can extend the [bread and bowl item tags](mod/data/culinaryconstruct/tags/item). The [behavior notes](docs/behavior.md) cover custom foods, safety limits and differences from the Forge version.

## Build and install

Version **0.1.0** uses the same mod on both sides. Use [Marrow 0.3.26](https://github.com/MarrowMC/marrow/releases/tag/v0.3.26), its matching SDK and native library, Blood 0.0.26 and a compatible Clang. Put `marrow` and `blood` on your path. Set `MARROW_SDK` to the SDK directory, `MARROW_LIB` to the native Marrow library and `BLOOD_CC` to the compiler.

Run from the checkout root with Python 3.10 or newer. Choose a new output folder each time.

```sh
python3 tools/check.py --output build/local
```

To try the mod alone, point a Marrow instance’s `-Dmarrow.clot=` JVM option at the absolute path of `build/local/culinary-construct.clot`. Build from the same source on each target platform. The checker also writes the two portable source layers to `build/local/dist/`. See [rebuilding and testing](docs/verification.md) for the exact commands and how to make a modified build.

## Credits and license

Original mod and artwork by **TheIllusiveC4 / Illusive Soulworks**. This independent port licenses its clean-room Blood code under [MIT](LICENSE-MIT) and bundles the 21 original in-game textures under [LGPL-3.0-or-later](COPYING.LESSER.txt) (`MIT AND LGPL-3.0-or-later`). Read the [license overview](LICENSE), [original notice](LICENSE-UPSTREAM), [distribution notice](NOTICE), [GNU LGPL v3](COPYING.LESSER.txt) and [GNU GPL v3](COPYING). The [source and artwork record](docs/provenance.md) identifies each reused file.

This unofficial project is unaffiliated with Illusive Soulworks, Mojang or Microsoft.
