#!/usr/bin/env python3
"""Generate the illustrated cardboard gun assembly guide (docs/cardboard/guide.html).

usage: python3 tools/make_cardboard_guide.py [thickness_mm]
All drawings are generated from the constants below, so the numbers in the figures always match.
"""
import math, os, sys

T = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0   # cardboard thickness (mm)
L, W, H = 200, 60, 30            # barrel outer size
GW, GD, GH = 30, 45, 110         # grip outer size (width x front-back x height)
G_FROM_REAR = 15                 # grip front-back position: rear end of barrel -> grip rear face
BOARD_L, BOARD_W = 76, 36
BOARD_FROM_REAR, BOARD_GAP_R = 30, 3   # board starts 30 from the rear wall (room for the trigger-wire hole)
NOTCH_X0, NOTCH_W, NOTCH_H = 31, 20, 12  # USB notch in B (in line with the XIAO)
# buttons: tact switches glued on the OUTSIDE, wires go in through small holes
CAL_X, CAL_Y, HOLE_D = 130, 15, 4        # calibration: B (left side), 130 from rear, 15 from bottom edge
TRIG_FROM_TOP = 20                       # trigger: front panel of the grip (G), 20 below the top, centered
WH_X0, WH_X1, WH_Z0, WH_Z1 = 20, 28, 30, 40   # wire hole in A (from rear / from left edge): trigger wires go down into the grip
MW, MH, MGAP, MD = 80, 40, 50, 20

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "cardboard", "guide.html")
f1 = lambda v: f"{v:g}"

COL = {"A": "#f3d9a4", "B": "#e9c27f", "C": "#e9c27f", "D": "#d9a95c", "E": "#d9a95c",
       "F": "#c9e0f5", "G": "#9cc3e6", "H": "#7aa9d6", "I": "#f4f4f4", "board": "#3f8f4f"}


# ---------------------------------------------------------------- 2D helpers
class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.el = w, h, []

    def add(self, s):
        self.el.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="#333", sw=1.2, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def poly(self, pts, fill, stroke="#333", sw=1.0, alpha=1.0):
        p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" fill-opacity="{alpha}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>')

    def line(self, x1, y1, x2, y2, stroke="#333", sw=1.0, dash=None, marker=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = ' marker-end="url(#ah)"' if marker else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')

    def text(self, x, y, s, size=12, anchor="middle", fill="#222", bold=False):
        b = ' font-weight="bold"' if bold else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"{b}>{s}</text>')

    def circle(self, x, y, r, fill, stroke="#333"):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}"/>')

    def dim(self, x1, y1, x2, y2, label, off=14, size=11):
        """dimension line between (x1,y1)-(x2,y2) offset perpendicular by off px"""
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln * off, dx / ln * off
        a1, b1, a2, b2 = x1 + nx, y1 + ny, x2 + nx, y2 + ny
        self.line(x1, y1, a1 + nx * 0.25, b1 + ny * 0.25, "#888", 0.6)
        self.line(x2, y2, a2 + nx * 0.25, b2 + ny * 0.25, "#888", 0.6)
        self.add(f'<line x1="{a1:.1f}" y1="{b1:.1f}" x2="{a2:.1f}" y2="{b2:.1f}" stroke="#c0392b" stroke-width="0.9" '
                 'marker-start="url(#da)" marker-end="url(#da)"/>')
        tx, ty = (a1 + a2) / 2 + nx * 0.45, (b1 + b2) / 2 + ny * 0.45 + size * 0.35
        self.text(tx, ty, label, size, fill="#c0392b", bold=True)

    def render(self):
        defs = ('<defs><marker id="da" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                '<path d="M0,2 L5,5 L0,8" fill="none" stroke="#c0392b" stroke-width="1.5"/></marker>'
                '<marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
                '<path d="M0,0 L10,5 L0,10 z" fill="#2c7be5"/></marker></defs>')
        return (f'<svg viewBox="0 0 {self.w} {self.h}" width="100%" style="max-width:{self.w}px" '
                f'xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">{defs}{"".join(self.el)}</svg>')


# ---------------------------------------------------------------- 3D (oblique) helpers
class Iso:
    """x = front(+)/rear, y = up, z = depth (away from viewer). Cabinet-oblique projection."""

    def __init__(self, svg, ox, oy, s):
        self.s, self.ox, self.oy, self.svg = svg, ox, oy, s

    def p(self, x, y, z):
        k = self.svg
        return (self.ox + (x + z * 0.55) * k, self.oy - (y + z * 0.32) * k)

    def box(self, x, y, z, dx, dy, dz, fill, label=None, lsize=12, alpha=1.0):
        P = self.p
        front = [P(x, y, z), P(x + dx, y, z), P(x + dx, y + dy, z), P(x, y + dy, z)]
        top = [P(x, y + dy, z), P(x + dx, y + dy, z), P(x + dx, y + dy, z + dz), P(x, y + dy, z + dz)]
        side = [P(x + dx, y, z), P(x + dx, y, z + dz), P(x + dx, y + dy, z + dz), P(x + dx, y + dy, z)]
        self.s.poly(side, shade(fill, 0.82), alpha=alpha)
        self.s.poly(top, shade(fill, 1.06), alpha=alpha)
        self.s.poly(front, fill, alpha=alpha)
        if label:
            cx = sum(a for a, _ in front) / 4
            cy = sum(b for _, b in front) / 4
            self.s.text(cx, cy + 4, label, lsize, bold=True)

    def arrow(self, a, b):
        (x1, y1), (x2, y2) = self.p(*a), self.p(*b)
        self.s.line(x1, y1, x2, y2, "#2c7be5", 2.2, marker=True)


def shade(hexcol, k):
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    c = lambda v: max(0, min(255, int(v * k)))
    return f"#{c(r):02x}{c(g):02x}{c(b):02x}"


# ---------------------------------------------------------------- figures
def fig_overview():
    s = Svg(760, 330)
    S = 2.4
    ox, oy = 60, 70
    # side view
    s.text(20, 25, "横から見た図（左側面側から）", 14, "start", bold=True)
    s.rect(ox, oy, L * S, H * S, COL["B"])
    s.rect(ox + L * S, oy - (MH - H) / 2 * S, 3 * S, MH * S, COL["I"])
    gx = ox + G_FROM_REAR * S
    s.rect(gx, oy + H * S, GD * S, GH * S * 0.55, COL["F"])
    s.text(gx + GD * S / 2, oy + H * S + 40, "持ち手", 12)
    s.text(gx + GD * S / 2, oy + H * S + 56, "（高さ " + f1(GH) + "）", 11)
    s.line(gx, oy + H * S + GH * S * 0.55, gx + GD * S, oy + H * S + GH * S * 0.55, "#333", 1.2, dash="4 3")
    s.text(ox + L * S / 2, oy + H * S / 2 + 5, "銃身（上は開いている）", 13)
    s.text(ox + 4, oy - 8, "後ろ", 11, "start")
    s.text(ox + L * S + 4, oy - 30, "前（銃口）", 11, "start")
    s.dim(ox, oy, ox + L * S, oy, f1(L), off=-22)
    s.dim(ox, oy + H * S, gx, oy + H * S, f1(G_FROM_REAR), off=60)
    s.dim(gx, oy + H * S, gx + GD * S, oy + H * S, f1(GD), off=60)
    s.text(gx + GD * S + 30, oy + H * S + GH * S * 0.55 - 6, "（途中を省略して描いています）", 10, "start", "#888")
    # cross-section
    cx, cy = 590, 110
    s.text(560, 25, "後ろから見た断面", 14, "start", bold=True)
    s.rect(cx, cy, W * 2, T * 2, COL["A"])
    s.rect(cx, cy - H * 2 + T * 2, T * 2, H * 2 - T * 2, COL["B"])
    s.rect(cx + W * 2 - T * 2, cy - H * 2 + T * 2, T * 2, H * 2 - T * 2, COL["C"])
    s.rect(cx + (W - GW), cy + T * 2, GW * 2, 70, COL["F"])
    s.text(cx + 10, cy - H * 2 - 4, "左", 11)
    s.text(cx + W * 2 - 10, cy - H * 2 - 4, "右", 11)
    s.dim(cx, cy + T * 2, cx + W * 2, cy + T * 2, f1(W), off=95)
    s.dim(cx + W * 2, cy - H * 2 + T * 2, cx + W * 2, cy + T * 2, f1(H), off=-20)
    s.dim(cx + (W - GW), cy + 70, cx + (W + GW), cy + 70, f1(GW), off=12)
    return s.render()


def part(s, x, y, w, h, key, name, sc, extra=None, wl=None, hl=None):
    s.rect(x, y, w * sc, h * sc, COL[key], sw=1.4)
    s.text(x + w * sc / 2, y + h * sc / 2 - 2, key, 22, bold=True)
    s.text(x + w * sc / 2, y + h * sc / 2 + 16, name, 11)
    if extra:
        extra(s, x, y, sc)
    s.dim(x, y + h * sc, x + w * sc, y + h * sc, wl or f1(w), off=16)
    s.dim(x, y, x, y + h * sc, hl or f1(h), off=-16)


def fig_parts():
    s = Svg(780, 650)
    sc = 1.6
    s.text(20, 24, f"切り出す部品（t ＝ 段ボールの厚さ。図は t ＝ {f1(T)} の場合）", 14, "start", bold=True)
    y = 50
    def a_hole(s, x, y0, sc):
        s.rect(x + WH_X0 * sc, y0 + WH_Z0 * sc, (WH_X1 - WH_X0) * sc, (WH_Z1 - WH_Z0) * sc, "#fff", "#c0392b", 1.4, "4 2")
        s.text(x + 4, y0 + 12, "後ろ", 10, "start")
    part(s, 50, y, L, W, "A", "銃身の底 ×1（線の穴は拡大図）", sc, a_hole)

    def notch(s, x, y0, sc):
        s.rect(x + NOTCH_X0 * sc, y0 + (H - NOTCH_H) * sc, NOTCH_W * sc, NOTCH_H * sc, "#fff", "#c0392b", 1.4, "4 2")
        s.circle(x + CAL_X * sc, y0 + (H - CAL_Y) * sc, HOLE_D / 2 * sc + 1, "#fff", "#c0392b")
        s.text(x + 4, y0 + 12, "後ろ", 10, "start")
        s.text(x + L * sc - 4, y0 + 12, "前", 10, "end")
    y = 200
    part(s, 50, y, L, H, "B", "左側面 ×1（切り欠き・穴は拡大図）", sc, notch)
    y = 300
    part(s, 50, y, L, H, "C", "右側面 ×1", sc)
    dw = W - 2 * T
    part(s, 450, 200, dw, H, "D", "前の壁 ×1", sc, wl=f"60−2t＝{f1(dw)}")
    part(s, 600, 200, dw, H, "E", "後ろの壁 ×1", sc, wl=f"60−2t＝{f1(dw)}")
    gs = 1.6
    y = 400
    part(s, 50, y, GD, GH, "F", "持ち手 左右 ×2", gs)
    gw = GW - 2 * T
    def g_hole(s, x, y0, sc):
        s.circle(x + gw / 2 * sc, y0 + TRIG_FROM_TOP * sc, HOLE_D / 2 * sc + 1, "#fff", "#c0392b")
    part(s, 200, y, gw, GH, "G", "持ち手 前後 ×2", gs, g_hole, wl=f"30−2t＝{f1(gw)}")
    s.text(200 + gw * gs / 2, y + GH * gs + 44, "穴は「前」の1枚だけ", 10, fill="#c0392b")
    part(s, 330, y, GD, GW, "H", "持ち手の底 ×1", gs)

    def marks(s, x, y0, sc):
        for dx, c, n in ((-MGAP / 2, "#e53935", "赤"), (MGAP / 2, "#9ccc3c", "黄緑")):
            cx, cy = x + (MW / 2 + dx) * sc, y0 + MH / 2 * sc
            s.circle(cx, cy, MD / 2 * sc, c)
            s.text(cx, cy + 4, n, 10)
        s.dim(x + (MW / 2 - MGAP / 2) * sc, y0, x + (MW / 2 + MGAP / 2) * sc, y0, f"中心の間隔 {f1(MGAP)}", off=-14, size=10)

    part(s, 480, 470, MW, MH, "I", "", 1.9, marks)
    s.text(480 + MW * 1.9 / 2, 470 + MH * 1.9 + 44, "I：マーカー板 ×1（丸は直径 20）", 11)
    s.text(50, 635, "※ 寸法は外形。段ボールの目（中の波）は長い辺と平行にすると丈夫。", 11, "start", "#555")
    return s.render()


def fig_notch():
    s = Svg(780, 640)
    s.text(20, 24, "切り欠き・穴の拡大図（赤い点線＝切り取る）", 14, "start", bold=True)
    # --- B ---
    q = 2.4
    ox, oy = 40, 70
    s.text(ox, oy - 26, "B（左側面）：USB 切り欠き と キャリブレーションボタンの線の穴", 12, "start", bold=True)
    s.rect(ox, oy, L * q, H * q, COL["B"])
    s.rect(ox + NOTCH_X0 * q, oy + (H - NOTCH_H) * q, NOTCH_W * q, NOTCH_H * q, "#fff", "#c0392b", 1.6, "5 3")
    s.circle(ox + CAL_X * q, oy + (H - CAL_Y) * q, HOLE_D / 2 * q, "#fff", "#c0392b")
    s.dim(ox, oy + H * q, ox + NOTCH_X0 * q, oy + H * q, f1(NOTCH_X0), off=16, size=10)
    s.dim(ox + NOTCH_X0 * q, oy + H * q, ox + (NOTCH_X0 + NOTCH_W) * q, oy + H * q, f1(NOTCH_W), off=16, size=10)
    s.dim(ox + (NOTCH_X0 + NOTCH_W) * q, oy + H * q, ox + (NOTCH_X0 + NOTCH_W) * q, oy + (H - NOTCH_H) * q, f1(NOTCH_H), off=-14, size=10)
    s.dim(ox, oy, ox + CAL_X * q, oy, f"穴の中心 {f1(CAL_X)}", off=-14, size=10)
    s.dim(ox + CAL_X * q, oy + H * q, ox + CAL_X * q, oy + (H - CAL_Y) * q, f1(CAL_Y), off=-14, size=10)
    s.text(ox + CAL_X * q + 16, oy + (H - CAL_Y) * q + 4, f"直径 {f1(HOLE_D)}", 10, "start", "#c0392b")
    s.text(ox + 4, oy + 12, "後ろの端", 10, "start")
    s.text(ox + L * q - 4, oy + 12, "前の端", 10, "end")
    s.text(ox + L * q - 4, oy + H * q + 30, "下の辺（底に付く側）", 10, "end", "#555")
    # --- A ---
    oy2 = 250
    s.text(ox, oy2 - 26, "A（銃身の底）：引き金の線を持ち手へ通す穴（上から見た図）", 12, "start", bold=True)
    s.rect(ox, oy2, L * q, W * q, COL["A"])
    s.rect(ox + G_FROM_REAR * q, oy2 + (W - GW) / 2 * q, GD * q, GW * q, "none", "#1f5f9f", 1.2, "6 3")
    s.text(ox + (G_FROM_REAR + GD / 2) * q, oy2 + (W + GW) / 2 * q + 12, "持ち手が付く位置（裏側）", 10, fill="#1f5f9f")
    s.rect(ox + WH_X0 * q, oy2 + WH_Z0 * q, (WH_X1 - WH_X0) * q, (WH_Z1 - WH_Z0) * q, "#fff", "#c0392b", 1.6, "4 2")
    s.dim(ox, oy2, ox + WH_X0 * q, oy2, f1(WH_X0), off=-14, size=10)
    s.dim(ox + WH_X0 * q, oy2, ox + WH_X1 * q, oy2, f1(WH_X1 - WH_X0), off=-14, size=10)
    s.dim(ox + L * q, oy2, ox + L * q, oy2 + WH_Z0 * q, f"左の端から {f1(WH_Z0)}", off=-16, size=10)
    s.dim(ox + L * q, oy2 + WH_Z0 * q, ox + L * q, oy2 + WH_Z1 * q, f1(WH_Z1 - WH_Z0), off=-16, size=10)
    s.line(ox + WH_X1 * q, oy2 + WH_Z0 * q, ox + L * q, oy2 + WH_Z0 * q, "#bbb", 0.6, "2 2")
    s.text(ox + 4, oy2 + 12, "後ろ", 10, "start")
    s.text(ox + 4, oy2 + W * q - 4, "（上の辺＝左側）", 10, "start", "#555")
    # --- G ---
    ox3, oy3, q3 = 60, 440, 1.5
    gw = GW - 2 * T
    s.text(ox3 - 20, oy3 - 26, "G（持ち手の前の面）：引き金ボタンの線の穴", 12, "start", bold=True)
    s.rect(ox3, oy3, gw * q3 * 2, GH * q3, COL["G"])
    s.circle(ox3 + gw * q3, oy3 + TRIG_FROM_TOP * q3, HOLE_D / 2 * q3 * 2, "#fff", "#c0392b")
    s.dim(ox3 + gw * q3 * 2, oy3, ox3 + gw * q3 * 2, oy3 + TRIG_FROM_TOP * q3, f1(TRIG_FROM_TOP), off=-16, size=10)
    s.text(ox3 + gw * q3 * 2 + 40, oy3 + 20, "上の辺（銃身側）から 20", 11, "start")
    s.text(ox3 + gw * q3 * 2 + 40, oy3 + 38, f"左右の真ん中、直径 {f1(HOLE_D)}", 11, "start")
    s.text(ox3 + gw * q3 * 2 + 40, oy3 + 56, "（図は横に2倍に広げて描いています）", 10, "start", "#888")
    return s.render()


def fig_buttons():
    s = Svg(780, 330)
    s.text(20, 24, "手順7：ボタン（タクトスイッチ）を外側に貼る", 14, "start", bold=True)
    # tact switch with wires through hole
    def tact(x, y):
        s.rect(x, y, 36, 36, "#bbb", "#333", 1.2)
        s.circle(x + 18, y + 18, 9, "#555")
    s.text(40, 60, "1. 線を付けたタクトスイッチを用意", 12, "start")
    tact(60, 80)
    s.line(60, 86, 30, 140, "#00897b", 3)
    s.line(96, 110, 120, 150, "#212121", 3)
    s.text(40, 175, "対角の足に1本ずつ", 11, "start", "#555")
    s.text(260, 60, "2. 線を穴から内側へ通す", 12, "start")
    s.rect(270, 80, 14, 110, COL["B"])
    s.circle(277, 130, 5, "#fff", "#c0392b")
    tact(230, 112)
    s.line(266, 128, 300, 135, "#00897b", 3)
    s.line(266, 134, 300, 145, "#212121", 3)
    s.text(300, 175, "内側（基板側）へ", 11, "start", "#555")
    s.text(470, 60, "3. 本体をグルーガンで貼る", 12, "start")
    s.rect(500, 80, 14, 110, COL["B"])
    tact(462, 112)
    s.add('<path d="M460,112 q-6,18 0,36" fill="none" stroke="#f5b041" stroke-width="5"/>')
    s.add('<path d="M500,112 q6,18 0,36" fill="none" stroke="#f5b041" stroke-width="5"/>')
    s.text(470, 205, "ボタンの頭（丸い部分）には", 11, "start", "#555")
    s.text(470, 221, "接着剤を付けない", 11, "start", "#555")
    s.text(40, 260, "・キャリブレーション：B（左側面）の外側、穴の位置（後ろから 130、下から 15）", 12, "start")
    s.text(40, 280, "・引き金：持ち手の前の面（G）の外側、上から 20。人差し指で押せる位置", 12, "start")
    s.text(40, 300, "・引き金の線は、持ち手の中を上って、銃身の底（A）の穴から銃身の中へ出す", 12, "start")
    s.text(40, 320, "・線の先は、最後に基板のはんだ付けガイドの手順で基板につなぐ", 12, "start")
    return s.render()


def fig_barrel_steps():
    s = Svg(780, 600)
    k = 2.1
    # step 1
    s.text(20, 24, "手順1：底（A）の左右の端に、側面（B・C）を立てて貼る", 14, "start", bold=True)
    iso = Iso(s, 60, 280, k)
    iso.box(0, 0, 0, L, T, W, COL["A"], "A")
    iso.box(0, 70, W - T, L, H - T, T, COL["B"], "B（左・奥）")       # exploded upward
    iso.box(0, 22, 0, L, H - T, T, COL["C"], "C（右・手前）")
    iso.arrow((L * 0.35, 68, W - T / 2), (L * 0.35, T + 2, W - T / 2))
    iso.arrow((L * 0.8, 20, T / 2), (L * 0.8, T + 2, T / 2))
    s.text(560, 70, "・側面は底の「上」に立てる", 12, "start")
    s.text(560, 88, "・側面の外側の面を底の端にそろえる", 12, "start")
    s.text(560, 106, "・B（切り欠きあり）は左側", 12, "start")
    s.text(560, 124, "・切り欠きは後ろ寄り・下側", 12, "start")
    # step 2
    s.text(20, 340, "手順2：前の壁（D）と後ろの壁（E）を、左右の側面の間にはめて貼る", 14, "start", bold=True)
    iso = Iso(s, 60, 560, k)
    iso.box(0, 0, 0, L, T, W, COL["A"])
    iso.box(0, T, W - T, L, H - T, T, COL["B"], "B")
    iso.box(-30, T, T, T, H - T, W - 2 * T, COL["E"], "E")
    iso.box(L + 26, T, T, T, H - T, W - 2 * T, COL["D"], "D")
    iso.box(0, T, 0, L, H - T, T, COL["C"], "C")
    iso.arrow((-24, H / 2, W / 2), (-2, H / 2, W / 2))
    iso.arrow((L + 24, H / 2, W / 2), (L + 4, H / 2, W / 2))
    s.text(560, 400, "・D・E は底の上、B と C の間", 12, "start")
    s.text(560, 418, "・前＝銃口側に D、後ろに E", 12, "start")
    s.text(560, 436, "・グルーガン／木工用ボンド", 12, "start")
    s.text(560, 454, "・乾くまでマスキングテープで仮止め", 12, "start")
    return s.render()


def fig_grip_steps():
    s = Svg(780, 640)
    k = 2.0
    s.text(20, 24, "手順3：持ち手の筒を作る（F・F の間に G・G をはめる）", 14, "start", bold=True)
    # cross-section (top view of tube)
    cx, cy, q = 70, 60, 3.0
    s.text(cx, cy, "上から見た断面", 12, "start", bold=True)
    y0 = cy + 14
    s.rect(cx, y0, GD * q, T * q, COL["F"])
    s.rect(cx, y0 + (GW - T) * q, GD * q, T * q, COL["F"])
    s.rect(cx, y0 + T * q, T * q, (GW - 2 * T) * q, COL["G"])
    s.rect(cx + (GD - T) * q, y0 + T * q, T * q, (GW - 2 * T) * q, COL["G"])
    s.text(cx + GD * q / 2, y0 + T * q - 2, "F", 12, bold=True)
    s.text(cx + GD * q / 2, y0 + GW * q - 2, "F", 12, bold=True)
    s.text(cx + T * q / 2, y0 + GW * q / 2 + 4, "G", 11, bold=True)
    s.text(cx + GD * q - T * q / 2, y0 + GW * q / 2 + 4, "G", 11, bold=True)
    s.dim(cx, y0 + GW * q, cx + GD * q, y0 + GW * q, f"前後 {f1(GD)}", off=16)
    s.dim(cx + GD * q, y0, cx + GD * q, y0 + GW * q, f"幅 {f1(GW)}", off=-18)
    s.text(cx, y0 + GW * q + 46, "← 後ろ", 11, "start")
    s.text(cx + GD * q, y0 + GW * q + 46, "前 →", 11, "end")
    # iso exploded tube
    iso = Iso(s, 360, 330, k)
    iso.box(0, 0, GW - T, GD, GH, T, COL["F"], "F")
    iso.box(-26, 0, T, T, GH, GW - 2 * T, COL["G"], "G")
    iso.box(GD + 22, 0, T, T, GH, GW - 2 * T, COL["G"], "G")
    iso.box(0, 0, -20, GD, GH, T, COL["F"], "F")
    iso.arrow((-20, GH / 2, GW / 2), (-2, GH / 2, GW / 2))
    iso.arrow((GD + 20, GH / 2, GW / 2), (GD + 2, GH / 2, GW / 2))
    s.text(620, 120, "・G は F の間に、内側にはめる", 12, "start")
    s.text(620, 138, "・高さ 110 をそろえる", 12, "start")
    # step 4: bottom cap + attach
    s.text(20, 380, "手順4：底のフタ（H）を貼り、銃身の底の下に貼る", 14, "start", bold=True)
    bx, by, q = 60, 445, 1.9
    s.text(bx, by - 34, "銃身を裏返して、底（A）を下から見た図", 12, "start", bold=True)
    s.rect(bx, by, L * q, W * q, COL["A"])
    s.rect(bx + G_FROM_REAR * q, by + (W - GW) / 2 * q, GD * q, GW * q, COL["F"], "#1f5f9f", 1.8)
    s.text(bx + (G_FROM_REAR + GD / 2) * q, by + W / 2 * q + 4, "持ち手", 12, bold=True)
    s.text(bx + 6, by + W * q + 14, "後ろ", 11, "start")
    s.text(bx + L * q - 6, by + W * q + 14, "前", 11, "end")
    s.dim(bx, by, bx + G_FROM_REAR * q, by, f1(G_FROM_REAR), off=-14, size=10)
    s.dim(bx + G_FROM_REAR * q, by, bx + (G_FROM_REAR + GD) * q, by, f1(GD), off=-14, size=10)
    s.dim(bx + L * q, by, bx + L * q, by + (W - GW) / 2 * q, f1((W - GW) / 2), off=-16, size=10)
    s.dim(bx + L * q, by + (W - GW) / 2 * q, bx + L * q, by + (W + GW) / 2 * q, f1(GW), off=-16, size=10)
    s.text(bx + L * q + 50, by + 20, "・持ち手の上の口に接着剤", 12, "start")
    s.text(bx + L * q + 50, by + 38, "・左右は真ん中（両側 15）", 12, "start")
    s.text(bx + L * q + 50, by + 56, "・グルーガンが強い", 12, "start")
    s.text(bx + L * q + 50, by + 74, "・H は持ち手の下の口に", 12, "start")
    return s.render()


def fig_marker():
    s = Svg(780, 260)
    s.text(20, 24, "手順5：マーカー板（I）を前の壁（D）の外側に貼る（前から見た図）", 14, "start", bold=True)
    q = 2.4
    ox, oy = 220, 70
    s.rect(ox + (MW - W) / 2 * q, oy + (MH - H) / 2 * q, W * q, H * q, COL["D"], dash="5 3")
    s.rect(ox, oy, MW * q, MH * q, COL["I"] + "", sw=1.6)
    for dx, c in ((-MGAP / 2, "#e53935"), (MGAP / 2, "#9ccc3c")):
        s.circle(ox + (MW / 2 + dx) * q, oy + MH / 2 * q, MD / 2 * q, c)
    s.line(ox + MW / 2 * q, oy - 10, ox + MW / 2 * q, oy + MH * q + 10, "#888", 0.8, "3 3")
    s.dim(ox, oy + MH * q, ox + MW * q, oy + MH * q, f1(MW), off=18)
    s.dim(ox + MW * q, oy, ox + MW * q, oy + MH * q, f1(MH), off=-18)
    s.text(ox + MW * q + 60, oy + 30, "点線の四角 ＝ 銃身の前の壁（60 × 30）", 12, "start")
    s.text(ox + MW * q + 60, oy + 50, "左右・上下の真ん中をそろえる", 12, "start")
    s.text(ox + MW * q + 60, oy + 70, "板は壁より大きく、周りにはみ出す", 12, "start")
    for dx in (-MGAP / 2, MGAP / 2):
        s.circle(ox + (MW / 2 + dx) * q, oy + MH / 2 * q, 2.5 * q, "#fff", "#c0392b")
    s.text(ox + MW * q + 60, oy + 100, "白い丸 ＝ LED の穴（直径 5）", 12, "start", fill="#c0392b")
    s.text(ox + MW * q + 60, oy + 120, "貼ったあと、I と D をまとめて突き通す", 12, "start", fill="#c0392b")
    return s.render()


def fig_board():
    s = Svg(780, 330)
    s.text(20, 24, "手順6：基板を銃身の底に貼る（上から見た図）", 14, "start", bold=True)
    q = 2.6
    ox, oy = 90, 80
    s.rect(ox, oy, L * q, W * q, COL["A"])
    s.rect(ox, oy, L * q, T * q, COL["B"])
    s.rect(ox, oy + (W - T) * q, L * q, T * q, COL["C"])
    s.rect(ox + NOTCH_X0 * q, oy - 4, NOTCH_W * q, T * q + 4, "#fff", "#c0392b", 1.2, "3 2")
    s.text(ox + (NOTCH_X0 + NOTCH_W / 2) * q, oy - 8, "USB 切り欠き（左側面）", 10, fill="#c0392b")
    bx = ox + (T + BOARD_FROM_REAR) * q
    by = oy + (W - T - BOARD_GAP_R - BOARD_W) * q
    s.rect(bx, by, BOARD_L * q, BOARD_W * q, COL["board"])
    s.rect(bx + 3 * q, by - 4, 18 * q, 22 * q, "#2b2b2b")
    s.text(bx + 12 * q, by + 8 * q, "XIAO", 11, fill="#fff", bold=True)
    s.rect(bx + 50 * q, by - 16 * q, 21 * q, 16 * q, "#3a6fb0")
    s.text(bx + 60 * q, by - 7 * q, "GY-521", 10, fill="#fff", bold=True)
    s.text(bx + BOARD_L * q / 2 + 10, by + BOARD_W * q / 2 + 8, "試作基板 76 × 36", 12, fill="#fff", bold=True)
    s.dim(ox + T * q, by + BOARD_W * q, bx, by + BOARD_W * q, f1(BOARD_FROM_REAR), off=14, size=10)
    s.dim(bx, by + BOARD_W * q, bx + BOARD_L * q, by + BOARD_W * q, f1(BOARD_L), off=14, size=10)
    s.dim(bx + BOARD_L * q, by + BOARD_W * q, bx + BOARD_L * q, oy + (W - T) * q, f1(BOARD_GAP_R), off=-14, size=10)
    s.text(ox - 6, oy + W * q / 2, "後ろ", 11, "end")
    s.text(ox + L * q + 8, oy + W * q / 2, "前 →", 11, "start")
    s.text(ox + L * q + 8, oy + 12, "左", 11, "start")
    s.text(ox + L * q + 8, oy + W * q - 4, "右", 11, "start")
    s.text(ox, oy + W * q + 50, "・長い辺を前後に、XIAO を後ろ寄りに。XIAO の USB と GY-521 は左（すき間側）を向く", 12, "start")
    s.text(ox, oy + W * q + 68, "・基板の裏に厚めの両面テープ（クッションタイプ）。底に平らに、まっすぐ貼る", 12, "start")
    s.text(ox, oy + W * q + 86, "・USB ケーブルは左側面の切り欠きから外へ出す", 12, "start")
    return s.render()


def fig_finished():
    s = Svg(780, 420)
    s.text(20, 24, "完成イメージ", 14, "start", bold=True)
    iso = Iso(s, 140, 240, 2.0)
    iso.box(G_FROM_REAR, -GH, (W - GW) / 2, GD, GH, GW, COL["F"])
    iso.box(0, 0, 0, L, T, W, COL["A"])
    iso.box(0, T, W - T, L, H - T, T, COL["B"])
    iso.box(-T, T, T, T, H - T, W - 2 * T, COL["E"])
    iso.box(T + BOARD_FROM_REAR, T, W - T - BOARD_GAP_R - BOARD_W, BOARD_L, 2, BOARD_W, COL["board"])
    iso.box(T + BOARD_FROM_REAR + 3, T + 2, W - T - BOARD_GAP_R - 21, 18, 8, 21, "#333333")
    iso.box(L - T, T, T, T, H - T, W - 2 * T, COL["D"])
    iso.box(0, T, 0, L, H - T, T, COL["C"], alpha=0.35)
    iso.box(L, (H - MH) / 2, (W - MW) / 2, 3, MH, MW, COL["I"])
    iso.box(G_FROM_REAR + GD, -TRIG_FROM_TOP - 3, (W - 6) / 2, 4, 6, 6, "#555555")   # trigger button
    s.text(40, 60, "上は開いている（基板が見える）", 12, "start")
    s.text(40, 80, "前面にマーカー（赤・黄緑）", 12, "start")
    s.text(40, 100, "USB ケーブルは左側面から出す", 12, "start")
    s.text(40, 120, "（手前の右側面は透かして描いています）", 11, "start", "#888")
    s.text(40, 140, "引き金：持ち手の前の面／キャリブレーション：左側面（奥側、この図では見えない）", 11, "start")
    return s.render()


def table_rows():
    rows = [("A", "銃身の底", 1, f"{L} × {W}", "引き金の線の穴"), ("B", "銃身の左側面", 1, f"{L} × {H}", "USB 切り欠き・ボタンの線の穴"),
            ("C", "銃身の右側面", 1, f"{L} × {H}", ""), ("D", "銃身の前の壁", 1, f"{f1(W - 2 * T)} × {H}", "60−2t"),
            ("E", "銃身の後ろの壁", 1, f"{f1(W - 2 * T)} × {H}", "60−2t"), ("F", "持ち手の左右", 2, f"{GH} × {GD}", ""),
            ("G", "持ち手の前後", 2, f"{GH} × {f1(GW - 2 * T)}", "30−2t。前の1枚に引き金の線の穴"), ("H", "持ち手の底", 1, f"{GD} × {GW}", ""),
            ("I", "マーカー板", 1, f"{MW} × {MH}", "丸 直径20・間隔50。丸の中心に LED の穴 直径5")]
    return "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in rows)


html = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>段ボール銃 組み立てガイド</title>
<style>
body{{font-family:-apple-system,"Hiragino Sans",sans-serif;margin:0;padding:24px 16px;background:#fafafa;color:#222}}
main{{max-width:820px;margin:auto}} h1{{font-size:22px}} h2{{font-size:17px;margin-top:36px;border-left:5px solid #2c7be5;padding-left:8px}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px;margin:12px 0}}
table{{border-collapse:collapse;width:100%;font-size:14px}} td,th{{border:1px solid #ccc;padding:5px 8px;text-align:left}} th{{background:#eef3fb}}
.note{{font-size:13px;color:#555}}
</style></head><body><main>
<h1>段ボール銃 組み立てガイド</h1>
<p class="note">単位はすべて mm。図の数字は <code>tools/make_cardboard_guide.py</code> から自動で作っているので、表と図の値は一致します。
段ボールの厚さ t ＝ <b>{f1(T)}</b> mm で計算しています（違う厚さなら <code>python3 tools/make_cardboard_guide.py 5</code> のように厚さを指定して作り直せます）。</p>

<h2>1. 全体の形</h2><section>{fig_overview()}</section>

<h2>2. 部品一覧</h2><section>
<table><tr><th>記号</th><th>部品</th><th>枚数</th><th>寸法（縦 × 横）</th><th>備考</th></tr>{table_rows()}</table>
</section><section>{fig_parts()}</section><section>{fig_notch()}</section>

<h2>3. 銃身を組み立てる</h2><section>{fig_barrel_steps()}</section>
<h2>4. 持ち手を組み立てて付ける</h2><section>{fig_grip_steps()}</section>
<h2>5. マーカー板を付ける</h2><section>{fig_marker()}</section>
<h2>5-2. LED を付ける</h2><section><ol>
<li>マーカー板を貼ったあと、<b>丸の中心（左端から 15 と 65、上から 20）</b>に、目打ちや鉛筆で <b>直径 5 の穴</b>を、マーカー板（I）と前の壁（D）をまとめて突き通して開ける（穴が側面の内側に少しかかってもよい）</li>
<li>LED を<b>前から</b>差し込む（赤い丸に赤 LED、黄緑の丸に緑 LED）。頭が少し出るくらいで、裏から<b>グルーガンで止める</b></li>
<li>銃身の中に出た足に、基板からの線をはんだ付けする：<b>長い足（＋）← 赤い線</b>。赤 LED は基板の (16,4)−・(17,4)＋、緑 LED は (16,7)−・(17,7)＋</li>
<li>つなぎ目を熱収縮チューブかビニールテープで覆う。線は銃身の底に沿わせてテープで止める</li>
</ol>
<p class="note">カメラは画面の側から銃口を見るので、LED は必ず前を向ける。色付きの丸（受動マーカー）と LED の両方を同じ位置で試せる。</p></section>

<h2>6. 基板を載せる</h2><section>{fig_board()}</section>
<h2>7. ボタンを付ける</h2><section>{fig_buttons()}</section>
<h2>8. 完成</h2><section>{fig_finished()}</section>

<h2>道具・材料</h2><section><ul>
<li>段ボール、カッター、金属の定規（30cm 以上）、カッターマット、鉛筆</li>
<li>グルーガン（強くて早い）または木工用ボンド＋マスキングテープ</li>
<li>厚めの両面テープ（基板を貼る）、赤・黄緑の色紙や丸シール（マーカー）</li>
</ul>
<p class="note">切るときは、定規を当てて何回かに分けて切る。一度で切ろうとすると曲がる。</p></section>
</main></body></html>"""

with open(OUT, "w") as f:
    f.write(html)
print("written", os.path.normpath(OUT))
