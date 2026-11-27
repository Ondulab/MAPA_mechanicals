#!/usr/bin/env python3
"""
Builds mapa_plate.kicad_pcb with KiCad's pcbnew API.

Run with KiCad's Python (see build.sh, which chains artwork.py, this script,
the DRC, the fabrication files and the renders).

  front side (F.SilkS): engraving vectorised by potrace (artwork/engraving.png)
  back side (B.SilkS):  connector labels, readable under the enclosure
  NPTH holes:           4 x M3 (standoffs), nothing else
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plate as G  # noqa: E402

K = 25                      # px/mm of artwork/engraving.png (artwork.py)
X0, Y0 = 100.0, 100.0       # front-left corner of the plate on the KiCad sheet (mm)
POTRACE = os.environ.get("POTRACE", "/opt/homebrew/bin/potrace")
NAME = "mapa_plate"
GERBER_LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask,
                 pcbnew.F_SilkS, pcbnew.B_SilkS, pcbnew.Edge_Cuts]

# NewBoard also creates the full KiCad project (.kicad_pro, .kicad_prl), written by SaveBoard.
# Built in a temporary folder, then copied: an open KiCad locks the project.
WORKDIR = tempfile.mkdtemp(prefix="mapa_plate_")
TEMP_PCB = os.path.join(WORKDIR, NAME + ".kicad_pcb")
board = pcbnew.NewBoard(TEMP_PCB)


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    """Plate frame (y to the back) -> KiCad sheet (y downwards)."""
    return pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + G.D - y))


def B(u, v):
    """"Seen from below" frame (u from left to right under the enclosure) -> KiCad sheet."""
    return P(G.W - u, v)


# ------------------------------------------------------------- outline
def outline():
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECTANGLE)
    s.SetStart(P(0, G.D))
    s.SetEnd(P(G.W, 0))
    s.SetCornerRadius(mm(G.RADIUS))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    board.Add(s)


# ------------------------------------------------------------- holes
def hole(ref, x, y, d):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(f"NPTH {d:g}")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetLayer(pcbnew.F_Fab)
    fp.SetPosition(P(x, y))
    pad = pcbnew.PAD(fp)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(pcbnew.VECTOR2I(mm(d), mm(d)))
    pad.SetDrillSize(pcbnew.VECTOR2I(mm(d), mm(d)))
    pad.SetLayerSet(pad.UnplatedHoleMask())
    fp.Add(pad)
    pad.SetPosition(P(x, y))
    board.Add(fp)


def holes():
    for i, (x, y) in enumerate(G.HOLES, 1):
        hole(f"H{i}", x, y, G.HOLE_M3)


# ------------------------------------------------------------- engraving
def vectorise(pbm, layer, point):
    """1-bit image -> filled polygons (potrace). point(px, py): pixel -> KiCad sheet,
    py counted from the bottom of the image (potrace's frame)."""
    with tempfile.TemporaryDirectory() as tmp:
        js = os.path.join(tmp, "g.json")
        subprocess.run([POTRACE, pbm, "-b", "geojson", "-t", "20", "-a", "1.0",
                        "-O", "0.2", "-o", js], check=True)
        feats = json.load(open(js))["features"]
    n_pts = 0
    for f in feats:
        rings = f["geometry"]["coordinates"]
        sps = pcbnew.SHAPE_POLY_SET()
        sps.NewOutline()
        for px_, py_ in rings[0]:
            p = point(px_, py_)
            sps.Append(p.x, p.y)
        for ring in rings[1:]:
            h = sps.NewHole()
            for px_, py_ in ring:
                p = point(px_, py_)
                sps.Append(p.x, p.y, 0, h)
        n_pts += sum(len(r) for r in rings)
        sps.Fracture()
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(sps)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(layer)
        board.Add(s)
    return len(feats), n_pts


def engraving():
    n, n_pts = vectorise(os.path.join(HERE, "artwork", "engraving.pbm"), pcbnew.F_SilkS,
                         lambda px_, py_: P(px_ / K, py_ / K))
    print(f"engraving: {n} polygons, {n_pts} points")


def pbm_size(path):
    """(width, height) in px of a binary PBM (P4): KiCad's Python has no PIL."""
    with open(path, "rb") as f:
        words = []
        while len(words) < 3:
            line = f.readline()
            words += line.split(b"#")[0].split()
    return int(words[1]), int(words[2])


def bottom_logos():
    """Side B logos, readable under the enclosure (B() mirrors them)."""
    for name, uc, vc, _width in G.BOTTOM_LOGOS:
        pbm = os.path.join(HERE, "artwork", f"logo_{name}.pbm")
        w, h = pbm_size(pbm)
        u0, v0 = uc - w / K / 2, vc - h / K / 2
        vectorise(pbm, pcbnew.B_SilkS, lambda px_, py_: B(u0 + px_ / K, v0 + py_ / K))


# ------------------------------------------------------------- back side
def text(u, v, t, h=1.5, just="left", bold=False, layer=pcbnew.B_SilkS):
    o = pcbnew.PCB_TEXT(board)
    o.SetText(t)
    o.SetLayer(layer)
    o.SetMirrored(layer == pcbnew.B_SilkS)
    o.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
    o.SetTextThickness(mm(h * (0.2 if bold else 0.13)))
    # Seen from below, KiCad flips the justification of a mirrored text: we
    # reason "seen from below" and pass the justification as is.
    o.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "centre": pcbnew.GR_TEXT_H_ALIGN_CENTER,
                       "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
    o.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    o.SetPosition(B(u, v))
    board.Add(o)
    return o


def stroke(pts, w=0.25, layer=pcbnew.B_SilkS, closed=False):
    pts = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(B(*a))
        s.SetEnd(B(*b))
        s.SetWidth(mm(w))
        s.SetLayer(layer)
        board.Add(s)


def white_field(u0, u1, v0, v1, label, h=1.8, radius=0.8):
    """Filled silkscreen rectangle (to write on with a marker), label knocked out on
    the left, vertically centred in the field."""
    rect = pcbnew.PCB_SHAPE(board)
    rect.SetShape(pcbnew.SHAPE_T_RECTANGLE)
    rect.SetStart(B(u0, v1))
    rect.SetEnd(B(u1, v0))
    rect.SetCornerRadius(mm(radius))
    rect.SetWidth(0)
    rect.SetFilled(True)
    rect.SetLayer(pcbnew.B_SilkS)
    field = pcbnew.SHAPE_POLY_SET()
    rect.TransformShapeToPolygon(field, pcbnew.B_SilkS, 0, mm(0.005), pcbnew.ERROR_INSIDE)
    t = pcbnew.PCB_TEXT(board)
    t.SetText(label)
    t.SetLayer(pcbnew.B_SilkS)
    t.SetMirrored(True)
    t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
    t.SetTextThickness(mm(h * 0.16))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetPosition(B(u0 + 1.8, (v0 + v1) / 2))
    letters = pcbnew.SHAPE_POLY_SET()
    t.TransformTextToPolySet(letters, mm(0.04), mm(0.005), pcbnew.ERROR_INSIDE)
    field.BooleanSubtract(letters)
    field.Fracture()
    # one shape per outline: the counters (b, d, A) are separate islands
    for i in range(field.OutlineCount()):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(pcbnew.SHAPE_POLY_SET(field.Outline(i)))
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(pcbnew.B_SilkS)
        board.Add(s)


def arrow(u, v, direction):
    """Filled triangle pointing to the edge (direction = +1 to the right, seen from below)."""
    sps = pcbnew.SHAPE_POLY_SET()
    sps.NewOutline()
    for du, dv in [(0, 0.9), (1.4 * direction, 0), (0, -0.9)]:
        p = B(u + du, v + dv)
        sps.Append(p.x, p.y)
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_POLY)
    s.SetPolyShape(sps)
    s.SetFilled(True)
    s.SetWidth(0)
    s.SetLayer(pcbnew.B_SilkS)
    board.Add(s)


def back_side():
    # Seen from below, the board's left side (USB, SD, battery) is on the right.
    for name, side, pos in G.IO:
        v = pos + G.OFF[1]
        if side == "left":
            arrow(G.W - 4.2, v, +1)
            text(G.W - 5.2, v, name, 1.5, "right")
        else:
            arrow(4.2, v, -1)
            text(5.2, v, name, 1.5, "left")
    # antenna, back edge (ESP32-A1S module, board frame)
    m = G.C.BOARD["module"]
    a0, a1 = G.W - (m["x1"] + G.OFF[0]), G.W - (m["x0"] + G.OFF[0])
    stroke([(a0, G.D - 1.4), (a1, G.D - 1.4)], 0.3)
    text((a0 + a1) / 2, G.D - 3.0, "Wi-Fi antenna: keep clear of metal and hands", 1.2, "centre")
    # central block (between the side labels: u 23..60)
    cu = G.W / 2
    text(cu, 58.8, "MAPA", 4.5, "centre", bold=True)
    text(cu, 54.4, "Mobile and Performative Acousmonium", 1.15, "centre")
    # ID box (written with a marker): white filled silkscreen, knocked-out labels,
    # vertically centred in their fields
    u0, u1, v0, v1 = cu - 16, cu + 16, 33.0, 48.0
    gap = 0.8                         # black line between the two fields
    vm = (v0 + v1) / 2
    white_field(u0, u1, vm + gap / 2, v1, "bird")
    white_field(u0, u1, v0, vm - gap / 2, "MAC")
    # partners: Ondulab | Micromonde (vectorised logos, see G.BOTTOM_LOGOS)
    bottom_logos()
    vl = G.BOTTOM_LOGOS[0][2]
    stroke([(cu, vl - 3.0), (cu, vl + 3.0)], 0.15)
    text(cu, 14.0, "MAPA v1 · 2026", 1.15, "centre")
    # front-edge buttons, boxed like keys (seen from below: mirrored)
    for label, (x, y) in G.BUTTON_LABELS:
        u = G.W - x
        half = max(2.3, 0.55 * 1.5 * len(label) + 0.9) if len(label) > 1 else 2.3
        r = pcbnew.PCB_SHAPE(board)
        r.SetShape(pcbnew.SHAPE_T_RECTANGLE)
        r.SetStart(B(u + half, y + 2.3))
        r.SetEnd(B(u - half, y - 2.3))
        r.SetCornerRadius(mm(0.8))
        r.SetWidth(mm(0.25))
        r.SetLayer(pcbnew.B_SilkS)
        board.Add(r)
        text(u, y, label, 1.5 if len(label) > 1 else 2.0, "centre", bold=True)


# ------------------------------------------------------------- settings
def settings():
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    board.SetFileName(TEMP_PCB)
    tb = board.GetTitleBlock()
    tb.SetTitle("MAPA — enclosure plate (top = bottom)")
    tb.SetCompany("Ondulab")
    tb.SetRevision("1")
    tb.SetDate("2026-11-26")
    tb.SetComment(0, "One design: side F = engraving (top of the enclosure), side B = connector labels (bottom)")
    tb.SetComment(1, "No copper. Black solder mask + white silkscreen")
    # Plot settings stored in the board: File > Plot in KiCad produces the same
    # Gerbers as build.sh (kicad-cli --board-plot-params).
    po = board.GetPlotOptions()
    layers = pcbnew.LSET()
    for c in GERBER_LAYERS:
        layers.AddLayer(c)
    po.SetLayerSelection(layers)
    po.SetOutputDirectory("fabrication/gerber/")
    po.SetUseGerberProtelExtensions(True)
    po.SetSubtractMaskFromSilk(False)
    po.SetDrillMarksType(pcbnew.DRILL_MARKS_NO_DRILL_SHAPE)
    board.SetPlotOptions(po)


def stackup_colours(path):
    """Adds the stackup (colours) to the file: 3D renders and manufacturers."""
    s = open(path, encoding="utf-8").read()
    if "(stackup" in s:
        return
    stack = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "None")
			(dielectric_constraints no)
		)
"""
    i = s.index("(setup")
    j = s.index("\n", i) + 1
    open(path, "w", encoding="utf-8").write(s[:j] + stack + s[j:])


if __name__ == "__main__":
    settings()
    outline()
    holes()
    engraving()
    back_side()
    pcbnew.SaveBoard(TEMP_PCB, board)
    stackup_colours(TEMP_PCB)
    for ext in ("kicad_pcb", "kicad_pro", "kicad_prl"):
        src = os.path.join(WORKDIR, NAME + "." + ext)
        if not os.path.exists(src):
            sys.exit(f"KiCad did not write {os.path.basename(src)}")
        shutil.copyfile(src, os.path.join(HERE, NAME + "." + ext))
    shutil.rmtree(WORKDIR, ignore_errors=True)
    print(f"wrote {NAME}.kicad_pro, .kicad_pcb, .kicad_prl")
