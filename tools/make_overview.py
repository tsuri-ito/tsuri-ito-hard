#!/usr/bin/env python3
"""試作基板と、基板の外の LED・ボタンの位置をまとめた全体図を作る。
出力: docs/proto_overview.html
寸法は docs/cardboard/cut_list.md と docs/proto_board.md に合わせている（単位 mm）。
"""
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "proto_overview.html")
T = 3            # 段ボールの厚さ
L, W, H = 200, 60, 30
BOARD_L, BOARD_W = 76, 36
B_REAR = T + 30  # 基板の後ろの端（銃身の後ろの外側から）
B_TOP = T + 20   # 基板の上の辺（左側面の外側から）。右の壁から 3 → 60-3-3-36=18 → 外側から 21
B_TOP = W - T - 3 - BOARD_W
PITCH = 2.54
OFF = (BOARD_L - 28 * PITCH) / 2  # 端から最初の穴まで
OFFY = (BOARD_W - 12 * PITCH) / 2
S = 4.2          # 1mm あたりの px
OX, OY = 60, 90  # 上から見た図の原点（銃身の後ろ・左の角）

COL = {"red": "#e53935", "grn": "#7cb342", "blk": "#212121", "btn": "#00897b"}


def hole(x, y):
    """基板の穴 (x,y) → 上から見た図の px"""
    mx = B_REAR + OFF + (x - 0.5) * PITCH
    my = B_TOP + OFFY + (y - 0.5) * PITCH
    return OX + mx * S, OY + my * S


def P(mx, my):
    return OX + mx * S, OY + my * S


# 基板の部品と配線は make_proto_guide.py のデータをそのまま使う（二重管理しない）
_src = open(os.path.join(os.path.dirname(__file__), "make_proto_guide.py")).read()
_ns = {}
exec(_src[_src.index("PARTS = ["):_src.index("STEPS = [")], _ns)
PARTS, PIN_LABEL, NET_COL, WIRES = _ns["PARTS"], _ns["PIN_LABEL"], _ns["NET_COL"], _ns["WIRES"]
NET_NAME = {"5V": "5V", "3V3": "3V3", "GND": "GND", "sig": "I2C 信号", "led": "LED 回路", "btn": "ボタン", "bat": "電池＋"}


def route(a, b, k):
    """穴 a→b を、穴と穴の間（半ピッチずらした通り道）を通って結ぶ。
    ほかの穴の上を通ると、そこにつながっているように見えるため。k で少しずらして重なりを減らす"""
    (x1, y1), (x2, y2) = a, b
    j = ((k % 5) - 2) * 0.07
    sy = 1 if y2 >= y1 else -1
    sx = 1 if x2 >= x1 else -1
    if y1 == y2:
        if abs(x2 - x1) == 1:
            return [a, b]
        ly = y1 + 0.5 + j
        return [a, (x1, ly), (x2, ly), b]
    if x1 == x2:
        if abs(y2 - y1) == 1:
            return [a, b]
        lx = x1 + 0.5 + j
        return [a, (lx, y1), (lx, y2), b]
    ly = y1 + 0.5 * sy + j
    lx = x2 - 0.5 * sx + j
    return [a, (x1, ly), (lx, ly), (lx, y2), b]


def board_view():
    pt = 34
    ox, oy = 60, 90
    def Hh(x, y):
        return ox + (x - 0.5) * pt, oy + (y - 0.5) * pt
    o = []
    a = o.append
    a('<svg viewBox="0 0 1100 600" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">')
    a('<text x="10" y="22" font-size="15" font-weight="bold">図3：基板の拡大（表から見た図。裏の配線を透かして描いている）</text>')
    a('<text x="10" y="42" font-size="12" fill="#555">上の辺＝銃身の左側面の側（XIAO の USB・GY-521 がはみ出す）、左＝後ろ、右＝銃口</text>')
    a(f'<rect x="{ox}" y="{oy}" width="{28*pt}" height="{12*pt}" fill="#e3f1e3" stroke="#2e7d32" stroke-width="2"/>')
    for x in range(1, 29):
        a(f'<text x="{Hh(x,1)[0]}" y="{oy-6}" font-size="10" text-anchor="middle" fill="#888">{x}</text>')
        for y in range(1, 13):
            hx, hy = Hh(x, y)
            a(f'<circle cx="{hx}" cy="{hy}" r="3" fill="#b9d6b9"/>')
    for y in range(1, 13):
        a(f'<text x="{ox-8}" y="{Hh(1,y)[1]+4}" font-size="10" text-anchor="end" fill="#888">{y}</text>')
    # 部品（うすく）
    p1, p2 = Hh(2, 2), Hh(8, 8)
    a(f'<rect x="{p1[0]-14}" y="{p1[1]-40}" width="{p2[0]-p1[0]+28}" height="{p2[1]-p1[1]+54}" fill="#37474f" fill-opacity=".12" stroke="#37474f" stroke-dasharray="5 3" rx="4"/>')
    a(f'<text x="{(p1[0]+p2[0])/2}" y="{p1[1]-46}" font-size="12" text-anchor="middle" font-weight="bold" fill="#37474f">XIAO（USB は上へ）</text>')
    p1, p2 = Hh(21, 2), Hh(28, 2)
    a(f'<rect x="{p1[0]-14}" y="{p1[1]-60}" width="{p2[0]-p1[0]+28}" height="74" fill="#1e5aa8" fill-opacity=".12" stroke="#1e5aa8" stroke-dasharray="5 3" rx="4"/>')
    a(f'<text x="{(p1[0]+p2[0])/2}" y="{p1[1]-66}" font-size="12" text-anchor="middle" font-weight="bold" fill="#1e5aa8">GY-521（上へはみ出す）</text>')
    for key, lab, holes, kind, col in PARTS:
        if kind == "res":
            q1, q2 = Hh(*holes[0]), Hh(*holes[1])
            a(f'<rect x="{q1[0]-7}" y="{q1[1]+8}" width="14" height="{q2[1]-q1[1]-16}" rx="5" fill="#d8b77a" stroke="#8d6e3f"/>')
            a(f'<text x="{q1[0]+10}" y="{(q1[1]+q2[1])/2+4}" font-size="11" font-weight="bold" fill="#5d4037">{key}</text>')
        elif kind == "diode":
            q1, q2 = Hh(*holes[0]), Hh(*holes[1])
            a(f'<rect x="{q1[0]-8}" y="{q1[1]+8}" width="16" height="{q2[1]-q1[1]-16}" rx="3" fill="#222" stroke="#000"/>')
            a(f'<rect x="{q1[0]-8}" y="{q1[1]+11}" width="16" height="7" fill="#ddd"/>')
            a(f'<text x="{q1[0]+12}" y="{(q1[1]+q2[1])/2+4}" font-size="11" font-weight="bold">D1</text>')
            a(f'<text x="{q1[0]+12}" y="{(q1[1]+q2[1])/2+18}" font-size="9" fill="#555">帯＝上</text>')
        elif kind == "tr":
            q1, q2 = Hh(*holes[0]), Hh(*holes[2])
            a(f'<rect x="{q1[0]-10}" y="{q1[1]-12}" width="{q2[0]-q1[0]+20}" height="24" rx="10" fill="#555" fill-opacity=".25" stroke="#333"/>')
            a(f'<text x="{(q1[0]+q2[0])/2}" y="{q1[1]-16}" font-size="11" text-anchor="middle" font-weight="bold">Q1</text>')
    # 配線
    for i, (w, p, q, net, m) in enumerate(WIRES):
        c = NET_COL[net]
        pts = [Hh(*h) for h in route(p, q, i)]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        a(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="3" stroke-opacity=".85" stroke-linejoin="round"/>')
        seg = max(range(len(pts) - 1), key=lambda n: abs(pts[n+1][0]-pts[n][0]) + abs(pts[n+1][1]-pts[n][1]))
        mx, my = (pts[seg][0] + pts[seg+1][0]) / 2, (pts[seg][1] + pts[seg+1][1]) / 2
        a(f'<text x="{mx+4}" y="{my-4}" font-size="10" font-weight="bold" fill="{c}" stroke="#fff" stroke-width="3" paint-order="stroke">{w}</text>')
    # 穴のラベル
    used = set()
    for w, p, q, net, m in WIRES:
        used |= {p, q}
    for (x, y), lab in PIN_LABEL.items():
        hx, hy = Hh(x, y)
        a(f'<circle cx="{hx}" cy="{hy}" r="5" fill="#fff" stroke="#333" stroke-width="1.5"/>')
        a(f'<text x="{hx}" y="{hy+17}" font-size="9" text-anchor="middle" fill="#333" stroke="#fff" stroke-width="3" paint-order="stroke">{lab}</text>')
    # 外へ出る線
    ext = [((17, 4), "#e53935", "→ 赤 LED ＋（長い足）"), ((16, 4), "#212121", "→ 赤 LED −"),
           ((17, 7), "#e53935", "→ 黄緑 LED ＋"), ((16, 7), "#212121", "→ 黄緑 LED −")]
    for (x, y), c, t in ext:
        hx, hy = Hh(x, y)
        a(f'<circle cx="{hx}" cy="{hy}" r="7" fill="none" stroke="{c}" stroke-width="3"/>')
    bx = ox + 28 * pt + 6
    a(f'<text x="{bx}" y="{Hh(1,4)[1]}" font-size="11" fill="#e53935" font-weight="bold">(16,4)(17,4)</text><text x="{bx}" y="{Hh(1,4)[1]+14}" font-size="11">→ 赤 LED</text>')
    a(f'<text x="{bx}" y="{Hh(1,7)[1]}" font-size="11" fill="#7cb342" font-weight="bold">(16,7)(17,7)</text><text x="{bx}" y="{Hh(1,7)[1]+14}" font-size="11">→ 黄緑 LED</text>')
    for (x, y) in ((2, 11), (3, 11), (7, 11), (8, 11)):
        hx, hy = Hh(x, y)
        a(f'<circle cx="{hx}" cy="{hy}" r="7" fill="none" stroke="#00897b" stroke-width="3"/>')
    a(f'<text x="{Hh(2.5,12)[0]}" y="{oy+12*pt+20}" font-size="12" text-anchor="middle" fill="#00897b" font-weight="bold">↓ 引き金へ</text>')
    for (x, y) in ((22, 11), (23, 11)):
        hx, hy = Hh(x, y)
        a(f'<circle cx="{hx}" cy="{hy}" r="7" fill="none" stroke="#6d4c41" stroke-width="3"/>')
    a(f'<text x="{Hh(22.5,12)[0]}" y="{oy+12*pt+20}" font-size="12" text-anchor="middle" fill="#6d4c41" font-weight="bold">↓ 電池（＋はスイッチ経由）へ</text>')
    a(f'<text x="{Hh(7.5,12)[0]}" y="{oy+12*pt+20}" font-size="12" text-anchor="middle" fill="#00897b" font-weight="bold">↓ キャリブレーションへ</text>')
    # 凡例
    lx, ly = ox + 120, oy + 12 * pt + 40
    for i, (net, c) in enumerate(NET_COL.items()):
        a(f'<line x1="{lx+i*104}" y1="{ly}" x2="{lx+i*104+26}" y2="{ly}" stroke="{c}" stroke-width="4"/><text x="{lx+i*104+32}" y="{ly+4}" font-size="11">{NET_NAME[net]}</text>')
    a(f'<text x="{ox}" y="{ly+30}" font-size="11" fill="#555">丸で囲んだ穴＝基板の外へ線を出す穴（表から挿して裏ではんだ付け）。線の通り道は目安で、両端の穴が合っていればよい。</text>')
    a('</svg>')
    return "\n".join(o)


def top_view():
    o = []
    a = o.append
    a('<svg viewBox="0 0 1100 500" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">')
    a('<text x="10" y="22" font-size="15" font-weight="bold">図1：上から見た図（銃身の中）　左＝後ろ、右＝銃口</text>')
    # 銃身
    x0, y0 = P(0, 0)
    a(f'<rect x="{x0}" y="{y0}" width="{L*S}" height="{W*S}" fill="#f3e3c3" stroke="#8d6e3f" stroke-width="2"/>')
    a(f'<rect x="{x0+T*S}" y="{y0+T*S}" width="{(L-2*T)*S}" height="{(W-2*T)*S}" fill="#fbf3e2" stroke="#c8a165"/>')
    a(f'<text x="{x0+300}" y="{y0-8}" font-size="12" fill="#8d6e3f">左側面（B）＝ USB の側</text>')
    a(f'<text x="{x0+700}" y="{y0+W*S+18}" font-size="12" fill="#8d6e3f">右側面（C）</text>')
    a(f'<text x="{x0-50}" y="{y0+W*S/2}" font-size="12" fill="#8d6e3f">後ろ</text>')
    # 持ち手（下にある）
    gx, gy = P(15, 15)
    a(f'<rect x="{gx}" y="{gy}" width="{45*S}" height="{30*S}" fill="none" stroke="#999" stroke-dasharray="6 4"/>')
    a(f'<text x="{gx+4}" y="{gy-5}" font-size="11" fill="#777">持ち手（底の下）</text>')
    # USB 切り欠き
    ux, uy = P(31, -1)
    a(f'<rect x="{ux}" y="{uy}" width="{20*S}" height="{(T+2)*S}" fill="#fff" stroke="#c0392b" stroke-dasharray="3 2"/>')
    a(f'<text x="{ux}" y="{uy-6}" font-size="11" fill="#c0392b">USB 切り欠き</text>')
    # 基板
    bx, by = P(B_REAR, B_TOP)
    a(f'<rect x="{bx}" y="{by}" width="{BOARD_L*S}" height="{BOARD_W*S}" fill="#cfe8cf" stroke="#2e7d32" stroke-width="2"/>')
    for x in range(1, 29):
        for y in range(1, 13):
            hx, hy = hole(x, y)
            a(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="1.6" fill="#a5c9a5"/>')
    # XIAO（USB が上へはみ出す）
    x1, y1 = hole(2, 2); x2, y2 = hole(8, 8)
    a(f'<rect x="{x1-6}" y="{y1-22}" width="{x2-x1+12}" height="{y2-y1+28}" fill="#37474f" fill-opacity=".85" rx="3"/>')
    a(f'<rect x="{(x1+x2)/2-14}" y="{y1-34}" width="28" height="16" fill="#b0bec5" stroke="#333"/>')
    a(f'<text x="{(x1+x2)/2}" y="{(y1+y2)/2}" font-size="13" fill="#fff" text-anchor="middle" font-weight="bold">XIAO</text>')
    a(f'<text x="{(x1+x2)/2}" y="{(y1+y2)/2+16}" font-size="10" fill="#fff" text-anchor="middle">USB は左へ</text>')
    # GY-521
    x1, y1 = hole(21, 2); x2, _ = hole(28, 2)
    a(f'<rect x="{x1-6}" y="{y1-66}" width="{x2-x1+12}" height="72" fill="#1e5aa8" fill-opacity=".85" rx="3"/>')
    a(f'<text x="{(x1+x2)/2}" y="{y1-34}" font-size="12" fill="#fff" text-anchor="middle" font-weight="bold">GY-521</text>')
    a(f'<text x="{(x1+x2)/2}" y="{y1-20}" font-size="10" fill="#fff" text-anchor="middle">左へはみ出す</text>')
    # 抵抗・トランジスタの場所（目印だけ）
    for (xa, ya), (xb, yb), lab in (((10, 2), (10, 6), "R1"), ((13, 7), (13, 11), "R2"), ((19, 5), (19, 9), "R3"), ((20, 5), (20, 9), "R4")):
        p, q = hole(xa, ya), hole(xb, yb)
        a(f'<line x1="{p[0]}" y1="{p[1]}" x2="{q[0]}" y2="{q[1]}" stroke="#a1887f" stroke-width="5"/>')
        a(f'<text x="{p[0]+5}" y="{(p[1]+q[1])/2}" font-size="9" fill="#5d4037">{lab}</text>')
    p, q = hole(12, 5), hole(14, 5)
    a(f'<rect x="{p[0]-4}" y="{p[1]-5}" width="{q[0]-p[0]+8}" height="10" fill="#555"/><text x="{p[0]}" y="{p[1]-8}" font-size="9">Q1</text>')

    # 基板の中の配線（細く）
    for i, (w, p, q, net, m) in enumerate(WIRES):
        pts = [hole(*h) for h in route(p, q, i)]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        a(f'<path d="{d}" fill="none" stroke="{NET_COL[net]}" stroke-width="1.6" stroke-opacity=".8"/>')

    def wire(pts, c, w=2.5, dash=None):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        a(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"{da}/>')

    # 電池ボックス（銃身の前の方、右の壁に寄せる。左の壁のキャリブレーションの穴をふさがないため。単3×3 横並び 約 58×47×16 を想定・要実測）
    BX0, BW, BD = 118, 58, 47
    ex, ey = P(BX0, W - T - BD)
    a(f'<rect x="{ex}" y="{ey}" width="{BW*S}" height="{BD*S}" rx="6" fill="#455a64" fill-opacity=".75" stroke="#222"/>')
    for k in range(3):
        a(f'<rect x="{ex+6}" y="{ey+8+k*BD*S/3}" width="{BW*S-12}" height="{BD*S/3-16}" rx="20" fill="#cfd8dc" fill-opacity=".8"/>')
    a(f'<text x="{ex+BW*S/2}" y="{ey+BD*S/2+4}" font-size="13" text-anchor="middle" font-weight="bold" fill="#fff">電池ボックス 単3×3</text>')
    a(f'<text x="{ex+BW*S/2}" y="{ey+BD*S/2+20}" font-size="10" text-anchor="middle" fill="#fff">後ろから {BX0}〜{BX0+BW}（要実測）</text>')
    # スライドスイッチ（後ろの壁 E の外側、真ん中）
    sx, sy = P(0, W / 2)
    a(f'<rect x="{sx-22}" y="{sy-16}" width="20" height="32" rx="3" fill="#90a4ae" stroke="#333"/><rect x="{sx-30}" y="{sy-6}" width="10" height="12" fill="#37474f"/>')
    a(f'<text x="{sx-34}" y="{sy+34}" font-size="11" font-weight="bold" fill="#6d4c41">スライドスイッチ</text>')
    a(f'<text x="{sx-34}" y="{sy+48}" font-size="10" fill="#6d4c41">（後ろの壁の外）</text>')
    bp, bm = hole(22, 11), hole(23, 11)
    eL = P(BX0, 0)[0]
    yr = P(0, W - 12)[1]
    # 電池＋ → スイッチ → (22,11)
    wire([(eL, ey + 20), (eL - 14, ey + 20), (eL - 14, P(0, 6)[1]), (sx + 6, P(0, 6)[1]), (sx - 2, sy - 8)], "#e53935", 2.5)
    wire([(sx - 2, sy + 8), (sx + 6, yr), (bp[0], yr), bp], "#6d4c41", 2.5)
    wire([(eL, ey + BD * S - 20), (bm[0] + 4, ey + BD * S - 20), bm], "#212121", 2.5)
    a(f'<text x="{sx+30}" y="{yr-5}" font-size="10" fill="#6d4c41">スイッチ → (22,11)</text>')
    a(f'<circle cx="{bp[0]}" cy="{bp[1]}" r="5" fill="#fff" stroke="#6d4c41" stroke-width="3"/><circle cx="{bm[0]}" cy="{bm[1]}" r="5" fill="#fff" stroke="#212121" stroke-width="3"/>')

    # LED（銃口）：射手から見て左＝赤（図の上側）、右＝黄緑
    mx = L + T  # マーカー板の前の面
    ledR = P(L, W / 2 - 25)
    ledG = P(L, W / 2 + 25)
    px, py = P(L, W / 2 - 40)
    a(f'<rect x="{px}" y="{py}" width="{T*S}" height="{80*S}" fill="#f4e3c1" stroke="#8d6e3f"/>')
    a(f'<text x="{px+18}" y="{py+12}" font-size="11" fill="#8d6e3f">マーカー板 I</text>')
    for (lx, ly), c, name in ((ledR, COL["red"], "赤 LED"), (ledG, COL["grn"], "黄緑 LED")):
        a(f'<rect x="{lx-10}" y="{ly-10}" width="20" height="20" rx="3" fill="{c}" stroke="#333"/>')
        a(f'<path d="M{lx+10},{ly-10} a10,10 0 0 1 0,20" fill="{c}" stroke="#333"/>')
        a(f'<text x="{lx+26}" y="{ly+4}" font-size="12" font-weight="bold" fill="{c}">{name}</text>')
    a(f'<text x="{ledR[0]+26}" y="{(ledR[1]+ledG[1])/2+4}" font-size="11">間隔 50 →カメラへ</text>')

    def pad(xy, c, lab, dy=-8):
        hx, hy = hole(*xy)
        a(f'<circle cx="{hx}" cy="{hy}" r="5" fill="#fff" stroke="{c}" stroke-width="3"/>')
        a(f'<text x="{hx}" y="{hy+dy}" font-size="10" text-anchor="middle" font-weight="bold" fill="{c}">{lab}</text>')

    # LED の線
    for (xm, xp), led, yoff, c in (((16, 17), ledR, -4, COL["red"]), ((16, 17), ledG, 4, COL["grn"])):
        pass
    r_m, r_p = hole(16, 4), hole(17, 4)
    g_m, g_p = hole(16, 7), hole(17, 7)
    wire([r_p, (r_p[0], P(0, 8)[1] + 4), (ledR[0] - 40, P(0, 8)[1] + 4), (ledR[0] - 10, ledR[1] - 4)], COL["red"])
    wire([r_m, (r_m[0], P(0, 8)[1] - 4), (ledR[0] - 46, P(0, 8)[1] - 4), (ledR[0] - 10, ledR[1] + 4)], COL["blk"])
    yb = P(0, W - 8)[1]
    wire([g_p, (g_p[0], yb - 4), (ledG[0] - 40, yb - 4), (ledG[0] - 10, ledG[1] - 4)], COL["red"])
    wire([g_m, (g_m[0], yb + 4), (ledG[0] - 46, yb + 4), (ledG[0] - 10, ledG[1] + 4)], COL["blk"])
    pad((17, 4), COL["red"], "＋", -8); pad((16, 4), COL["blk"], "−", -8)
    pad((17, 7), COL["red"], "＋", 16); pad((16, 7), COL["blk"], "−", 16)

    # キャリブレーションボタン（左側面、後ろから 130）
    cx, cy = P(130, -T)
    a(f'<rect x="{cx-14}" y="{cy-22}" width="28" height="22" fill="{COL["btn"]}" stroke="#333"/><circle cx="{cx}" cy="{cy-11}" r="6" fill="#004d40"/>')
    a(f'<text x="{cx+20}" y="{cy-8}" font-size="12" font-weight="bold" fill="{COL["btn"]}">キャリブレーションボタン（左側面の外、後ろから 130）</text>')
    c_s, c_g = hole(7, 11), hole(8, 11)
    yy = P(0, W - 5)[1]
    wire([c_s, (c_s[0], yy), (cx - 3, yy), (cx - 3, cy)], COL["btn"])
    wire([c_g, (c_g[0], yy + 5), (cx + 3, yy + 5), (cx + 3, cy)], COL["btn"], dash="5 3")
    pad((7, 11), COL["btn"], "", 18); pad((8, 11), COL["btn"], "", 30)
    q = hole(7.5, 11); a(f'<text x="{q[0]}" y="{q[1]+20}" font-size="10" text-anchor="middle" font-weight="bold" fill="#00897b">キャリブ</text>')

    # 引き金（持ち手の中へ、A の穴 20〜28 × 30〜40）
    hx0, hy0 = P(20, 30)
    a(f'<rect x="{hx0}" y="{hy0}" width="{8*S}" height="{10*S}" fill="#fff" stroke="#c0392b" stroke-dasharray="3 2"/>')
    a(f'<text x="{hx0-60}" y="{P(0,W)[1]+34}" font-size="11" fill="#c0392b">点線の四角＝底の穴 → 持ち手の中 → 引き金へ</text>')
    t_s, t_g = hole(2, 11), hole(3, 11)
    hc = P(24, 35)
    wire([t_s, (t_s[0], hc[1] + 2), (hc[0], hc[1] + 2)], COL["btn"])
    wire([t_g, (t_g[0], hc[1] + 8), (hc[0] + 6, hc[1] + 8)], COL["btn"], dash="5 3")
    pad((2, 11), COL["btn"], "", 18); pad((3, 11), COL["btn"], "", 30)
    q = hole(2.5, 11); a(f'<text x="{q[0]}" y="{q[1]+20}" font-size="10" text-anchor="middle" font-weight="bold" fill="#00897b">引き金</text>')

    # 寸法の注記
    a(f'<text x="{bx+200}" y="{P(0,W)[1]+34}" font-size="11" fill="#2e7d32">基板 76×36：後ろの壁の内側から 30、右の壁の内側から 3</text>')
    a('</svg>')
    return "\n".join(o)


def side_view():
    s = 3.2
    ox, oy = 70, 70
    def Q(mx, my):  # my は銃身の上の辺から下向き
        return ox + mx * s, oy + my * s
    o = []
    a = o.append
    a('<svg viewBox="0 0 1000 520" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">')
    a('<text x="10" y="22" font-size="15" font-weight="bold">図2：左から見た図（左側面 B の外側）　左＝後ろ、右＝銃口</text>')
    x0, y0 = Q(0, 0)
    a(f'<rect x="{x0}" y="{y0}" width="{L*s}" height="{H*s}" fill="#f3e3c3" stroke="#8d6e3f" stroke-width="2"/>')
    gx, gy = Q(15, H)
    a(f'<rect x="{gx}" y="{gy}" width="{45*s}" height="{110*s}" fill="#f3e3c3" stroke="#8d6e3f" stroke-width="2"/>')
    a(f'<text x="{gx+45*s/2}" y="{gy+60*s}" font-size="12" text-anchor="middle" fill="#8d6e3f">持ち手</text>')
    a(f'<text x="{gx+45*s/2}" y="{gy+60*s+16}" font-size="11" text-anchor="middle" fill="#8d6e3f">30×45×110</text>')
    # USB 切り欠き
    ux, uy = Q(31, H - 12)
    a(f'<rect x="{ux}" y="{uy}" width="{20*s}" height="{12*s}" fill="#fff" stroke="#c0392b" stroke-width="1.5"/>')
    a(f'<text x="{ux+10*s}" y="{uy+8*s}" font-size="11" text-anchor="middle" fill="#c0392b">USB</text>')
    a(f'<text x="{ux}" y="{y0-8}" font-size="11" fill="#c0392b">後ろから 31〜51、高さ 12</text>')
    # キャリブレーション
    cx, cy = Q(130, H - 15)
    a(f'<rect x="{cx-15}" y="{cy-15}" width="30" height="30" fill="{COL["btn"]}" stroke="#333"/><circle cx="{cx}" cy="{cy}" r="8" fill="#004d40"/>')
    a(f'<text x="{cx}" y="{y0-8}" font-size="11" text-anchor="middle" fill="{COL["btn"]}" font-weight="bold">キャリブレーション：後ろから 130、下から 15</text>')
    # 引き金（持ち手の前の面、上から 20）
    tx, ty = Q(60, H + 20)
    a(f'<rect x="{tx}" y="{ty-15}" width="22" height="30" fill="{COL["btn"]}" stroke="#333"/><rect x="{tx+22}" y="{ty-8}" width="8" height="16" fill="#004d40"/>')
    a(f'<text x="{tx+40}" y="{ty+5}" font-size="12" fill="{COL["btn"]}" font-weight="bold">引き金：持ち手の前の面、上から 20（人差し指）</text>')
    # マーカー板と LED
    px, py = Q(L, H / 2 - 20)
    a(f'<rect x="{px}" y="{py}" width="{T*s+2}" height="{40*s}" fill="#f4e3c1" stroke="#8d6e3f"/>')
    lx, ly = Q(L + T, H / 2)
    a(f'<rect x="{lx}" y="{ly-9}" width="16" height="18" fill="{COL["red"]}" stroke="#333"/><path d="M{lx+16},{ly-9} a9,9 0 0 1 0,18" fill="{COL["red"]}" stroke="#333"/>')
    a(f'<text x="{lx+34}" y="{ly-6}" font-size="12" font-weight="bold">LED（前向き）</text>')
    a(f'<text x="{lx+34}" y="{ly+10}" font-size="11">赤と黄緑が奥と手前に重なる</text>')
    a(f'<text x="{lx+34}" y="{ly+26}" font-size="11">高さ＝銃身の真ん中</text>')
    a(f'<text x="{lx+34}" y="{ly+46}" font-size="12" fill="#2c7be5">→ 画面・カメラ</text>')
    # スライドスイッチ（後ろの壁）・電池ボックス（中・点線）
    rx, ry = Q(0, H - 15)
    a(f'<rect x="{rx-14}" y="{ry-10}" width="14" height="20" fill="#90a4ae" stroke="#333"/><rect x="{rx-20}" y="{ry-4}" width="6" height="8" fill="#37474f"/>')
    a(f'<text x="{rx-16}" y="{ry+26}" font-size="11" fill="#6d4c41" font-weight="bold" text-anchor="middle">電源スイッチ</text>')
    kx, ky = Q(118, H - 17)
    a(f'<rect x="{kx}" y="{ky}" width="{58*s}" height="{16*s}" fill="none" stroke="#455a64" stroke-dasharray="6 3"/>')
    a(f'<text x="{kx+6}" y="{ky+10*s}" font-size="11" fill="#455a64">中の電池ボックス</text>')
    # 基板（内側・点線）
    bx, by = Q(B_REAR, H - 18)
    a(f'<rect x="{bx}" y="{by}" width="{BOARD_L*s}" height="{15*s}" fill="none" stroke="#2e7d32" stroke-dasharray="6 3"/>')
    a(f'<text x="{bx+28*s}" y="{by+9*s}" font-size="11" fill="#2e7d32">中の基板（底に貼る）</text>')
    a('</svg>')
    return "\n".join(o)


TABLE = """<table>
<tr><th>つなぐもの</th><th>場所</th><th>基板の穴</th><th>線</th></tr>
<tr><td><b style="color:#e53935">赤 LED</b></td><td>銃口のマーカー板。射手から見て<b>左</b>の丸の中心</td><td>＋ (17,4)、− (16,4)</td><td>約 20cm。＋＝赤い線 → 長い足</td></tr>
<tr><td><b style="color:#7cb342">黄緑 LED</b></td><td>同じく<b>右</b>の丸の中心（赤から 50）</td><td>＋ (17,7)、− (16,7)</td><td>約 20cm。＋＝赤い線 → 長い足</td></tr>
<tr><td><b style="color:#00897b">引き金ボタン</b></td><td>持ち手の前の面、上から 20</td><td>(2,11)・(3,11)</td><td>約 15cm。銃身の底の穴 → 持ち手の中を通す</td></tr>
<tr><td><b style="color:#00897b">キャリブレーションボタン</b></td><td>左側面の外、後ろから 130・下から 15</td><td>(7,11)・(8,11)</td><td>約 12cm</td></tr>
<tr><td><b style="color:#6d4c41">電池ボックス（単3×3）</b></td><td>銃身の前の方、<b>右の壁に寄せて</b>底に貼る（左の壁のキャリブレーションの穴をふさがない）（後ろから 約 118〜176）</td><td>＋ (22,11)（スイッチ経由）、− (23,11)</td><td>赤（＋）→ スイッチの真ん中の足。黒（−）→ (23,11)</td></tr>
<tr><td><b style="color:#6d4c41">スライドスイッチ</b></td><td>後ろの壁（E）の外、左右の真ん中・下から 15</td><td>端の足 → (22,11)</td><td>約 15cm</td></tr>
<tr><td>USB ケーブル</td><td>XIAO の USB-C → 左側面の切り欠き</td><td>—</td><td>書き込み・PC からの給電（電池と同時でもよい）</td></tr>
</table>"""

WTABLE = "".join(f'<tr><td><b style="color:{NET_COL[n]}">{w}</b></td><td>({p[0]},{p[1]})</td><td>({q[0]},{q[1]})</td><td>{m}</td></tr>' for w, p, q, n, m in WIRES)

html = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>試作の銃 全体配置図</title><style>
body{{font-family:-apple-system,"Hiragino Sans",sans-serif;margin:0;padding:24px 16px;background:#fafafa;color:#222}}
main{{max-width:1040px;margin:auto}} h1{{font-size:22px}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px;margin:12px 0}}
table{{border-collapse:collapse;width:100%;font-size:13px}} td,th{{border:1px solid #ccc;padding:5px 8px;text-align:left}} th{{background:#eef3fb}}
.note{{font-size:13px;color:#555}}
</style></head><body><main>
<h1>試作の銃 全体配置図（基板・LED・ボタン）</h1>
<p class="note">段ボール銃（<code>docs/cardboard/</code>）に試作基板（<code>docs/proto_board.md</code>）を載せたときの位置関係。単位 mm、段ボールの厚さ 3 で計算。
図は <code>tools/make_overview.py</code> で作成。基板の穴の座標 (x,y) は <b>表から見た座標</b>（左上が (1,1)）。</p>
<section>{top_view()}
<p class="note">・赤い線＝LED の＋、黒い線＝LED の−、緑の線＝ボタン（実線＝信号、点線＝GND）。線の通り道は目安。<br>
・<b>左右は射手（後ろ）から見た向き</b>。カメラ（画面）側から見ると、赤が右・黄緑が左に見える。<br>
・ボタンと LED の線は、基板の<b>表から穴に挿し、裏ではんだ付け</b>する（上へ出す）。</p></section>
<section>{side_view()}</section>
<section>{board_view()}
<table><tr><th>線</th><th>から</th><th>まで</th><th>意味</th></tr>{WTABLE}</table></section>
<section><b>つなぐ先の一覧</b>{TABLE}</section>
</main></body></html>"""

with open(OUT, "w") as f:
    f.write(html)
print("written", os.path.abspath(OUT))
