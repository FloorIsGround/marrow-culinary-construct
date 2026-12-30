# Credits and materials

[Culinary Construct](https://www.curseforge.com/minecraft/mc-mods/culinary-construct) is the work of **TheIllusiveC4 / Illusive Soulworks**. This independent community project targets [Culinary Construct 5.2.1 for Forge 1.20.1](https://www.curseforge.com/minecraft/mc-mods/culinary-construct/files/4814120), released on 24 October 2023. The reference file is CurseForge project 296676, file 4814120, with SHA-256 `f83f8822540db8796838f4f66d40955c9bdb67d78b9d58b15aac2bb11499c539`.

## What came from the original

The 21 in-game PNG files in [the textures directory](../mod/assets/culinaryconstruct/textures) are unchanged. They include the three block faces, the menu sheet, ten sandwich sprites and seven bowl sprites. Copyright © 2018–2022 Illusive Soulworks. The [upstream license at the reference revision](https://github.com/illusivesoulworks/culinaryconstruct/blob/1e33fdc4db168ba2691b8bfe4b7e3dc92d370720/LICENSE) grants the GNU Lesser General Public License, version 3 or later.

[The SHA-256 list](upstream.sha256) covers every reused PNG and all three original license files. Paths are relative to `mod/`. The following files retain the original bytes in the repository root and the distributable code layer.

| Reference filename | Local filename |
| --- | --- |
| `LICENSE` | [LICENSE-UPSTREAM](../LICENSE-UPSTREAM) |
| `COPYING` | [COPYING](../COPYING) |
| `COPYING.LESSER` | [COPYING.LESSER.txt](../COPYING.LESSER.txt) |

The last paragraph of the original notice describes SpectreLib in the Forge distribution. This port contains no SpectreLib, bundled libraries, Java binaries, project icon or upstream promotional images. Minecraft supplies its own bowl texture, game sounds, font and other built-in resources at runtime.

## What changed

On 30 December 2026, FloorIsGround and contributors implemented the station, meals and controls in Blood for Minecraft 26.4.1 and Marrow 0.3.26. This includes new content definitions, models, recipe, tags, language entries, persistence, networking, rendering and tests. The behavior specification came from public descriptions, images and observation of the released game in isolation. The implementation was written independently without consulting the original implementation source or decompiling the mod. [Behavior notes](behavior.md) explain differences, including adjustments to prevent unpaid output, lost servings and missing bowls.

The gallery shows this port running in Minecraft. The pictures are original gameplay captures. They are separate from the runtime assets.

## Modify and redistribute

This port uses a split license ([`MIT AND LGPL-3.0-or-later`](../LICENSE)): the original clean-room Blood code, models, recipes, tags, and language entries are licensed under the [MIT License](../LICENSE-MIT), while the 21 unchanged upstream textures remain under `LGPL-3.0-or-later` ([LICENSE-UPSTREAM](../LICENSE-UPSTREAM), [COPYING](../COPYING), [COPYING.LESSER.txt](../COPYING.LESSER.txt)). Keep the [notice of changes](../NOTICE), original attribution, and full license texts with distributions. The [editable source](../mod) includes the Blood files, models, item and block data, and original pixel art. You can edit a texture directly, change a recipe, or replace the station logic and [build the modified version](verification.md). Use matching builds on both sides of a multiplayer game.

To compare the included artwork and notices with the recorded bytes, run this from the checkout root.

```sh
(cd mod && sha256sum -c ../docs/upstream.sha256)
```
