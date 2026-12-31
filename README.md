# Clockwork loco no. 37 and 520 mm track

A Blender model of an antique German clockwork tin locomotive, with its working clockwork, a 520 mm track to 3D print for it, and an interactive 3D guide to how it all fits together.

![The engine on its track](renders/01_front_left.png)

| Clockwork, key side | Clockwork, gear side |
|---|---|
| ![Clockwork from the key side](renders/03_clockwork_key_side.png) | ![Clockwork from the gear side](renders/04_clockwork_gear_side.png) |

**[Open the interactive 3D guide](https://dsci-git.github.io/clockwork-loco-37/)**: watch the engine go together, take it apart, wind it up and run it.

**What is estimated:** the model was made from photos and five measurements. The tooth counts were read from the photos. The ratchet, its click and the inside of the governor could not be seen, so they are best guesses. The track has not been printed yet, so print the fit test first.

## Files

| File | What it is |
|---|---|
| `loco_37_clockwork.blend` | The loco, its clockwork, the track and the print parts. 1 unit = 1 mm. Textures are packed inside. |
| `website/index.html` | Interactive 3D guide: watch it go together, take it apart, run it, see how the track joins. Open it in a browser. It needs internet for the 3D library and fonts. |
| `print/1_fit_test/fit_test_plate.3mf` | **Print this first.** Two short track pieces, 2 joiner keys, 4 gauge sleds. |
| `print/2_track/track_plate_3_modules.3mf` | The full track: 3 identical 173.33 mm modules on one X1C plate. |
| `print/2_track/keys_and_plugs_plate.3mf` | 4 joiner keys, plus 4 plugs that hide the open pockets at the two ends. |
| `print/2_track/track_module_3_colour_parts.3mf` | One module as ballast, sleepers and rails, for an AMS. Assign a filament to each part. |
| `print/**/*.stl` | The same parts one by one. The number in the name is how many to print. |
| `renders/` | Pictures of the model. `scripts/render.py` makes them again. |
| `scripts/` | Everything is generated from here. |

## Test print
1. Put the loco on the sleds marked 27.5, 28.0, 28.5 and 29.0. The right gauge rolls freely with a little side play and doesn't drop between the rails.
2. Push the two short pieces together, turn them over and press the two keys in from below. They should go in by hand and hold.
3. Set the loco on the joined piece. Both axles fit on it. Check that no flange touches the spikes.

If a gauge other than 28.0 is best, rebuild the track (PowerShell, from this folder):

```powershell
$env:GAUGE='28.5'; & 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --python scripts\build_all.py
```

The website shows 28.0 mm. To update its 3D models after a rebuild, run this. The numbers in its text are in `website/index.html`, `website/parts.js` and `website/app.js`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b loco_37_clockwork.blend --python scripts\export_web.py
```

If the keys are too tight or loose, change `KC` (clearance per side, 0.15 mm) in `scripts/build_track.py`.

## Print settings used for the slicing check
X1C, 0.4 nozzle, `0.16mm Optimal`, PLA Matte, no supports, flat side down. For two colours without an AMS, add a filament change at 9.4 mm: everything above that is rail and spikes.

Optional: each joint also takes two 16 mm lengths of 1.75 mm filament as alignment dowels.

## In Blender
- Press Space to run the loco along the track. The wheels, gears, spring and key turn at their real ratios. To pose it by hand, delete the keyframes on `LOCO` > Object Properties > Custom Properties > `travel`, then drag the value.
- Hide the `Tin body` and `Frame` collections to see the clockwork.
- The `Print parts` collection is hidden; turn it on in the Outliner.
