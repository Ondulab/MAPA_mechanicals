#!/usr/bin/env python3
"""
Dimensions of the ESP32-Audio-Kit V2.2 (Ai-Thinker, ESP32-A1S) for enclosure design.

Single source of truth: the BOARD table below. The script writes
  audiokit_v22.dxf          outline, holes and footprints (layers), for CAD
  audiokit_v22_drawing.svg  dimensioned top view + left and right side elevations
  audiokit_v22.scad         parameters and board mock-up for OpenSCAD

Frame: top view, origin = front-left corner of the PCB, x to the right,
y to the back (front edge = row of buttons, back edge = antenna),
z = height above the top face of the PCB. Millimetres.

Confidence of each value:
  "measured"   measured on one of our boards (26/11/2026)
  "datasheet"  Ai-Thinker V2.2 datasheet (82 x 73 including the module) and
               TinyTronics (82 x 68 without the antenna, 82 x 74 with it)
  "printed"    Horchposten 3D-printed case (batch A618): layout checked on a board,
               but its millimetres come from a photo dimensioned 83 x 68 (rounded)
  "photo"      read off a front product photo (batch "2444"), calibrated on the
               outline (82 x 68); accuracy ~ +/-0.5 mm, batches differ by up to
               ~2 mm (micro-USB)
  "estimated"  typical value for the part, to be measured
Correction of 26/11/2026: the length used to be 83 (rounded dimension of a
commercial photo, reused by Horchposten and by the photo calibration). Every x
value from these sources has been scaled by 82/83.
Run again after any correction: python3 board/generate.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

BOARD = {
    "pcb": {"w": 82.0, "d": 68.0, "t": 1.6, "radius": 1.0, "src": "measured, datasheet (radius: estimated)"},
    "below": {"h": 4.0, "src": "printed (through-hole solder joints + 1 mm)"},
    # mounting holes: M3, copper pad ~6 mm (standoff seat)
    "holes": {"d": 3.2, "pad": 6.0,
              "pos": [(3.5, 3.5), (78.5, 3.5), (3.5, 64.5), (78.5, 64.5)],
              "src": "measured: 75 x 61 spacing, centred (3.5 mm from the edges)"},
    "module": {"x0": 30.6, "x1": 49.4, "y0": 42.0, "y1": 74.0, "h": 3.0,
               "src": "photo + A1S datasheet 32 x 19 x 3 mm; overhangs 6 mm at the back (antenna: no metal around it)"},
}

# Side connectors: position = centre along the edge (y for left/right sides),
# z = axis height above the PCB, w x h = recommended cut-out in the wall.
SIDES = [
    # name, side, centre, z, cut-out w, cut-out h, round, overhang past the edge, src, note
    ("microSD", "left", 52.3, 1.0, 13.0, 3.0, False, 0.0, "photo",
     "push-push socket, card inserted from the left edge"),
    ("USB UART", "left", 37.6, 1.8, 11.0, 7.0, False, 0.5, "photo (A618: 35.9)",
     "micro-USB, flashing and console; also powers the board"),
    ("USB POWER", "left", 23.3, 1.8, 11.0, 7.0, False, 0.5, "photo (A618: 21.7)",
     "micro-USB 5 V, battery charging"),
    ("HEADPHONES", "right", 55.2, 3.0, 9.0, 9.0, True, 2.5, "printed + photo (55.2)",
     "3.5 mm jack \"EARPHONES\", line/headphone output"),
    ("LINE IN", "right", 44.6, 3.0, 9.0, 9.0, True, 2.5, "printed 44.2 / photo 44.9",
     "3.5 mm jack input"),
]

# Vertical headers (plug from above): housing rectangle.
HEADERS = [
    ("BAT", 0.0, 6.2, 8.9, 17.3, 7.0, "photo",
     "3.7 V LiPo battery, 2 pins, pitch ~2.5 mm, BAT+ towards the back; plug from above"),
    ("ROUT", 75.5, 82.2, 30.5, 38.3, 7.0, "photo", "right speaker (3 W / 4 ohm amplifier), plug from above"),
    ("LOUT", 75.6, 82.2, 20.6, 28.6, 7.0, "photo", "left speaker, plug from above"),
]

# 6 x 6 tactile buttons: front row.
BUTTONS = {"y": 4.0, "x0": 10.8, "pitch": 8.4, "h": 5.0, "size": 6.0,
           "names": ["RST", "BOOT", "KEY1", "KEY2", "KEY3", "KEY4", "KEY5", "KEY6"],
           "src": "printed, scaled by 82/83 (pitch 8.5 -> 8.4); to be measured"}

# Other parts on the top side (rectangles x0, x1, y0, y1, height).
TOP_PARTS = [
    ("LED D4 (GPIO22)", 61.5, 63.0, 57.2, 58.0, 0.8, "photo", "green status LED; Horchposten puts it at x 70, wrong on this batch"),
    ("LED D5", 61.5, 63.0, 56.0, 56.8, 0.8, "photo", ""),
    ("LED D1-D3 charge", 19.8, 23.7, 19.6, 20.6, 0.8, "photo", "charge / power status"),
    ("DIP", 26.9, 40.9, 26.4, 38.3, 3.5, "photo", "set once (1-bit SD): no access needed"),
    ("GPIO 2x7", 55.8, 73.4, 62.3, 67.4, 8.5, "photo (h: estimated)", "male header, tallest part"),
    ("JTAG 1x4", 9.4, 19.3, 64.5, 67.0, 3.0, "photo (h: estimated)", ""),
]
MICS = [("MIC1", 33.5, 16.3), ("MIC4", 69.7, 16.6)]  # dia ~9, h ~5 (estimated)
MIC_D, MIC_H = 9.0, 5.0


# ---------------------------------------------------------------- DXF (R12)
def dxf():
    e = []

    def line(layer, x0, y0, x1, y1):
        e.append(f"0\nLINE\n8\n{layer}\n10\n{x0:.3f}\n20\n{y0:.3f}\n30\n0\n11\n{x1:.3f}\n21\n{y1:.3f}\n31\n0")

    def circle(layer, x, y, r):
        e.append(f"0\nCIRCLE\n8\n{layer}\n10\n{x:.3f}\n20\n{y:.3f}\n30\n0\n40\n{r:.3f}")

    def arc(layer, x, y, r, a0, a1):
        e.append(f"0\nARC\n8\n{layer}\n10\n{x:.3f}\n20\n{y:.3f}\n30\n0\n40\n{r:.3f}\n50\n{a0}\n51\n{a1}")

    def rect(layer, x0, x1, y0, y1):
        for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
            line(layer, *a, *b)

    def text(layer, x, y, t, h=1.2):
        e.append(f"0\nTEXT\n8\n{layer}\n10\n{x:.3f}\n20\n{y:.3f}\n30\n0\n40\n{h}\n1\n{t}")

    p = BOARD["pcb"]
    W, D, r = p["w"], p["d"], p["radius"]
    line("OUTLINE", r, 0, W - r, 0); line("OUTLINE", W, r, W, D - r)
    line("OUTLINE", W - r, D, r, D); line("OUTLINE", 0, D - r, 0, r)
    arc("OUTLINE", W - r, r, r, 270, 360); arc("OUTLINE", W - r, D - r, r, 0, 90)
    arc("OUTLINE", r, D - r, r, 90, 180); arc("OUTLINE", r, r, r, 180, 270)
    h = BOARD["holes"]
    for x, y in h["pos"]:
        circle("HOLES", x, y, h["d"] / 2)
        circle("PADS", x, y, h["pad"] / 2)
    m = BOARD["module"]
    rect("MODULE", m["x0"], m["x1"], m["y0"], m["y1"]); text("TEXT", m["x0"] + 1, m["y0"] + 1, "ESP32-A1S")
    for name, side, c, z, w, hh, rnd, over, *_ in SIDES:
        x0, x1 = (-over, 6.0) if side == "left" else (W - 8.0, W + over)
        if name == "microSD":
            x1 = 15.0
        rect("CONNECTORS", x0, x1, c - w / 2 if not rnd else c - 3, c + w / 2 if not rnd else c + 3)
        text("TEXT", x0 + 0.5, c - 0.5, name, 1.0)
    for name, x0, x1, y0, y1, *_ in HEADERS:
        rect("CONNECTORS", x0, x1, y0, y1); text("TEXT", x0 + 0.5, y0 + 0.5, name, 1.0)
    B = BUTTONS
    for i, name in enumerate(B["names"]):
        x = B["x0"] + i * B["pitch"]; s = B["size"] / 2
        rect("BUTTONS", x - s, x + s, B["y"] - s, B["y"] + s); circle("BUTTONS", x, B["y"], 1.75)
        text("TEXT", x - 2.5, B["y"] + s + 0.5, name, 1.0)
    for name, x0, x1, y0, y1, *_ in TOP_PARTS:
        rect("TOP", x0, x1, y0, y1); text("TEXT", x0, y1 + 0.3, name, 0.8)
    for name, x, y in MICS:
        circle("TOP", x, y, MIC_D / 2); text("TEXT", x - 2, y, name, 1.0)
    layers = ["OUTLINE", "HOLES", "PADS", "MODULE", "CONNECTORS", "BUTTONS", "TOP", "TEXT"]
    tables = "0\nSECTION\n2\nTABLES\n0\nTABLE\n2\nLAYER\n70\n%d\n" % len(layers)
    colours = {"OUTLINE": 7, "HOLES": 1, "PADS": 8, "MODULE": 5, "CONNECTORS": 3, "BUTTONS": 4, "TOP": 2, "TEXT": 8}
    tables += "\n".join(f"0\nLAYER\n2\n{c}\n70\n0\n62\n{colours[c]}\n6\nCONTINUOUS" for c in layers)
    tables += "\n0\nENDTAB\n0\nENDSEC\n"
    header = "0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n"
    return header + tables + "0\nSECTION\n2\nENTITIES\n" + "\n".join(e) + "\n0\nENDSEC\n0\nEOF\n"


# ---------------------------------------------------------------- SVG
def svg():
    S = 8.0                      # px per mm
    W, D = BOARD["pcb"]["w"], BOARD["pcb"]["d"]
    mx, my = 210, 150            # margins of the top view
    VW = int(mx + (W + 3) * S + 260)
    elev_y = my + (D + 10) * S + 20
    VH = int(elev_y + 2 * 150 + 120)

    def X(x): return mx + x * S
    def Y(y): return my + (D - y) * S

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VW} {VH}" width="{VW}" height="{VH}" '
         'font-family="Helvetica, Arial, sans-serif">',
         '<title>ESP32-Audio-Kit V2.2: dimensions for enclosure design</title>',
         '<style>.c{font-size:11px;fill:#333}.t{font-size:12px;fill:#111;font-weight:bold}'
         '.p{fill:#b06a00}.n{font-size:10px;fill:#666}.dim{stroke:#666;stroke-width:0.8;fill:none}'
         '.ok{fill:#2e7d32}.ph{fill:#b06a00}</style>',
         f'<rect width="{VW}" height="{VH}" fill="#fff"/>',
         f'<text x="{mx}" y="34" font-size="20" font-weight="bold">ESP32-Audio-Kit V2.2 — top view, dimensions in mm</text>',
         f'<text x="{mx}" y="58" class="c">Origin: front-left corner (row of buttons at the bottom). '
         'Green: checked with a printed case (batch A618) or measured. Amber: read off a photo (batch 2444), to be confirmed.</text>']

    # PCB
    r = BOARD["pcb"]["radius"] * S
    o.append(f'<rect x="{X(0)}" y="{Y(D)}" width="{W*S}" height="{D*S}" rx="{r}" fill="#22272e" stroke="#000" stroke-width="1.5"/>')
    m = BOARD["module"]
    o.append(f'<rect x="{X(m["x0"])}" y="{Y(m["y1"])}" width="{(m["x1"]-m["x0"])*S}" height="{(m["y1"]-m["y0"])*S}" '
             'fill="#c9ccd1" stroke="#888"/>')
    o.append(f'<text x="{X((m["x0"]+m["x1"])/2)}" y="{Y((m["y0"]+m["y1"])/2)}" text-anchor="middle" class="t">ESP32-A1S</text>')
    o.append(f'<text x="{X((m["x0"]+m["x1"])/2)}" y="{Y((m["y0"]+m["y1"])/2)+16}" text-anchor="middle" class="n">'
             f'overhangs {m["y1"]-D:.0f} mm (antenna)</text>')
    h = BOARD["holes"]
    for x, y in h["pos"]:
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{h["pad"]/2*S}" fill="#d4a017"/>')
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{h["d"]/2*S}" fill="#fff"/>')
    for name, x0, x1, y0, y1, hz, *_ in TOP_PARTS:
        col = "#4caf50" if name.startswith("LED") else "#555"
        o.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="{col}" stroke="#999"/>')
        if name == "LED D5":
            o.append(f'<text x="{X(x0)-4}" y="{Y(y0)+2}" text-anchor="end" class="n" style="fill:#ccc">{name}</text>')
        else:
            o.append(f'<text x="{X(x0)}" y="{Y(y1)-4}" class="n" style="fill:#ccc">{name}</text>')
    for name, x, y in MICS:
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{MIC_D/2*S}" fill="#111" stroke="#777"/>')
        o.append(f'<text x="{X(x)}" y="{Y(y)+4}" text-anchor="middle" class="n" style="fill:#aaa">{name}</text>')
    B = BUTTONS
    for i, name in enumerate(B["names"]):
        x = B["x0"] + i * B["pitch"]; s = B["size"] / 2
        o.append(f'<rect x="{X(x-s)}" y="{Y(B["y"]+s)}" width="{B["size"]*S}" height="{B["size"]*S}" rx="3" fill="#e0e0e0" stroke="#666"/>')
        o.append(f'<circle cx="{X(x)}" cy="{Y(B["y"])}" r="{1.75*S}" fill="#333"/>')
        o.append(f'<text x="{X(x)}" y="{Y(B["y"]+s)-5}" text-anchor="middle" class="n" style="fill:#ddd">{name}</text>')
    for name, x0, x1, y0, y1, *_ in HEADERS:
        o.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="#f2f2f2" stroke="#888"/>')
        o.append(f'<text x="{X((x0+x1)/2)}" y="{Y((y0+y1)/2)+4}" text-anchor="middle" class="t">{name}</text>')
    for name, side, c, z, w, hh, rnd, over, src, note in SIDES:
        if name == "microSD":
            o.append(f'<rect x="{X(0)}" y="{Y(c+7)}" width="{15*S}" height="{14*S}" fill="#9aa0a6" stroke="#666"/>')
            o.append(f'<text x="{X(7.5)}" y="{Y(c)+4}" text-anchor="middle" class="t">microSD</text>')
        elif side == "left":
            o.append(f'<rect x="{X(-over)}" y="{Y(c+3.75)}" width="{(5.5+over)*S}" height="{7.5*S}" fill="#b8bcc2" stroke="#555"/>')
        else:
            o.append(f'<rect x="{X(75.5)}" y="{Y(c+3.5)}" width="{7.5*S}" height="{7*S}" fill="#3a3a3a" stroke="#999"/>')
            o.append(f'<rect x="{X(W)}" y="{Y(c+3)}" width="{over*S}" height="{6*S}" fill="#111" stroke="#999"/>')

    # side dimensions (centres), left and right
    def dim_left(y, txt, cls):
        o.append(f'<line class="dim" x1="{X(-1)}" y1="{Y(y)}" x2="{mx-70}" y2="{Y(y)}"/>')
        o.append(f'<text x="{mx-74}" y="{Y(y)+4}" text-anchor="end" class="c {cls}">{txt}</text>')

    def dim_right(y, txt, cls):
        o.append(f'<line class="dim" x1="{X(W+3)}" y1="{Y(y)}" x2="{X(W)+70}" y2="{Y(y)}"/>')
        o.append(f'<text x="{X(W)+74}" y="{Y(y)+4}" class="c {cls}">{txt}</text>')

    for name, side, c, z, w, hh, rnd, over, src, note in SIDES:
        cls = "ok" if src.startswith("printed") else "ph"
        (dim_left if side == "left" else dim_right)(c, f"{name}  y {c:.1f}", cls)
    for name, x0, x1, y0, y1, *_ in HEADERS:
        c = (y0 + y1) / 2
        (dim_left if x0 < 10 else dim_right)(c, f"{name}  y {c:.1f}", "ph")
    # hole dimensions
    p = BOARD["holes"]["pos"]
    ex, ey = p[1][0] - p[0][0], p[2][1] - p[0][1]
    v = lambda a: f"{a:.1f}"  # noqa: E731
    o.append(f'<text x="{X(p[0][0])}" y="{Y(0)+30}" text-anchor="middle" class="c ok">{v(p[0][0])}</text>')
    o.append(f'<text x="{X(p[1][0])}" y="{Y(0)+30}" text-anchor="middle" class="c ok">{v(p[1][0])}</text>')
    o.append(f'<text x="{X(W/2)}" y="{Y(0)+30}" text-anchor="middle" class="c ok">'
             f'Holes dia 3.2 (M3), {v(p[0][0])} mm from the edges: spacing {v(ex)} x {v(ey)} · pad dia 6</text>')
    o.append(f'<text x="{X(W/2)}" y="{Y(0)+48}" text-anchor="middle" class="c ok">'
             f'Buttons: centres at y {v(B["y"])}, RST x {v(B["x0"])} then pitch {v(B["pitch"])} '
             f'(KEY1 x {v(B["x0"] + 2 * B["pitch"])} … KEY6 x {v(B["x0"] + 7 * B["pitch"])}), top at {v(B["h"])} mm</text>')
    o.append(f'<text x="{mx}" y="78" class="c ok">PCB {v(W)} x {v(D)} x 1.6 · '
             f'4.0 mm needed under the PCB · no power switch on the board</text>')

    # elevations: side seen from outside, y increasing to the right for readability
    Z = 8.0

    def elevation(y0, title, side, extra):
        base = y0 + 110
        o.append(f'<text x="{mx}" y="{y0}" class="t">{title}</text>')
        o.append(f'<rect x="{mx}" y="{base}" width="{D*Z}" height="{1.6*Z}" fill="#22272e"/>')
        o.append(f'<line x1="{mx}" y1="{base+1.6*Z}" x2="{mx+D*Z}" y2="{base+1.6*Z}" stroke="#999" stroke-dasharray="4 3"/>')
        for t in range(0, 69, 10):
            o.append(f'<text x="{mx+t*Z}" y="{base+1.6*Z+16}" text-anchor="middle" class="n">{t}</text>')
        o.append(f'<text x="{mx+D*Z+10}" y="{base+1.6*Z+16}" class="n">y (mm, front → back)</text>')
        for name, sd, c, z, w, hh, rnd, over, src, note in SIDES:
            if sd != side:
                continue
            cx, cz = mx + c * Z, base - z * Z
            if rnd:
                o.append(f'<circle cx="{cx}" cy="{cz}" r="{w/2*Z}" fill="none" stroke="#c62828" stroke-dasharray="4 2"/>')
                o.append(f'<circle cx="{cx}" cy="{cz}" r="{3*Z}" fill="#3a3a3a"/>')
            else:
                o.append(f'<rect x="{cx-w/2*Z}" y="{cz-hh/2*Z}" width="{w*Z}" height="{hh*Z}" rx="6" fill="none" stroke="#c62828" stroke-dasharray="4 2"/>')
                ww, h2 = (11, 1.2) if name == "microSD" else (7.5, 2.6)
                o.append(f'<rect x="{cx-ww/2*Z}" y="{cz-h2/2*Z}" width="{ww*Z}" height="{h2*Z}" fill="#b8bcc2" stroke="#555"/>')
            o.append(f'<text x="{cx}" y="{cz-hh/2*Z-22}" text-anchor="middle" class="c">{name}</text>')
            o.append(f'<text x="{cx}" y="{cz-hh/2*Z-8}" text-anchor="middle" class="n">axis z {z:.1f}</text>')
        for name, x0, x1, a, b, hz, *_ in HEADERS:
            if (side == "left") != (x0 < 10):
                continue
            o.append(f'<rect x="{mx+a*Z}" y="{base-hz*Z}" width="{(b-a)*Z}" height="{hz*Z}" fill="#f2f2f2" stroke="#888"/>')
            o.append(f'<text x="{mx+(a+b)/2*Z}" y="{base-hz*Z-6}" text-anchor="middle" class="c">{name}</text>')
        o.append(f'<text x="{mx}" y="{base+50}" class="n">{extra}</text>')

    elevation(elev_y, "Left side (USB, microSD, battery) — recommended cut-outs dashed in red", "left",
              "BAT: vertical header, plug from above (allow ~10 mm above it). Micro-USB: 11 x 7 cut-out for the overmould, axis at 1.8 mm (A618).")
    elevation(elev_y + 190, "Right side (jacks, speakers) — recommended cut-outs dashed in red", "right",
              "ROUT / LOUT: vertical headers, plug from above. Jacks: overhang ~2.5 mm, axis 3.0 mm above the PCB, dia 9 cut-out.")
    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- SCAD
def scad():
    p, h, m, B = BOARD["pcb"], BOARD["holes"], BOARD["module"], BUTTONS
    fmt = lambda v: f"{v:g}"  # noqa: E731
    lines = [
        "// ESP32-Audio-Kit V2.2 — generated by generate.py, do not edit by hand.",
        "// Frame: origin at the front-left corner, PCB top at z = 0 ... pcb_t; x to the right, y to the back.",
        f"pcb = [{fmt(p['w'])}, {fmt(p['d'])}]; pcb_t = {fmt(p['t'])}; pcb_r = {fmt(p['radius'])};",
        f"below_h = {fmt(BOARD['below']['h'])};",
        f"holes = [{', '.join(f'[{fmt(x)}, {fmt(y)}]' for x, y in h['pos'])}]; hole_d = {fmt(h['d'])}; pad_d = {fmt(h['pad'])};",
        f"module_a1s = [[{fmt(m['x0'])}, {fmt(m['y0'])}], [{fmt(m['x1'])}, {fmt(m['y1'])}]]; module_h = {fmt(m['h'])};",
        f"buttons = [for (i = [0:7]) [{fmt(B['x0'])} + i * {fmt(B['pitch'])}, {fmt(B['y'])}]];  // RST, BOOT, KEY1..KEY6",
        f"button_h = {fmt(B['h'])};",
        "// sides: [name, side, centre along the edge, axis z above the PCB, cut-out w, cut-out h, round, overhang]",
        "sides = [",
    ]
    for name, side, c, z, w, hh, rnd, over, *_ in SIDES:
        lines.append(f'    ["{name}", "{side}", {fmt(c)}, {fmt(z)}, {fmt(w)}, {fmt(hh)}, {str(rnd).lower()}, {fmt(over)}],')
    lines.append("];")
    lines.append("// vertical headers: [name, x0, x1, y0, y1, height]")
    lines.append("headers = [")
    for name, x0, x1, y0, y1, hz, *_ in HEADERS:
        lines.append(f'    ["{name}", {fmt(x0)}, {fmt(x1)}, {fmt(y0)}, {fmt(y1)}, {fmt(hz)}],')
    lines.append("];")
    lines.append("top_parts = [")
    for name, x0, x1, y0, y1, hz, *_ in TOP_PARTS:
        lines.append(f'    ["{name}", {fmt(x0)}, {fmt(x1)}, {fmt(y0)}, {fmt(y1)}, {fmt(hz)}],')
    lines.append("];")
    lines.append(f"mics = [{', '.join(f'[{fmt(x)}, {fmt(y)}]' for _, x, y in MICS)}]; mic_d = {fmt(MIC_D)}; mic_h = {fmt(MIC_H)};")
    lines.append("""
$fn = 40;
// Board mock-up (PCB resting on z = 0) to check an enclosure.
module audiokit() {
    color("darkslategray") difference() {
        linear_extrude(pcb_t) offset(pcb_r) offset(-pcb_r) square(pcb);
        for (h = holes) translate([h[0], h[1], -1]) cylinder(d = hole_d, h = pcb_t + 2);
    }
    translate([0, 0, pcb_t]) {
        color("silver") translate([module_a1s[0][0], module_a1s[0][1], 0])
            cube([module_a1s[1][0] - module_a1s[0][0], module_a1s[1][1] - module_a1s[0][1], module_h]);
        color("black") for (k = buttons) translate([k[0] - 3, k[1] - 3, 0]) cube([6, 6, button_h]);
        color("white") for (c = headers) translate([c[1], c[3], 0]) cube([c[2] - c[1], c[4] - c[3], c[5]]);
        color("dimgray") for (d = top_parts) translate([d[1], d[3], 0]) cube([d[2] - d[1], d[4] - d[3], d[5]]);
        color("black") for (m = mics) translate([m[0], m[1], 0]) cylinder(d = mic_d, h = mic_h);
        for (c = sides) {
            if (c[1] == "left" && c[0] != "microSD")
                color("silver") translate([-c[7], c[2] - 3.75, c[3] - 1.3]) cube([5.5 + c[7], 7.5, 2.6]);
            if (c[0] == "microSD")
                color("gray") translate([0, c[2] - 7, 0]) cube([15, 14, 2]);
            if (c[1] == "right") {
                color("dimgray") translate([pcb[0] - 7.5, c[2] - 3.5, 0]) cube([7.5, 7, 6]);
                color("black") translate([pcb[0], c[2], c[3]]) rotate([0, 90, 0]) cylinder(d = 6, h = c[7]);
            }
        }
    }
}
audiokit();
""")
    return "\n".join(lines)


if __name__ == "__main__":
    for name, content in [("audiokit_v22.dxf", dxf()), ("audiokit_v22_drawing.svg", svg()), ("audiokit_v22.scad", scad())]:
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(content)
        print("wrote", name)
