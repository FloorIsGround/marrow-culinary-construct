# Building and testing the port

Use Minecraft 26.4.1, Marrow 0.3.26 with its matching SDK, native library and agent, Blood 0.0.26, Clang and Python 3.10 or newer. The build needs no Forge installation or original mod. The screenshots and game tests require a working Minecraft installation. Use disposable instances and worlds for the tests. They change game mode, place and destroy blocks, replace inventory contents, kill test players and restart servers.

## Rebuild from the source checkout

Start in the repository root. Put `blood` and `marrow` on `PATH`. Set `BLOOD_CC` to the compatible Clang executable, `MARROW_SDK` to the Marrow SDK directory and `MARROW_LIB` to the native Marrow library. The standalone Blood wrapper uses Bash, GNU sed and a temporary copy of the SDK. These commands use a fresh output directory.

```sh
blood --version
marrow --version
bash tools/blood.sh
python3 tools/check.py --output build/review
```

[The Blood wrapper](../tools/blood.sh) runs check, lint and tests in an isolated workspace. [The packaging check](../tools/check.py) does the following.

1. Compare every original PNG and license file to the [recorded hashes](upstream.sha256) and check the root and module notices agree.
2. Run `marrow check` with Blood, strict wiring, sandbox, texture and animation checks. Run all module tests, including simulated concurrent viewers, refused transfers, corrupt saves, invalid messages and conservation under randomized inventory actions.
3. Stage a copy without test files and run `marrow pack --no-shrink`. Verify the two archive trees, paths, sizes, contents and manifest. Extract both layers together. Confirm that the code layer carries `content.mcnt` at its root.
4. Run `marrow fuse --compile --release --no-export-content --check-sides --sandbox` on the extracted directory. Inspect the result and require one station block, three items (station, sandwich, food bowl) and one recipe.
5. Run the strict Marrow fuzzer on that build with seed `20261230`, 640 runs of 160 steps and a 0.125 fault rate. The fuzzer is a general block check. The explicit inventory and game tests below exercise the station's own protocol and crafting behavior.

Output includes the source archives under `build/review/dist/`, their combined tree at `build/review/unpacked/` and the native `build/review/culinary-construct.clot`. Build independently for each target platform. For a local instance configured with Marrow's Java agent, use the absolute path of the local build as the value of `-Dmarrow.clot=`. Use a disposable instance with this mod alone for the checks here.

### Rebuild or modify a distributed copy

A `.marrow` file and the matching asset ZIP contain the playable Blood sources, notices and editable artwork. Extract the two matching layers into the same new folder. The following example uses the archives generated above.

```sh
mkdir build/replay
unzip build/review/dist/culinary-construct-0.1.0.marrow -d build/replay
unzip build/review/dist/culinary-construct-assets-*.zip -d build/replay
marrow inspect build/replay/content.mcnt --content
marrow fuse build/replay --compile --release --no-export-content --check-sides --sandbox -o build/replay.clot
marrow inspect build/replay.clot --content
```

To change content definitions, edit the Blood sources, regenerate `content.mcnt` with `marrow export-content build/replay` and fuse again. When editing the full checkout, edit `mod/` and run the build in a fresh directory. The artwork check deliberately compares with the released PNGs. A fork changing the art should document that change and maintain its own checksums.

## Live tests

The Fleet commands require a configured `marrow-fleet` with runtime `0.3.26` and host IDs in `HOSTS`. Set `HOSTS` to a comma-separated selection of test hosts. Use a new output path per job. For a directory with `content.mcnt`, these scripts select `marrow-fleet run --registry-build`. This requires a Fleet version that supports that option. Each host compiles from the packed content with `--compile --release --no-export-content --check-sides --sandbox`. A raw source directory without `content.mcnt` uses the normal development build instead. To run the exact inspected binary, give `--mod` the path to the `.clot` and select hosts that match its operating system and CPU target.

```sh
module=build/review/unpacked
python3 tests/server.py --hosts "$HOSTS" --mod "$module" --output build/server
python3 tests/server.py --dimensions --hosts "$HOSTS" --mod "$module" --output build/dimensions
python3 tests/server.py --bank --hosts "$HOSTS" --mod "$module" --output build/bank
python3 tests/tastings.py --hosts "$HOSTS" --mod "$module" --output build/tastings
for suite in station survival hands
do
  python3 tests/client.py "$suite" --scale 3 --hosts "$HOSTS" --mod "$module" --output "build/client-$suite" || exit 1
done
for suite in supper race picnic restart hands batch capacity overflow gestures automation components effects tableware stacked death settings
do
  python3 tests/multiplayer.py "$suite" --hosts "$HOSTS" --mod "$module" --output "build/mp-$suite" || exit 1
done
```

The integrated tests use mouse and keyboard actions with strict input and log checking. The remote tests use server-side predicates for item counts, components, drops and player effects. Offline clients can report failed account and Realms lookups. Select `--render software` on the software test pool, which allows the known Vulkan startup failure during fallback to OpenGL.

| Test | What to verify |
| --- | --- |
| [Server](../tests/server.py) | Top, side and lower hoppers, rejected items, no output extraction, named items and potion components after restart, exact drops after removal |
| Server `--dimensions` | Put stations at the same coordinates in the Overworld and Nether. Try moving them with pistons, unload both chunks, reconnect hoppers, restart and count each named stack separately. |
| Server `--bank` | Feed 64 adjacent stations at once. After restart, check all 576 inputs in the lower hoppers and all 128 rejected dirt blocks in the upper hoppers. |
| [Tastings](../tests/tastings.py) | 182 measured recipes against the live registry, including 147 outputs, 19 incomplete or invalid combinations and 16 rejected inputs |
| [Client](../tests/client.py) | Placement, invalid preview, naming, right-click, Shift-click, drag splitting, survival mining, held items and the empty station after reopening |
| [Multiplayer](../tests/multiplayer.py) `supper` and `race` | Craft the station in a real crafting table, mix and eat stew, check nutrition and returns, then let two clients race for one batch with different labels |
| `stacked` | Eat a stack of two meals with a full inventory. Recover the first decorated bowl from the ground and the last one in hand. Check the original names, components and exact counts. |
| `picnic` | One player stores named meals in a chest. Restart the server and have a second player retrieve and eat them. Verify the potion effect, decorated bowl and remaining sandwich. |
| `restart`, `death`, `capacity` and `overflow` | Disconnect with an occupied cursor, restart the server, recover the meal, verify death drops and refuse unpayable recipes. With a full inventory, count the exact partial merge and dropped balance on close. |
| `hands` and `batch` | Open while holding buckets, blocks or projectiles, verify normal pouring after close, make 192 sandwiches and check the 35-unit label limit and changing recipes |
| `gestures` and `automation` | Drop, swap, split, move and gather stacks, observe hopper edits while the station is open |
| `tableware` | Combine four soups with honey, make two different meals, and count every bowl and glass bottle before and after eating. Verify honey leaves poison intact. |
| `components`, `effects` and `settings` | Custom foods, decorated bowls, unsafe inputs, milk and potion order, harmful effects, configuration sync, blocked foods and tags |

Tastings compiles a separate instrumented copy and checks the food components on actual result stacks. It uses the [fixture](../tests/recipes.csv) and a [test-only probe](../tests/tasting.blood). This probe is absent from both release layers. In the fixture an empty field is an unused slot, `+` selects potion contents and saturation is in points per serving. The tolerance for saturation is 0.0005 points.

### Repeat a reference observation

The comparison used in-game commands to preload the five filling slots in a fixed order, then added the base through the station menu. After recording the preview and tooltip, the tester checked the inventory with `/data get block <x> <y> <z> Items`. Separate Shift-click trials tested which items the actual slots accept. The 16 rejected rows describe filling admission. A second bowl, for example, can join the base stack but cannot be a filling. Forcing normally rejected items into a station with commands can produce a different result.

Use a separate private Forge 1.20.1 instance with the [original release](provenance.md), default settings and an empty station. Try a row from the fixture by placing the base and one item per specified slot. Check admission, preview quantity and the quality shown with Shift. For a zero-yield row with `reject`, the specified rejected item should stay out of the station. A partial combination left behind may still have its own output. For an accepted recipe, take a full serving and record the remaining items, returned containers and results. If measuring food by eating, start hungry with no saturation and disable natural regeneration. The hunger and saturation bars are capped, so a large meal may require a tooltip or an in-game item data query. Never mix these worlds or saves with the Marrow test instance.

## Screenshots and display tests

The [kitchen scene](../tests/cottage.py) is built from commands on a superflat world with seed `120265299357559`, clear weather and the default resources. The 1280 × 720 gallery uses GUI scale 3 and default mod settings. The station crafts the food. The scene copies the finished stacks into item frames for display. No original-mod captures are included.

```sh
for scene in gallery specials
do
  python3 tests/client.py "$scene" --scale 3 --render software --hosts "$HOSTS" --mod "$module" --output "build/$scene" || exit 1
  for result in "build/$scene"/*/*/*/report.json
  do
    python3 tests/pixels.py "$scene" "$(dirname "$result")" --scale 3 || exit 1
  done
done
```

[Pixel checks](../tests/pixels.py) require Pillow. They compare opaque sprite pixels, the two field states, the blocked arrow, the returned water bucket and the exposed food layers. Use `station` with its job directory for the empty and incomplete states. Use `gallery` for the five-layer sandwich and `specials` for all five sandwich heights, three dry bowls, milk stew and potion chowder.

To generate a strict scenario for a local client without a Fleet controller, use `--validate-only`. For example, set `PRISM` to your Prism data directory, `JAVA` to the Java 25 executable and `MARROW_AGENT` to the matching agent JAR.

```sh
python3 tests/client.py station --scale 4 --size 1920 1080 --output build/large --validate-only
marrow mc-driver --mc 26.4.1 --java "$JAVA" --prism "$PRISM" --dll "$MARROW_LIB" \
  --agent-jar "$MARROW_AGENT" --agent-port 0 --clot build/review/culinary-construct.clot \
  --scenario build/large/station.json --out-dir build/large/client --width 1920 --height 1080 \
  --strict-input --strict-logs --require-runtime --timeout-sec 300
python3 tests/pixels.py station build/large/client --scale 4 --size 1920 1080
```

Other viewport checks use 960 × 540 at scale 1, 640 × 480 at scale 2 and 1371 × 827 at scale 3. The last case checks rounding when framebuffer dimensions are not multiples of the GUI scale.
