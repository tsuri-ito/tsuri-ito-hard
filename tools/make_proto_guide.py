#!/usr/bin/env python3
"""Generate the illustrated soldering guide for the prototype board (docs/proto_board_guide.html).
Layout data = docs/proto_board.md (28 x 12 holes). usage: python3 tools/make_proto_guide.py
"""
import os

COLS, ROWS = 28, 12
P = 24                     # px per hole pitch
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "proto_board_guide.html")

# ---- parts (front side coordinates) ----
PARTS = [
    # key, label, holes, kind, color
    ("X1", "ソケット 1×7（XIAO 左列）", [(2, y) for y in range(2, 9)], "socket", "#222"),
    ("X2", "ソケット 1×7（XIAO 右列）", [(8, y) for y in range(2, 9)], "socket", "#222"),
    ("G1", "ソケット 1×8（GY-521）", [(x, 2) for x in range(21, 29)], "socket", "#222"),
    ("Q1", "PN2222（E B C）", [(12, 5), (13, 5), (14, 5)], "tr", "#333"),
    ("R1", "1kΩ 茶黒赤", [(10, 2), (10, 6)], "res", "#d8b77a"),
    ("R2", "10kΩ 茶黒橙", [(13, 7), (13, 11)], "res", "#d8b77a"),
    ("R3", "220Ω 赤赤茶", [(19, 5), (19, 9)], "res", "#d8b77a"),
    ("R4", "220Ω 赤赤茶", [(20, 5), (20, 9)], "res", "#d8b77a"),
    ("L1", "赤 LED への線（−左 ＋右）→ 銃口", [(16, 4), (17, 4)], "pad", "#e53935"),
    ("L2", "緑 LED への線（−左 ＋右）→ 銃口", [(16, 7), (17, 7)], "pad", "#43a047"),
    ("T", "トリガーの線（信号・GND）→ 引き金", [(2, 11), (3, 11)], "pad", "#00897b"),
    ("C", "キャリブレーションの線（信号・GND）→ 左側面", [(7, 11), (8, 11)], "pad", "#00897b"),
    ("D1", "ショットキーダイオード 1N5819（帯＝上の (22,5)）", [(22, 5), (22, 9)], "diode", "#222"),
    ("B", "電池の線（＋ ← スイッチ ← 電池＋、− ← 電池−）", [(22, 11), (23, 11)], "pad", "#6d4c41"),
]
PIN_LABEL = {(2, 2): "D0", (2, 3): "D1", (2, 4): "D2", (2, 5): "D3", (2, 6): "D4", (2, 7): "D5", (2, 8): "D6",
             (8, 2): "5V", (8, 3): "GND", (8, 4): "3V3", (8, 5): "D10", (8, 6): "D9", (8, 7): "D8", (8, 8): "D7",
             (21, 2): "VCC", (22, 2): "GND", (23, 2): "SCL", (24, 2): "SDA", (25, 2): "XDA", (26, 2): "XCL",
             (27, 2): "AD0", (28, 2): "INT", (12, 5): "E", (13, 5): "B", (14, 5): "C",
             (2, 11): "信号", (3, 11): "GND", (7, 11): "信号", (8, 11): "GND", (22, 11): "電池＋", (23, 11): "電池−"}

NET_COL = {"5V": "#e53935", "3V3": "#fb8c00", "GND": "#212121", "sig": "#1e88e5", "led": "#8e24aa", "btn": "#00897b", "bat": "#6d4c41"}
# ---- wires (W#, from, to, net, meaning) ----
WIRES = [
    ("W1", (8, 2), (19, 5), "5V", "XIAO 5V → R3"),
    ("W2", (19, 5), (20, 5), "5V", "R3 → R4（隣どうし）"),
    ("W3", (8, 4), (21, 2), "3V3", "XIAO 3V3 → GY-521 VCC"),
    ("W4", (8, 3), (22, 2), "GND", "XIAO GND → GY-521 GND"),
    ("W5", (8, 3), (12, 5), "GND", "XIAO GND → Q1 E"),
    ("W6", (12, 5), (13, 11), "GND", "Q1 E → R2 下"),
    ("W7", (13, 11), (8, 11), "GND", "R2 下 → キャリブレーション GND"),
    ("W8", (8, 11), (3, 11), "GND", "キャリブレーション GND → トリガー GND"),
    ("W9", (2, 6), (24, 2), "sig", "XIAO D4 → GY-521 SDA"),
    ("W10", (2, 7), (23, 2), "sig", "XIAO D5 → GY-521 SCL"),
    ("W11", (2, 3), (10, 2), "led", "XIAO D1 → R1 上"),
    ("W12", (10, 6), (13, 5), "led", "R1 下 → Q1 B"),
    ("W13", (13, 7), (13, 5), "led", "R2 上 → Q1 B（2つ隣）"),
    ("W14", (14, 5), (16, 4), "led", "Q1 C → 赤 LED −"),
    ("W15", (16, 4), (16, 7), "led", "赤 LED − → 緑 LED −"),
    ("W16", (19, 9), (17, 4), "led", "R3 下 → 赤 LED ＋"),
    ("W17", (20, 9), (17, 7), "led", "R4 下 → 緑 LED ＋"),
    ("W18", (2, 4), (2, 11), "btn", "XIAO D2 → トリガー信号"),
    ("W19", (2, 5), (7, 11), "btn", "XIAO D3 → キャリブレーション信号"),
    ("W20", (22, 5), (20, 5), "5V", "D1 帯の側 → R4 上（5V）"),
    ("W21", (22, 9), (22, 11), "bat", "D1 帯のない側 → 電池＋の穴"),
    ("W22", (23, 11), (13, 11), "GND", "電池−の穴 → R2 下（GND）"),
]
STEPS = [
    ("配線1：電源（5V・3V3）", ["W1", "W2", "W3"]),
    ("配線2：GND", ["W4", "W5", "W6", "W7", "W8"]),
    ("配線3：GY-521 の通信線（I2C）", ["W9", "W10"]),
    ("配線4：LED 回路", ["W11", "W12", "W13", "W14", "W15", "W16", "W17"]),
    ("配線5：ボタン", ["W18", "W19"]),
    ("配線6：電池（ダイオード経由で 5V へ）", ["W20", "W21", "W22"]),
]


def hx(x, back):            # hole x -> px (back side is mirrored left-right)
    c = (COLS + 1 - x) if back else x
    return 30 + (c - 1) * P


def hy(y):
    return 50 + (y - 1) * P


def board(back, highlight=(), done=(), show_parts=True, title=""):
    w, h = 30 * 2 + (COLS - 1) * P, 50 + (ROWS - 1) * P + 50
    e = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">']
    e.append(f'<rect x="8" y="28" width="{w - 16}" height="{(ROWS - 1) * P + 44}" rx="6" fill="{"#c9a46b" if back else "#e8cf9a"}" stroke="#8a6d3b"/>')
    e.append(f'<text x="12" y="20" font-size="14" font-weight="bold">{title}</text>')
    for x in range(1, COLS + 1):
        e.append(f'<text x="{hx(x, back)}" y="44" font-size="8" text-anchor="middle" fill="#6b5326">{x}</text>')
    for y in range(1, ROWS + 1):
        e.append(f'<text x="18" y="{hy(y) + 3}" font-size="8" text-anchor="middle" fill="#6b5326">{y}</text>')
        for x in range(1, COLS + 1):
            e.append(f'<circle cx="{hx(x, back)}" cy="{hy(y)}" r="{4.2 if back else 2.6}" fill="{"#d9a441" if back else "#fff"}" stroke="#8a6d3b" stroke-width="0.6"/>')
    if show_parts:
        for key, label, holes, kind, col in PARTS:
            xs = [hx(x, back) for x, _ in holes]; ys = [hy(y) for _, y in holes]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            op = 0.25 if back else 1.0
            if kind == "socket":
                e.append(f'<rect x="{x0 - 8}" y="{y0 - 8}" width="{x1 - x0 + 16}" height="{y1 - y0 + 16}" rx="2" fill="{col}" opacity="{op * 0.85}"/>')
            elif kind == "res":
                e.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#777" stroke-width="2" opacity="{op}"/>')
                e.append(f'<rect x="{x0 - 6}" y="{y0 + 14}" width="12" height="{y1 - y0 - 28}" rx="4" fill="{col}" stroke="#7a5c2e" opacity="{op}"/>')
            elif kind == "diode":
                e.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#777" stroke-width="2" opacity="{op}"/>')
                e.append(f'<rect x="{x0 - 7}" y="{y0 + 14}" width="14" height="{y1 - y0 - 28}" rx="3" fill="{col}" stroke="#000" opacity="{op}"/>')
                e.append(f'<rect x="{x0 - 7}" y="{y0 + 16}" width="14" height="5" fill="#ddd" opacity="{op}"/>')
            elif kind == "tr":
                e.append(f'<path d="M{x0 - 8},{y0 + 6} L{x1 + 8},{y0 + 6} L{x1 + 8},{y0 - 4} Q{(x0 + x1) / 2},{y0 - 18} {x0 - 8},{y0 - 4} Z" fill="{col}" opacity="{op}"/>')
            elif kind == "led":
                e.append(f'<circle cx="{(x0 + x1) / 2}" cy="{y0}" r="13" fill="{col}" opacity="{op * 0.8}" stroke="#333"/>')
            elif kind == "pad":
                e.append(f'<rect x="{x0 - 9}" y="{y0 - 9}" width="{x1 - x0 + 18}" height="18" rx="4" fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="3 2" opacity="{max(op, 0.6)}"/>')
            elif kind == "sw":
                e.append(f'<rect x="{x0 - 6}" y="{y0 - 6}" width="{x1 - x0 + 12}" height="{y1 - y0 + 12}" rx="3" fill="#bbb" stroke="#333" opacity="{op}"/>')
                e.append(f'<circle cx="{(x0 + x1) / 2}" cy="{(y0 + y1) / 2}" r="10" fill="{col}" opacity="{op}"/>')
            if not back:
                lx = (x0 + x1) / 2
                ly = (y1 + 22) if kind in ("socket", "sw", "pad") and y1 > hy(9) else (y0 - 14 if kind not in ("res", "diode") else (y0 + y1) / 2 + 4)
                if kind in ("res", "diode"):
                    lx = x0 + 16
                e.append(f'<text x="{lx}" y="{ly}" font-size="10" font-weight="bold" text-anchor="{"start" if kind in ("res", "diode") else "middle"}" fill="#111">{key}</text>')
            for (x, y) in holes:
                if back:
                    e.append(f'<circle cx="{hx(x, back)}" cy="{hy(y)}" r="5" fill="#bfc5cc" stroke="#666"/>')
    for (x, y), lab in PIN_LABEL.items():
        if y == 11:
            e.append(f'<text x="{hx(x, back)}" y="{hy(y) - 11}" font-size="7.5" text-anchor="middle" fill="#00695c">{lab}</text>')
            continue
        e.append(f'<text x="{hx(x, back)}" y="{hy(y) + (12 if (x, y)[1] == 2 and x > 20 else -7) + (0 if x <= 20 else 0)}" font-size="7.5" text-anchor="middle" fill="{"#fff" if (not back and x in (2, 8)) else "#000"}">{lab}</text>' if not (not back and x in (2, 8)) else
                 f'<text x="{hx(x, back) + (-15 if x == 2 else 15)}" y="{hy(y) + 3}" font-size="8" text-anchor="middle" fill="#000">{lab}</text>')
    for wid, a, b, net, _ in WIRES:
        if back and (wid in highlight or wid in done):
            col = NET_COL[net]
            op = 1.0 if wid in highlight else 0.3
            ax, ay, bx, by = hx(a[0], True), hy(a[1]), hx(b[0], True), hy(b[1])
            # route as an L (horizontal then vertical) so wires stay on the grid
            mx = bx
            e.append(f'<polyline points="{ax},{ay} {mx},{ay} {bx},{by}" fill="none" stroke="{col}" stroke-width="{3.2 if wid in highlight else 2}" stroke-linejoin="round" opacity="{op}"/>')
            for px, py in ((ax, ay), (bx, by)):
                e.append(f'<circle cx="{px}" cy="{py}" r="5.5" fill="#d0d4d9" stroke="{col}" stroke-width="2" opacity="{op}"/>')
            if wid in highlight:
                e.append(f'<text x="{(ax + mx) / 2}" y="{ay - 5}" font-size="10" font-weight="bold" text-anchor="middle" fill="{col}">{wid}</text>')
    if back:
        e.append(f'<text x="{w - 12}" y="20" font-size="11" text-anchor="end" fill="#a33">裏から見た図（左右が反転しています）</text>')
    e.append("</svg>")
    return "".join(e)


def technique_svg():
    return '''<svg viewBox="0 0 760 250" width="100%" style="max-width:760px" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">
<text x="10" y="18" font-size="13" font-weight="bold">A. 部品の足を曲げてつなぐ（近い穴どうし）</text>
<g transform="translate(20,30)">
 <rect x="0" y="0" width="220" height="70" fill="#c9a46b" rx="4"/>
 <circle cx="40" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/><circle cx="90" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/><circle cx="140" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/>
 <path d="M40,35 L140,35" stroke="#9aa0a6" stroke-width="4" stroke-linecap="round"/>
 <circle cx="40" cy="35" r="7" fill="#c0c6cc" stroke="#555"/><circle cx="140" cy="35" r="7" fill="#c0c6cc" stroke="#555"/>
 <text x="110" y="64" font-size="11" text-anchor="middle">足を裏で倒して、次の穴まで伸ばしてはんだ付け</text>
</g>
<text x="270" y="18" font-size="13" font-weight="bold">B. はんだブリッジ（すぐ隣の穴）</text>
<g transform="translate(280,30)">
 <rect x="0" y="0" width="200" height="70" fill="#c9a46b" rx="4"/>
 <circle cx="70" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/><circle cx="110" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/>
 <rect x="62" y="27" width="56" height="16" rx="8" fill="#c0c6cc" stroke="#555"/>
 <text x="100" y="64" font-size="11" text-anchor="middle">はんだを多めに盛って橋をかける</text>
</g>
<text x="510" y="18" font-size="13" font-weight="bold">C. 被覆線でつなぐ（離れた穴）</text>
<g transform="translate(510,30)">
 <rect x="0" y="0" width="240" height="70" fill="#c9a46b" rx="4"/>
 <circle cx="30" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/><circle cx="210" cy="35" r="9" fill="#d9a441" stroke="#8a6d3b"/>
 <path d="M30,35 C80,0 160,0 210,35" fill="none" stroke="#1e88e5" stroke-width="5"/>
 <circle cx="30" cy="35" r="7" fill="#c0c6cc" stroke="#555"/><circle cx="210" cy="35" r="7" fill="#c0c6cc" stroke="#555"/>
 <text x="120" y="64" font-size="11" text-anchor="middle">両端の被覆を 3mm むき、穴の横のはんだに付ける</text>
</g>
<text x="10" y="135" font-size="13" font-weight="bold">C のやり方（いちばんよく使う）</text>
<g font-size="12">
 <text x="20" y="158">1. 線を必要な長さ＋少し余裕で切る（ピンと張らず、軽くたるむくらい）</text>
 <text x="20" y="178">2. 両端の被覆を 2〜3mm むき、むいた先にはんだを少し付けておく（予備はんだ）</text>
 <text x="20" y="198">3. つなぎたい穴の足（または穴）のはんだを、こてで溶かしながら線の先を当てる</text>
 <text x="20" y="218">4. こてを離して 2〜3 秒動かさない。引っ張って取れなければ OK</text>
 <text x="20" y="238">5. 線は基板の上を這わせる。交差しても被覆があるのでショートしない</text>
</g>
</svg>'''


def button_svg():
    return '''<svg viewBox="0 0 760 170" width="100%" style="max-width:760px" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">
<text x="10" y="18" font-size="13" font-weight="bold">タクトスイッチ（裏から見た図）：対角の足に線を付ける</text>
<g transform="translate(40,35)">
 <rect x="0" y="0" width="90" height="90" rx="6" fill="#bbb" stroke="#333"/><circle cx="45" cy="45" r="22" fill="#555"/>
 <rect x="-14" y="8" width="16" height="8" fill="#999"/><rect x="88" y="8" width="16" height="8" fill="#999"/>
 <rect x="-14" y="74" width="16" height="8" fill="#999"/><rect x="88" y="74" width="16" height="8" fill="#999"/>
 <circle cx="-10" cy="12" r="6" fill="#c0c6cc" stroke="#00897b" stroke-width="3"/><circle cx="100" cy="78" r="6" fill="#c0c6cc" stroke="#00897b" stroke-width="3"/>
 <path d="M-10,12 C-60,0 -70,40 -40,60" fill="none" stroke="#00897b" stroke-width="4"/>
 <path d="M100,78 C150,90 160,120 120,130" fill="none" stroke="#212121" stroke-width="4"/>
</g>
<g font-size="12"><text x="230" y="55">・4本の足のうち、<tspan font-weight="bold">対角（斜め向かい）の2本</tspan>を使う</text>
<text x="230" y="78">・どちらの線を「信号」「GND」にしてもよい</text>
<text x="230" y="101">・押すと2本がつながる → XIAO が「押された」と判定（INPUT_PULLUP）</text>
<text x="230" y="124">・付けたら、テスターで「押したときだけ鳴る」を確認</text></g>
</svg>'''


def led_svg():
    return """<svg viewBox="0 0 760 560" width="100%" style="max-width:760px" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">
<defs><marker id="la" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#2c7be5"/></marker></defs>
<text x="10" y="20" font-size="13" font-weight="bold">図1：全体の流れ（横から見た図）</text>
<g transform="translate(20,40)">
 <rect x="0" y="90" width="520" height="8" fill="#c8a165" stroke="#333"/><text x="10" y="116" font-size="11">銃身の底（A）</text>
 <rect x="520" y="0" width="8" height="98" fill="#c8a165" stroke="#333"/><text x="440" y="-6" font-size="11">前の壁 D</text>
 <rect x="528" y="-10" width="8" height="118" fill="#f4e3c1" stroke="#333"/><text x="545" y="-6" font-size="11">マーカー板 I</text>
 <rect x="60" y="78" width="140" height="10" fill="#2e7d32" stroke="#333"/><text x="80" y="72" font-size="11">基板</text>
 <text x="170" y="68" font-size="10" fill="#c62828">(17,4)＋</text>
 <path d="M175,78 C260,40 380,52 515,52" fill="none" stroke="#e53935" stroke-width="3"/>
 <path d="M160,78 C260,60 380,64 515,60" fill="none" stroke="#212121" stroke-width="3"/>
 <rect x="470" y="46" width="30" height="18" fill="#ffd54f" fill-opacity=".7" stroke="#333"/><text x="440" y="86" font-size="10">チューブ</text>
 <path d="M500,52 L520,52 M500,60 L520,60" stroke="#999" stroke-width="2"/>
 <rect x="520" y="46" width="22" height="20" rx="2" fill="#ef9a9a" stroke="#333"/>
 <path d="M542,46 a10,10 0 0 1 0,20" fill="#e53935" stroke="#333"/>
 <text x="560" y="62" font-size="12" font-weight="bold">→ 画面・カメラへ</text>
 <text x="250" y="30" font-size="11" fill="#c62828">赤い線（＋）約20cm</text>
 <text x="250" y="88" font-size="11">黒い線（−）</text>
</g>

<text x="10" y="200" font-size="13" font-weight="bold">図2：LED の足に線を付ける（拡大）</text>
<g transform="translate(150,225)">
 <path d="M0,20 L60,20 a20,20 0 0 1 0,40 L0,60 Z" fill="#ef9a9a" stroke="#333"/><rect x="-6" y="14" width="8" height="52" fill="#ef9a9a" stroke="#333"/>
 <text x="-20" y="10" font-size="10">ふち（平らな側が−）</text>
 <line x1="-6" y1="30" x2="-120" y2="30" stroke="#999" stroke-width="3"/><text x="-120" y="22" font-size="11" font-weight="bold">長い足 ＋</text>
 <line x1="-6" y1="52" x2="-90" y2="52" stroke="#999" stroke-width="3"/><text x="-90" y="74" font-size="11" font-weight="bold">短い足 −</text>
</g>
<g transform="translate(0,0)">
 <text x="300" y="240" font-size="12">① 足を 8mm ほどに切る（長い足は少し長めに）</text>
 <text x="300" y="262" font-size="12">② 線の被覆を 5mm むき、<tspan font-weight="bold">足に平行に添える</tspan></text>
 <text x="300" y="284" font-size="12">③ <tspan font-weight="bold">熱収縮チューブ（15mm）を先に線へ通す</tspan></text>
 <text x="300" y="306" font-size="12">④ こてを 2〜3 秒当てて、はんだで付ける</text>
</g>
<g transform="translate(420,340)">
 <line x1="0" y1="20" x2="70" y2="20" stroke="#999" stroke-width="3"/>
 <line x1="30" y1="25" x2="140" y2="25" stroke="#e53935" stroke-width="4"/>
 <ellipse cx="50" cy="22" rx="22" ry="8" fill="#cfd8dc" stroke="#777"/><text x="20" y="50" font-size="10">はんだ</text>
 <rect x="150" y="16" width="50" height="16" fill="#ffd54f" fill-opacity=".7" stroke="#333"/>
 <path d="M140,24 L150,24" stroke="#2c7be5" stroke-width="2" marker-end="url(#la)"/>
 <text x="210" y="28" font-size="11">⑤ 冷めたらチューブを</text><text x="210" y="44" font-size="11">　 つなぎ目までずらす</text>
 <text x="-2" y="10" font-size="10">足</text><text x="110" y="14" font-size="10" fill="#c62828">線</text>
</g>

<text x="10" y="430" font-size="13" font-weight="bold">図3：つなぐ先（2個とも同じ）</text>
<g font-size="12" transform="translate(30,450)">
 <rect x="0" y="0" width="690" height="90" fill="#fafafa" stroke="#ccc"/>
 <text x="12" y="24">赤 LED：長い足 ＋ ← 赤い線 ← 基板 <tspan font-weight="bold">(17,4)</tspan>　／　短い足 − ← 黒い線 ← 基板 <tspan font-weight="bold">(16,4)</tspan></text>
 <text x="12" y="48">緑 LED：長い足 ＋ ← 赤い線 ← 基板 <tspan font-weight="bold">(17,7)</tspan>　／　短い足 − ← 黒い線 ← 基板 <tspan font-weight="bold">(16,7)</tspan></text>
 <text x="12" y="72" fill="#c0392b">・2本の足のチューブどうしが重なっても OK。むき出しの金属どうしが触れなければよい</text>
</g>
</svg>"""


def battery_svg():
    return """<svg viewBox="0 0 760 250" width="100%" style="max-width:760px" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">
<text x="10" y="20" font-size="13" font-weight="bold">電池 → スイッチ → 基板（ダイオード）→ XIAO 5V</text>
<g transform="translate(20,50)">
 <rect x="0" y="0" width="150" height="80" rx="6" fill="#455a64" stroke="#222"/>
 <rect x="10" y="10" width="130" height="18" rx="9" fill="#cfd8dc"/><rect x="10" y="31" width="130" height="18" rx="9" fill="#cfd8dc"/><rect x="10" y="52" width="130" height="18" rx="9" fill="#cfd8dc"/>
 <text x="75" y="100" font-size="12" text-anchor="middle">電池ボックス（単3×3）</text>
 <path d="M150,22 C200,22 210,40 250,40" fill="none" stroke="#e53935" stroke-width="4"/><text x="170" y="16" font-size="11" fill="#e53935">赤（＋）</text>
 <path d="M150,62 C260,62 330,160 520,160" fill="none" stroke="#212121" stroke-width="4"/><text x="170" y="80" font-size="11">黒（−）</text>
 <rect x="250" y="28" width="70" height="26" rx="3" fill="#90a4ae" stroke="#333"/><rect x="262" y="16" width="16" height="14" fill="#37474f"/>
 <line x1="260" y1="54" x2="260" y2="70" stroke="#999" stroke-width="3"/><line x1="285" y1="54" x2="285" y2="70" stroke="#999" stroke-width="3"/><line x1="310" y1="54" x2="310" y2="70" stroke="#999" stroke-width="3"/>
 <circle cx="285" cy="70" r="4" fill="#e53935"/><circle cx="310" cy="70" r="4" fill="#e53935"/>
 <path d="M250,40 C240,40 240,80 285,74" fill="none" stroke="#e53935" stroke-width="4"/>
 <text x="285" y="-2" font-size="12" text-anchor="middle" font-weight="bold">スライドスイッチ</text>
 <text x="235" y="96" font-size="10">真ん中の足 ← 電池＋</text>
 <path d="M310,74 C380,90 420,120 520,120" fill="none" stroke="#e53935" stroke-width="4"/><text x="330" y="112" font-size="10">端の足 → 基板へ</text>
 <rect x="520" y="95" width="210" height="85" rx="6" fill="#e8cf9a" stroke="#8a6d3b"/>
 <circle cx="540" cy="120" r="6" fill="#fff" stroke="#6d4c41" stroke-width="3"/><text x="552" y="124" font-size="11">(22,11) 電池＋</text>
 <circle cx="540" cy="160" r="6" fill="#fff" stroke="#6d4c41" stroke-width="3"/><text x="552" y="164" font-size="11">(23,11) 電池− → GND</text>
 <rect x="640" y="104" width="60" height="16" rx="3" fill="#444"/><rect x="644" y="104" width="7" height="16" fill="#ddd"/>
 <text x="670" y="138" font-size="10" text-anchor="middle">D1：帯が (22,5)</text>
 <text x="670" y="152" font-size="10" text-anchor="middle">→ 5V（R4 の上）</text>
</g>
</svg>"""


def wire_table(ids):
    rows = "".join(f'<tr><td><b style="color:{NET_COL[n]}">{w}</b></td><td>({a[0]},{a[1]})</td><td>({b[0]},{b[1]})</td><td>{m}</td><td>{"B（隣）" if abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 else ("A または C" if abs(a[0] - b[0]) + abs(a[1] - b[1]) <= 3 else "C")}</td></tr>'
                   for w, a, b, n, m in WIRES if w in ids)
    return f'<table><tr><th>線</th><th>から（表の座標）</th><th>まで</th><th>意味</th><th>つなぎ方</th></tr>{rows}</table>'


parts_rows = "".join(f"<tr><td><b>{k}</b></td><td>{l}</td><td>{', '.join(f'({x},{y})' for x, y in h)}</td></tr>" for k, l, h, _, _ in PARTS)
steps_html = ""
done = []
for title, ids in STEPS:
    steps_html += f'<h3>{title}</h3><section>{board(True, highlight=ids, done=done, title=title + "（裏から見た図）")}{wire_table(ids)}</section>'
    done += ids

html = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>試作基板 はんだ付けガイド</title><style>
body{{font-family:-apple-system,"Hiragino Sans",sans-serif;margin:0;padding:24px 16px;background:#fafafa;color:#222}}
main{{max-width:820px;margin:auto}} h1{{font-size:22px}} h2{{font-size:17px;margin-top:36px;border-left:5px solid #2c7be5;padding-left:8px}} h3{{font-size:15px;margin:22px 0 6px}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px;margin:10px 0}}
table{{border-collapse:collapse;width:100%;font-size:13px;margin-top:8px}} td,th{{border:1px solid #ccc;padding:4px 7px;text-align:left}} th{{background:#eef3fb}}
.warn{{background:#fff4e5;border-color:#f0b35a}} .note{{font-size:13px;color:#555}} li{{margin:4px 0}}
</style></head><body><main>
<h1>試作基板 はんだ付けガイド</h1>
<p class="note">基板：76×36mm（穴 28×12）。座標 (x,y) は <b>表（部品を挿す面）から見て</b>、左上が (1,1)。配置と配線の元データは <code>docs/proto_board.md</code>、図は <code>tools/make_proto_guide.py</code> で自動生成。</p>

<h2>0. はじめに：大事なこと</h2>
<section class="warn"><ul>
<li><b>裏から見ると左右が反転する。</b> 表の x＝1 は、裏返すと右端になる。配線の図は「裏から見た図」で描いてあるので、基板を裏返してそのまま見比べる。</li>
<li>穴の横の数字（x）と縦の数字（y）を<b>油性ペンで基板の端に書いておく</b>と、間違えにくい（5 と 10 ごとに印を付けるだけでもよい）。</li>
<li>はんだごては高温（300℃以上）。こて台に置き、コードを引っかけない。換気する。</li>
<li>USB は<b>全部終わって、8章の確認をするまで挿さない</b>。</li>
</ul></section>

<h2>1. 部品を置いた完成図（表から見た図）</h2>
<section>{board(False, title="表から見た図（部品面）")}
<table><tr><th>記号</th><th>部品</th><th>挿す穴 (x,y)</th></tr>{parts_rows}</table>
<p class="note">・XIAO は X1・X2 に、<b>USB 端子を上（y＝1 の外側）</b>に向けて挿す。GY-521 は G1 に、本体が基板の上の外側へはみ出す向きで挿す。<br>
・PN2222 は<b>平らな面を下（y が大きい側）</b>に向ける。LED は<b>基板に載せず</b>、L1・L2 の穴に線を付けて銃口へ出す（6-1章）。</p></section>

<h2>2. 穴どうしのつなぎ方</h2>
<p class="note"><b>ソケットのピンに線をつなぐときは、<a href="soldering_lecture.html">はんだ付け講座</a> の「方法1：直角方向の空き穴を使う」がおすすめ</b>（隣のピンとくっつきにくい）。</p>
<section>{technique_svg()}
<p class="note">このガイドでは、ほとんどの線を <b>C（被覆線）</b> でつなぐ。すぐ隣の穴（W2 など）は B、2〜3 穴先は A でもよい。<br>
使う線：耐熱ビニル線 AWG26〜28（単線が扱いやすい）。色を変えると見やすい（赤＝5V、橙＝3V3、黒＝GND、その他＝信号）。</p></section>

<h2>3. はんだ付けの基本</h2>
<section><ol>
<li>部品を表から挿し、裏に出た足を<b>少し外側に曲げて</b>落ちないようにする</li>
<li>こて先を<b>穴の銅の部分と足の両方</b>に当てて 1〜2 秒温める</li>
<li>はんだを<b>こて先ではなく、足と銅の境目</b>に当てて溶かす（量は穴が埋まる程度）</li>
<li>はんだ → こての順に離す。<b>富士山のような形</b>で光っていれば OK。丸い玉になったら温め不足</li>
<li>余った足はニッパーで 1〜2mm 残して切る（目を守るため、切った足が飛ばない向きで）</li>
<li><b>隣の穴とはんだがつながっていないか</b>、毎回確認する（つながったら吸い取り線で取る）</li>
</ol></section>

<h2>4. 部品を付ける順番（背の低いものから）</h2>
<section><ol>
<li><b>抵抗 R1〜R4</b>：足を 4 穴分（10mm）の幅に曲げて挿す。色で値を確認（R1 茶黒赤、R2 茶黒橙、R3・R4 赤赤茶）</li>
<li><b>ダイオード D1</b>：<b>帯の側を上 (22,5)</b>、反対を (22,9)。抵抗と同じように縦に挿す</li>
<li><b>LED の線 L1・L2</b>：(16,4)(17,4)(16,7)(17,7) に線（約 20cm、＋は赤い線）を差し込んではんだ付け</li>
<li><b>PN2222 Q1</b>：平らな面を下。こてを当てるのは短く（熱に弱い）</li>
<li><b>ソケット X1・X2・G1</b>：XIAO・GY-521 を<b>挿した状態で</b>まず両端のピンだけはんだ付け → まっすぐか確認 → 残りをはんだ付け → 抜く</li>
</ol></section>

<h2>5. 裏の配線（6 回に分ける）</h2>
<p class="note">各図は<b>裏から見た図</b>。濃い線が今回つなぐ線、薄い線はすでにつないだ線。表の座標は表の (x,y) のまま書いてある。<br><b>線の通り道は目安</b>。両端の穴が表のとおりなら、線はどこを通してもよい（被覆線なので、他の穴の上を通っても、線どうしが重なってもショートしない）。</p>
{steps_html}

<h2>6. ボタンの線（基板の外）</h2>
<section>{button_svg()}
<ol>
<li>タクトスイッチ2個それぞれの<b>対角の足</b>に、線を1本ずつはんだ付けする（長さ：引き金用 約 15cm、キャリブレーション用 約 12cm）</li>
<li>テスターの導通モードで線の両端を当て、<b>押したときだけ鳴る</b>ことを確認する</li>
<li>足のはんだ部分を熱収縮チューブかビニールテープで包む</li>
<li>線を段ボールに通してから（引き金用は銃身の底の穴から持ち手の中へ）、基板の穴に差し込んではんだ付けする：<br>
　引き金 → 信号 <b>(2,11)</b>・GND <b>(3,11)</b>、キャリブレーション → 信号 <b>(7,11)</b>・GND <b>(8,11)</b>（どちらの線をどちらに挿してもよい）</li>
</ol>
<p class="note">ボタンの取り付け位置と穴の寸法は段ボールのガイド（<code>docs/cardboard/guide.html</code>）。<b>段ボールを組み立ててから</b>線を通し、最後に基板へはんだ付けすると楽。</p></section>

<h2>6-1. LED の線（基板の外・銃口へ）</h2>
<section><p class="note"><b>カメラは画面の側から銃口を見る</b>ので、LED は基板の上ではなく、<b>銃の前の面（マーカー板）</b>に付ける。</p>
<ol>
<li>線を4本用意する（長さ約 20cm、<b>＋用は赤、−用は黒</b>）</li>
<li><b>先に LED の足に線をはんだ付けする</b>（図2）。段ボールに付けたあとだと、こてが入りにくく段ボールも焦げやすい</li>
<li>LED を段ボールのマーカー板の穴に前から差し込み、裏からグルーガンで止める（<a href="cardboard/guide.html">段ボール銃のガイド</a>）。線は銃身の底に沿わせてテープで止める</li>
<li>最後に、線のもう一方を基板の穴に差し込んではんだ付けする（図3）</li>
<li>USB を挿す前に、テスターで <b>(17,4)–(16,4)</b> と <b>(17,7)–(16,7)</b> がショートしていない（鳴らない）ことを確認</li>
</ol>
{led_svg()}
<p class="note">ビニールテープを使う場合は、2本の足を<b>1本ずつ別々に</b>巻いてから、最後にまとめて巻く。熱収縮チューブはライターの火を<b>少し離して</b>あぶると縮む（段ボールの近くではやらない）。</p></section>

<h2>6-2. 電池とスライドスイッチ（基板の外）</h2>
<section>{battery_svg()}
<ol>
<li><b>ダイオード D1（1N5819）</b>を基板に付ける：<b>帯（白い線）の側を (22,5)</b>、帯のない側を (22,9)。逆だと電池から電気が流れない</li>
<li>電池ボックスの<b>赤い線（＋）</b>を、スライドスイッチの<b>真ん中の足</b>にはんだ付けする</li>
<li>スイッチの<b>端の足のどちらか1本</b>に新しい線（約 15cm、赤）を付け、基板の <b>(22,11) 電池＋</b>へ</li>
<li>電池ボックスの<b>黒い線（−）</b>を、基板の <b>(23,11) 電池−</b>へ（短ければ線を足す）</li>
<li>スイッチの足のつなぎ目をビニールテープで1本ずつ包む</li>
<li><b>XIAO を挿す前に</b> 8章の 7〜9 を確認する</li>
</ol>
<p class="note">・<b>電池は XIAO の裏の BAT パッドに絶対につながない</b>（充電回路が乾電池を充電しようとして危険）。<br>
・USB と電池を同時につないでも大丈夫（ダイオードが USB から電池への逆流を止める）。書き込みのときは電池のスイッチを OFF にしておくと安心。<br>
・電池 4.5V − ダイオード 約 0.3V ＝ 約 4.2V が XIAO の 5V ピンに入る（XIAO の中で 3.3V に下げて使うので問題ない）。</p></section>

<h2>6-3. 完成した裏の図</h2>
<section>{board(True, highlight=[w[0] for w in WIRES], title="全部の配線（裏から見た図）")}</section>

<h2>7. よくある失敗</h2>
<section><ul>
<li><b>裏で左右を間違える</b> → 表の図ではなく、5 章の「裏から見た図」と見比べる</li>
<li><b>はんだが隣の穴とつながる</b> → 吸い取り線を当ててこてで温めると取れる</li>
<li><b>はんだが玉になって穴に付いていない（イモはんだ）</b> → もう一度こてを当て、銅と足を十分温めてから溶かす</li>
<li><b>線の被覆が溶けて中の銅が出る</b> → こてを長く当てすぎ。耐熱ビニル線を使い、短時間で</li>
</ul></section>

<h2>8. 完成後の確認（USB を挿す前）</h2>
<section><table><tr><th>#</th><th>確認</th><th>テスター（XIAO は抜いた状態）</th><th>正常</th></tr>
<tr><td>1</td><td>5V と GND</td><td>導通モードで (8,2)–(8,3)</td><td>鳴らない</td></tr>
<tr><td>2</td><td>3V3 と GND</td><td>(8,4)–(8,3)</td><td>鳴らない</td></tr>
<tr><td>3</td><td>5V と 3V3</td><td>(8,2)–(8,4)</td><td>鳴らない</td></tr>
<tr><td>4</td><td>トリガー</td><td>(2,4)–(8,3)、引き金のボタンを押す</td><td>押したときだけ鳴る</td></tr>
<tr><td>5</td><td>キャリブレーション</td><td>(2,5)–(8,3)、側面のボタンを押す</td><td>押したときだけ鳴る</td></tr>
<tr><td>6</td><td>配線表どおり</td><td>W1〜W22 の両端</td><td>全部鳴る</td></tr>
<tr><td>7</td><td>電池の＋と−</td><td>(22,11)–(23,11)</td><td>鳴らない</td></tr>
<tr><td>8</td><td>ダイオードの向き</td><td>ダイオードモードで 赤＝(22,9)、黒＝(22,5)</td><td>0.2〜0.4V（逆にすると表示なし）</td></tr>
<tr><td>9</td><td>電池で給電（XIAO は抜いたまま）</td><td>電池を入れてスイッチ ON、電圧モードで (8,2)–(8,3)</td><td>約 4.2V（OFF で 0V）</td></tr></table>
<p class="note">確認が終わったら XIAO と GY-521 を挿し、USB で Mac につなぐ。BenchTest で 60 秒測る手順は <code>docs/proto_board.md</code> の 5 章。</p></section>
</main></body></html>"""

with open(OUT, "w") as f:
    f.write(html)
print("written", os.path.normpath(OUT))
