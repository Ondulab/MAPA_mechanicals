# MAPA bird – Bill of materials

Parts for **one bird** (one enclosure). Quantities are per bird.

## Enclosure

| Qty | Part | Specification | Notes |
|---:|---|---|---|
| 2 | Plate PCB `mapa_plate` | 82 × 68 mm, 2 layers, FR4 1.6 mm, **black solder mask, white silkscreen**, any finish | Same design for top and bottom. Gerbers: [`plates/fabrication/mapa_plate_gerber.zip`](plates/fabrication/mapa_plate_gerber.zip). No copper features. |
| 4 | Standoff, female–female | M3, **12 mm**, brass, hex 5.5 mm | Between bottom plate and board |
| 4 | Standoff, male–female | M3, **12 mm** body + 6 mm thread, brass, hex 5.5 mm | Through the board holes, clamp the board |
| 8 | Screw, button head | M3 × 6, ISO 7380, stainless steel | |

## Electronics

| Qty | Part | Specification | Notes |
|---:|---|---|---|
| 1 | ESP32-Audio-Kit **V2.2** (Ai-Thinker) | ESP32-A1S module, ES8388 codec, 82 × 68 mm | Tested with 4 MB flash, 8 MB PSRAM. Firmware ships inside the MAPA Master app. |
| 1 | microSD card | SDHC | Some cards add audible noise during playback (current draw): **listen to each card model before a show**. |
| 1 | LiPo battery, 1 cell | 3.7 V, **max. 6 × 40 × 60 mm** (e.g. 604060, ≈ 2000 mAh), **with protection circuit** | The board has no battery protection: the cell must have its own. 8 mm are free under the board (through-hole solder joints take 4 mm). |
| 1 | 2-pin plug for the `BAT` header | Pitch ≈ 2.5 mm, plugs in from above | **Check pitch and polarity on your board** (BAT+ towards the antenna side). |
| 1 | Double-sided foam tape | 1 mm, ≈ 36 × 56 mm | Holds the battery on the bottom plate |
| – | Kapton tape | | Insulates the battery from the solder joints |

## Optional

| Qty | Part | Notes |
|---:|---|---|
| 1 | Inline switch on BAT+ | The board has no power switch: the battery always feeds it. KEY1 (`ON/OFF`) puts the bird to sleep and wakes it up. A switch on BAT+ also prevents charging when open. |
| 1–2 | Speaker, 4 Ω, 3 W | On the `ROUT` / `LOUT` headers (plug from above). Speaker cabinet not covered here. |
| 1 | micro-USB **data** cable | `USB console`: flashing and serial console. `USB power`: power and battery charging. |
