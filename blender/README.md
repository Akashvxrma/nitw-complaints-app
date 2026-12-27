# Hostel models

Built by script from `packages/shared/data/hostels/{k18,mega}.json`. Do not edit the GLBs or `hostels.blend` by hand: the next build replaces them.

```bash
blender -b --python blender/build_hostels.py                    # GLBs, manifest.json, hostels.blend (a few seconds)
blender -b --python blender/check.py                            # fails if a model breaks the 3D contract
blender -b --python blender/preview.py -- blender/previews      # the four previews
```

| File | Holds |
|---|---|
| `geom.py` | layout, walls, offsets, which block owns a wall |
| `openings.py` | where windows, glass bays and the entrance go |
| `facade.py` | whole building: `shell`, `band_<block>_<floor>` |
| `roof.py` | parapets, roof towers, water tanks, courtyard ground |
| `storey.py`, `fittings.py` | one cut-open floor: places, `slab`, `walls`, `fittings` |
| `mesh.py` | mesh builder, materials, Draco export |

Tinting: each band has one material of its own with a white `color`; its paint is in vertex colours, so setting `material.color` tints it.
Places on a plan share one material per kind (`place_room`, `place_washroom`, ...): clone it before tinting a single place.

## Official

Floors, number of lifts, room totals, and the block names (Mega's Block 2 is implied). Sources: `docs/hostel-research.md`.

## From OpenStreetMap and photos

- Outline and courtyards: OpenStreetMap (ODbL), so approximate.
- 1.8K: blue glass front, maroon and white stripes, coral lower floors and parapet, grey piers, projecting grilled windows, roof towers,
  glass bay in the end wall of a wing, circular drive.
- Mega: blue bands, light blue lower floors, window surrounds, grey piers, dark blue glass bay, roof rail, water tanks, a few maroon bays.
- Colours are matched by eye; the paint differs between photos.

## Assumed

- Where every room, washroom, lift, stair, cooler, office and common room is (the registry places them, see its `facts`).
- Which side the entrance is on: south at 1.8K, the west side of the link at Mega. Which wing or cluster is which block.
- 1.8K has the glass front on both long sides and a glass bay on both wing ends. Mega has glass on both sides of the link.
- Wall ownership: 1.8K splits at x = 0; Mega goes to the nearest block centre.
- All furniture, cubicles, basins and showers, and their numbers. A second bed follows `beds` in the registry.
- Plain windows on corridors and common space, number of water tanks, wall thickness, heights of roof towers.
- Stairs on the plans rise less than a real storey, so they stay readable over the cut walls.
