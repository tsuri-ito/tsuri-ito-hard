#!/usr/bin/env python3
"""Generate cardboard prototype templates (1:1 SVG, A4 landscape) and a simple 3D model (OBJ).

usage: python3 tools/make_cardboard.py
output: docs/cardboard/
All sizes in mm. Edit the constants below and re-run to change the design.
"""
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "cardboard")
os.makedirs(OUT, exist_ok=True)

# ---- design constants (mm) ----
BARREL_L, BARREL_W, BARREL_H = 200, 60, 30      # open-top tray that holds the board
GRIP_W, GRIP_D, GRIP_H = 30, 45, 110            # grip box (width x front-back x height)
GRIP_FROM_REAR = 15                             # grip front edge distance from barrel rear
BOARD_W, BOARD_L = 36, 76                       # proto board 76x36: long side along the barrel
BOARD_FROM_REAR = 20                            # board rear edge distance from rear wall
MARK_W, MARK_H, MARK_GAP, MARK_D = 80, 40, 50, 20   # front marker plate, marker spacing, marker diameter
NOTCH_W, NOTCH_H = 20, 12                       # USB cable notch at the base of the left side wall
NOTCH_FROM_REAR = BOARD_FROM_REAR + 1             # in line with the XIAO (rear end of the board)
BOARD_GAP_RIGHT = 3                             # board sits near the RIGHT wall; the left 20 mm is for the XIAO USB plug and the GY-521 overhang
TAB = 10                                        # glue tab

PAGE_W, PAGE_H = 297, 210


def svg(name, body):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}mm" height="{PAGE_H}mm" '
                f'viewBox="0 0 {PAGE_W} {PAGE_H}">\n'
                '<style>.cut{fill:none;stroke:#000;stroke-width:0.4}'
                '.fold{fill:none;stroke:#06c;stroke-width:0.3;stroke-dasharray:3 2}'
                '.ref{fill:none;stroke:#999;stroke-width:0.25;stroke-dasharray:1 1}'
                '.t{font:4px sans-serif;fill:#333}.s{font:3px sans-serif;fill:#666}</style>\n'
                f'{body}\n'
                # scale bar to verify 100% printing
                '<line x1="10" y1="200" x2="110" y2="200" stroke="#000" stroke-width="0.5"/>'
                '<line x1="10" y1="197" x2="10" y2="203" stroke="#000" stroke-width="0.5"/>'
                '<line x1="110" y1="197" x2="110" y2="203" stroke="#000" stroke-width="0.5"/>'
                '<text x="40" y="196" class="s">100 mm (print at 100% / check this length)</text>\n'
                '<text x="150" y="203" class="s">solid black = cut / blue dashed = fold</text>\n'
                '</svg>\n')


def rect(x, y, w, h, cls="cut"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{cls}"/>'


def line(x1, y1, x2, y2, cls="fold"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{cls}"/>'


def text(x, y, s, cls="t"):
    return f'<text x="{x}" y="{y}" class="{cls}">{s}</text>'


# ================= page 1: barrel tray =================
ox, oy = 18, 30                      # top-left of the bottom panel
L, W, H = BARREL_L, BARREL_W, BARREL_H
p = []
# outline of the cross-shaped net: bottom + 2 sides + front/rear walls
x0, y0 = ox + H, oy + H              # bottom panel origin
pts = [(x0 - TAB, oy), (x0 + L + TAB, oy), (x0 + L + TAB, y0), (x0 + L + H, y0),
       (x0 + L + H, y0 + W), (x0 + L + TAB, y0 + W), (x0 + L + TAB, y0 + W + H),
       (x0 - TAB, y0 + W + H), (x0 - TAB, y0 + W), (x0 - H, y0 + W), (x0 - H, y0), (x0 - TAB, y0)]
p.append('<path class="cut" d="M' + ' L'.join(f'{a},{b}' for a, b in pts) + ' z"/>')
# cut between side panels and end walls (the walls stand separately)
p += [line(x0 - TAB, y0, x0, y0, "cut"), line(x0 + L, y0, x0 + L + TAB, y0, "cut"),
      line(x0 - TAB, y0 + W, x0, y0 + W, "cut"), line(x0 + L, y0 + W, x0 + L + TAB, y0 + W, "cut")]
# folds: bottom panel edges + glue tab edges
p += [line(x0, y0, x0 + L, y0), line(x0, y0 + W, x0 + L, y0 + W),
      line(x0, y0, x0, y0 + W), line(x0 + L, y0, x0 + L, y0 + W),
      line(x0, oy, x0, y0), line(x0 + L, oy, x0 + L, y0),
      line(x0, y0 + W, x0, y0 + W + H), line(x0 + L, y0 + W, x0 + L, y0 + W + H)]
p.append(text(x0 - TAB + 1, oy + 5, "tab", "s"))
p.append(text(x0 + L + 1, oy + 5, "tab", "s"))
p.append(text(x0 + 5, oy + H / 2 + 1.5, "SIDE (left)  - fold up"))
p.append(text(x0 + 5, y0 + W + H / 2 + 1.5, "SIDE (right) - fold up"))
p.append(text(x0 - H + 2, y0 + W / 2, "REAR"))
p.append(text(x0 + L + 4, y0 + W / 2, "FRONT"))
p.append(text(x0 + 70, y0 + W / 2 + 12, "BOTTOM (inside)"))
# board footprint on the bottom (reference only)
bx = x0 + BOARD_FROM_REAR
by = y0 + W - BOARD_W - BOARD_GAP_RIGHT
p.append(rect(bx, by, BOARD_L, BOARD_W, "ref"))
p.append(text(bx + 2, by + 5, "proto board", "s"))
p.append(text(bx + 2, by + 9, "(XIAO at rear end, USB -> left side)", "s"))
# grip position under the bottom (reference)
gx = x0 + GRIP_FROM_REAR
gy = y0 + (W - GRIP_W) / 2
p.append(rect(gx, gy, GRIP_D, GRIP_W, "ref"))
p.append(text(gx + 2, gy + GRIP_W - 2, "grip (outside, below)", "s"))
# USB notch at the base of the LEFT side wall (XIAO USB faces this side)
nx = x0 + NOTCH_FROM_REAR
p.append(rect(nx, y0 - NOTCH_H, NOTCH_W, NOTCH_H, "cut"))
p.append(text(nx, y0 - NOTCH_H - 1.5, "USB notch", "s"))
p.append(text(10, 12, f"Page 1 / 2 : BARREL tray  {L} x {W} x {H} mm (open top)"))
svg("page1_barrel.svg", "\n".join(p))

# ================= page 2: grip + marker plate =================
p = []
gx0, gy0 = 15, 25
widths = [GRIP_D, GRIP_W, GRIP_D, GRIP_W]
x = gx0
for i, w in enumerate(widths):
    p.append(rect(x, gy0, w, GRIP_H, "cut" if False else "ref"))
    x += w
total = sum(widths)
p.append(f'<path class="cut" d="M{gx0},{gy0} h{total + TAB} v{GRIP_H} h{-(total + TAB)} z"/>')
x = gx0
for w in widths:
    x += w
    p.append(line(x, gy0, x, gy0 + GRIP_H))
p.append(text(gx0 + 3, gy0 + 8, "GRIP tube: fold 4 panels, glue the tab"))
p.append(text(gx0 + 3, gy0 + 14, f"{GRIP_W} x {GRIP_D} x {GRIP_H} mm", "s"))
# end caps
cx, cy = gx0, gy0 + GRIP_H + 8
p.append(rect(cx, cy, GRIP_D, GRIP_W))
p.append(rect(cx + GRIP_D + 8, cy, GRIP_D, GRIP_W))
p.append(text(cx + 2, cy + 6, "cap (top)", "s"))
p.append(text(cx + GRIP_D + 10, cy + 6, "cap (bottom)", "s"))
# marker plate
mx, my = 200, 25
p.append(rect(mx, my, MARK_W, MARK_H))
cxm = mx + MARK_W / 2
for dx, col, name in ((-MARK_GAP / 2, "#e33", "RED"), (MARK_GAP / 2, "#9c3", "YELLOW-GREEN")):
    p.append(f'<circle cx="{cxm + dx}" cy="{my + MARK_H / 2}" r="{MARK_D / 2}" fill="{col}" stroke="#000" stroke-width="0.3"/>')
p.append(text(mx, my - 3, f"MARKER plate (front)  markers {MARK_GAP} mm apart"))
p.append(text(mx, my + MARK_H + 6, "glue on the FRONT wall", "s"))
p.append(text(10, 12, "Page 2 / 2 : GRIP + MARKER plate"))
svg("page2_grip_marker.svg", "\n".join(p))

# ================= 3D model (OBJ, units = mm, Y up, Z = forward) =================
verts, faces = [], []


def box(name, x0, y0, z0, sx, sy, sz):
    base = len(verts) + 1
    for dx in (0, sx):
        for dy in (0, sy):
            for dz in (0, sz):
                verts.append((x0 + dx, y0 + dy, z0 + dz))
    i = lambda a, b, c: base + a * 4 + b * 2 + c
    q = [(i(0,0,0), i(0,0,1), i(0,1,1), i(0,1,0)), (i(1,0,0), i(1,1,0), i(1,1,1), i(1,0,1)),
         (i(0,0,0), i(1,0,0), i(1,0,1), i(0,0,1)), (i(0,1,0), i(0,1,1), i(1,1,1), i(1,1,0)),
         (i(0,0,0), i(0,1,0), i(1,1,0), i(1,0,0)), (i(0,0,1), i(1,0,1), i(1,1,1), i(0,1,1))]
    faces.append((name, q))


T = 3  # cardboard thickness
hw = BARREL_W / 2
box("barrel_bottom", -hw, 0, 0, BARREL_W, T, BARREL_L)
box("barrel_left", -hw, 0, 0, T, BARREL_H, BARREL_L)
box("barrel_right", hw - T, 0, 0, T, BARREL_H, BARREL_L)
box("barrel_rear", -hw, 0, 0, BARREL_W, BARREL_H, T)
box("barrel_front", -hw, 0, BARREL_L - T, BARREL_W, BARREL_H, T)
box("grip", -GRIP_W / 2, -GRIP_H, GRIP_FROM_REAR, GRIP_W, GRIP_H, GRIP_D)
box("board", hw - BOARD_GAP_RIGHT - BOARD_W, T, BOARD_FROM_REAR, BOARD_W, 12, BOARD_L)
box("gy521_overhang", hw - BOARD_GAP_RIGHT - BOARD_W - 16, T + 8, BOARD_FROM_REAR + 52, 16, 3, 21)
box("marker_plate", -MARK_W / 2, BARREL_H / 2 - MARK_H / 2, BARREL_L, MARK_W, MARK_H, T)

with open(os.path.join(OUT, "gun_model.obj"), "w") as f:
    f.write("# cardboard gun prototype, units mm, Y up, Z forward (muzzle = +Z)\n")
    for v in verts:
        f.write("v %.2f %.2f %.2f\n" % v)
    for name, qs in faces:
        f.write(f"g {name}\n")
        for qd in qs:
            f.write("f %d %d %d %d\n" % qd)

print("written:", sorted(os.listdir(OUT)))
