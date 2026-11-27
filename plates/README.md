# MAPA enclosure plates (PCB)

"Sandwich" enclosure: two identical printed-circuit plates with the ESP32-Audio-Kit in between, held by M3 standoffs in its four holes. The sides stay open, leaving the jacks, USB, microSD and the speaker and battery headers free.

**One plate design.** Order the same board twice and mount both plates the same way up:

- **side F**, the engraving (birds and MAPA logo), is the **top** of the enclosure;
- **side B**, the connector labels, is the **bottom** of the enclosure. It is read with the enclosure upside down: seen from below, the connectors on the board's left side (SD, USB, battery) are on the right, and the labels follow.

At the bottom of side B: **Ondulab** and **Micromonde** (an association in Marseille) logos, separated by a thin line.

On each plate, the other side faces inwards. The plates only have the 4 mounting holes. Along the front edge, side B also labels the buttons RST, ON/OFF (KEY1: power on, long press to power off) and 1, 2, 3 (KEY6, KEY5, KEY4) in key-shaped boxes; they are reached through the open side. BOOT, KEY2 and KEY3 are not labelled (`BUTTON_LABELS` in `plate.py`).

All the text on the plate is in English. The ID box ("bird", "MAC") is filled white silkscreen with knocked-out labels: write on it with a marker.

![assembled bird](renders/scene.png)

![top](renders/top.png)

## Contents

| File | Role |
|---|---|
| `mapa_plate.kicad_pcb`, `.kicad_pro` | KiCad 10 project (board only, no schematic: no components) |
| `plate.py` | shared geometry: size, holes, labels (dimensions read from `board/generate.py`) |
| `artwork.py` | engraving artwork → `artwork/engraving.png` (1 bit, 25 px/mm), `artwork/preview.png` |
| `build_board.py` | builds the board with the pcbnew API (engraving vectorised by potrace) |
| `build.sh` | runs everything: artwork, board, DRC, Gerbers and drill files, 3D renders |
| `fabrication/mapa_plate_gerber.zip` | files to send to the manufacturer |
| `renders/` | KiCad 3D renders (top, bottom, perspective) and Blender scenes `scene*.png` |
| `render_scene.sh`, `scene/blender_scene.py` | Blender (Cycles) renders of the assembled bird: plate exported from KiCad as GLB, board mock-up from `generate.py`, standoffs, screws, LiPo battery under the board, USB and headphone cables; `./render_scene.sh preview` for a quick test |

Every change goes through the scripts, then `./build.sh`. Edits made in KiCad are overwritten on the next build.

## Plate

- 82 × 68 mm, R1 corners, 1.6 mm thick: exactly the board's outline, holes facing its holes. The ESP32 module (antenna) overhangs 6 mm at the back, in free air; the jacks stick out on the side.
- **No copper**: no interference with Wi-Fi. All the decoration is silkscreen.
- Only holes: 4 × dia 3.2 non-plated (M3), **measured spacing 75 × 61 mm**, 3.5 mm from the edges. No holes for buttons or LEDs.

## Fabrication

Order **2 plates per bird** (same design):

- 2 layers, FR4, 1.6 mm;
- **black solder mask, white silkscreen**: a "scratchboard" look. Variant: white solder mask and black silkscreen, closer to the original engraving (swap the colours in `stackup_colours` in `build_board.py` for the renders);
- surface finish does not matter (no exposed copper);
- at JLCPCB, choose where the order number goes, or the option without it, so that it does not land on the engraving.

**Export from KiCad**: open `mapa_plate.kicad_pro`, then the PCB editor. File → Plot: the layers (F/B.Cu, F/B.Mask, F/B.Silkscreen, Edge.Cuts), the `fabrication/gerber/` folder and the Protel extensions are already set in the board, just click "Plot". In the same window, "Generate Drill Files…": Excellon, separate PTH and NPTH files. `build.sh` does exactly the same export with `kicad-cli` (`--board-plot-params`), then zips `fabrication/gerber/`.

Engraving lines thickened to ≥ 0.15 mm, text ≥ 1.15 mm. The DRC passes with no violations (`fabrication/drc.rpt`).

## Assembly

Hardware per enclosure: 4 M3 female–female standoffs **12 mm** (below), 4 M3 male–female standoffs **12 mm** (above), 8 M3 × 6 button-head screws. Height: 28.8 mm plate to plate, ≈ 32 mm with the screw heads.

1. Bottom plate, side F up: M3 × 6 screws from below into the female–female standoffs.
2. Lay the board on the standoffs.
3. Screw the male–female standoffs through the board holes: they clamp the board.
4. Top plate, side F up. Fix with 4 M3 × 6 screws.

Heights: the GPIO header (~8.5 mm) is the tallest part. The battery and speaker plugs go in **from above**: with 12 mm, about 5 mm remain above their 7 mm housings for the plug and the wires, which leave through the sides; to be checked with the actual plugs. Under the board, 12 mm leave room for a flat LiPo, with insulation (foam, Kapton) against the solder joints: the through-hole joints reach down 4 mm, leaving 8 mm. The renders show a 6 × 40 × 60 mm 1S LiPo (604060 type, with protection) stuck on 1 mm foam, wires routed along the left side up to the BAT header; the board has no battery protection, so the LiPo must have its own.

**The board has no power switch**: the battery always feeds it. Add a switch on the BAT+ wire if needed.

## Check before the first order

Dimensions are read from `board/generate.py` (single source, no copy in `plate.py`). Outline 82 × 68 and hole spacing 75 × 61 measured on one of our boards (26/11/2026), holes assumed centred. Any correction goes into `board/generate.py`, then `./build.sh`.

**Side B logos**: `artwork/logo_<name>.png` (black ink on white, tightly cropped), placed and sized by `BOTTOM_LOGOS` in `plate.py`. `artwork/logo_ondulab.png` comes from the Ondulab website. Micromonde is spelled out ("micromonde" in Futura Bold, set by `artwork.py` for lack of an image); an `artwork/logo_micromonde.png` would replace it. Logo lines ≥ 0.15 mm at engraved size.

**Illustration**: `artwork/birds_source.jpg` comes from a stock image (engraving of birds on branches); it is not published in the repository (`.gitignore`), and `artwork.py` then reuses `artwork/engraving.png` as is. Check that its licence allows printing on an object, and any required credit, before manufacturing.
