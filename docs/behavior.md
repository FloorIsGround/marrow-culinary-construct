# How the station works

The reference is [Culinary Construct 5.2.1 for Forge 1.20.1](https://www.curseforge.com/minecraft/mc-mods/culinary-construct/files/4814120). The [recipe table](../tests/recipes.csv) records 182 combinations from play. It separates items that cannot enter a slot from combinations that fit but produce no meal. The [verification guide](verification.md) explains how to repeat the comparison.

## Slots and controls

Place a wooden slab over a crafting table to make a Culinary Station. The two faces with utensils point north and south. The other two show the cleaver. Use the station to open **Craft & Name**. The field lights up when the base is present. A cross over the arrow means a base is present but there is no meal to take.

- The left slot takes a bowl or edible bread. Bread is also a possible filling. Inserting bread with Shift or a hopper tries the base first.
- The next five slots take food, cake, water buckets, milk buckets, or ordinary, splash and lingering potions. Gaps are fine. Each occupied slot supplies one item per serving, regardless of stack size.
- A liquid in a sandwich prevents crafting. A bowl needs some hunger value, even for stew. Honey bottles and soups are food. A water bucket and no food make no stew.
- Click the name field to edit it. Clearing it restores the generated name. A draft belongs to one viewer until the base runs out or the viewer closes the station. A name can fill up to 35 UTF-16 code units. Formatting codes, control characters and directional overrides are refused.
- Use either mouse button to take a complete serving. Shift-click makes whole servings while there are enough inputs and inventory space. When a filling runs out, the next serving uses the remaining recipe. Number keys and the offhand key can receive a serving if the selected slot can take the whole result.
- Standard inventory actions include splitting, dragging, gathering matching items, hotbar exchanges and dropping physical stacks. There is no physical result stack to drop. Closing with items on the cursor returns them through the player's inventory. Overflow drops near the player.

## Nutrition and quality

The following rules reproduce the measured table. Hunger and saturation are in points per item. Two hunger points fill one food icon.

1. Add up the hunger and saturation of the bread and fillings. Cake contributes 14 hunger and 5.6 saturation. The empty bowl and liquid ingredients contribute zero. Suspicious stew also contributes zero in this recipe calculation.
2. Count distinct ingredient stacks by item and component data, ignoring quantity. Include bread and liquids. Exclude the empty bowl. Add one for a single filling, or subtract one for four or five fillings. Clamp the score to the range 0–4.
3. For sandwiches, divide total hunger by `maxFoodPerSandwich` and round up to get the batch size. A bowl always makes one meal. Divide total hunger by batch size and round up for hunger per serving.
4. Multiply total saturation by the ratio of hunger per serving to total hunger, then by the quality multiplier. Normal hunger and saturation caps apply when eating.

| Score | Quality | Saturation multiplier |
| --- | --- | --- |
| 0 | Disgusting | 0.4 |
| 1 | Bland | 0.7 |
| 2 | Average | 1.0 |
| 3 | Tasty | 1.3 |
| 4 | Delicious | 1.6 |

For example, bread and steak contribute 13 hunger and 18.8 saturation. They make two Tasty sandwiches worth 7 hunger and 13.16 saturation each. A stack of three steaks in one slot still supplies just one steak. Splitting the steaks between three slots changes both the hunger and the quality.

At very low configured hunger limits, the preview can reach its 64-item ceiling. As in the reference, the serving value is computed before that ceiling. Settings apply to the filling row, so blacklisting bread there still permits a bread base. The saturation filter uses the modifier, which is saturation points divided by twice the food value. The station reads limits and the comma-separated blacklist from the server. Use a leading `#` for an item tag.

## Eating and returns

The station writes the food, consumable and remainder components onto the meal. The game handles eating, sounds, hunger, effect rolls and the base bowl return. The client renders the ingredient layers from the same stack in menus, in hand and in the world.

- Milk clears pre-existing effects first, even in the last slot. Food and potion effects follow. A single probability roll stays shared between effects from the same food effect group. Harmful effects can carry over.
- The meal transfers status effects. Eating a chorus fruit sandwich does not teleport the player. Honey does not remove poison in a mixed meal. A mod's arbitrary right-click or finish-use callbacks do not run.
- Milk and water buckets return buckets, potions and honey return glass bottles, and soup ingredients return their bowls when crafting succeeds. The base bowl comes back **after eating**. A decorated base bowl retains its component patch when that patch can be read back exactly.
- The server reserves space for the result and every crafting return before charging the serving. A full inventory, incompatible cursor or refused transfer leaves that serving unmade. Already completed servings in a Shift-click remain paid for.

## Storage and multiplayer

The station persists six stacks with their component data. Hoppers can insert and extract those stacks from any face. A hopper underneath can empty the station. Breaking a station releases remaining inputs. If a drop is refused by the host, the station records an error and retains unspilled inputs at that location. Replace the station at the same coordinates to recover them. Keep normal world backups.

Viewers share ingredients and receive updates after a click or hopper transfer. Each click identifies its viewer session, request number and the observed revision of the station. The server checks the current menu, player state, access, range, actual inventory and recipe. A stale result click refreshes the menu. The client never retries a purchase when waiting for a reply. A second item-use packet arriving after the station opens must not pour a bucket or throw a projectile.

## Differences and limits

- In the reference, a hopper could collect the preview **and** the ingredients. In one measured test it collected 13 inputs and two unpaid sandwiches. Another test consumed a full recipe but returned one of two sandwiches on right-click. The port deliberately exposes only the six inputs to hoppers and gives the entire paid serving with either button.
- A sandwich with plain suspicious stew in the reference did not return a bowl. The port returns that empty bowl at crafting time just like the other soups. The stew still contributes zero hunger and saturation to the recipe.
- The default English name groups repeated fillings in first-slot order. The reference can order the same words differently. Hover text uses the slot order. The station uses the native Marrow text editor and tooltips. Other languages and recipe-viewer integrations are outside this version.
- The original sprites are unchanged. Tints use a palette for familiar foods, a deterministic fallback for others and active effect colors for potions. Resource packs, custom foods and some blended liquids can differ from Forge. The station uses Minecraft's wood and eating sounds.
- Edible items and the [bread and bowl tags](../mod/data/culinaryconstruct/tags/item) are extensible. There is no generic fluid handler. Buckets containing animals, nested meals, containers with inventories, custom remainder patches and unsafe or oversized data are rejected. Each stored component patch is limited to 12,288 bytes. A decorated bowl must fit an 8,192-byte representation and round-trip intact. Keep each ingredient within 32 status effects. Extreme food values, non-finite saturation and oversized component data can prevent a preview.
- The new save format belongs to Marrow. There is no conversion of Forge worlds, items or configuration files. Live tests cover normal save and restart, disconnection and concurrent use. They do not establish recovery after process termination between world writes, damaged storage or forced interference by another mod.
