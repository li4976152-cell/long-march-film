import os, sys

os.environ["XDG_CACHE_HOME"] = os.getcwd() + "/cache"
sys.path.insert(0, "deps")
import skia as sk, numpy as np, random, math, subprocess, functools, time
from math import sin, cos, pi, sqrt, exp
from PIL import Image
from contextlib import contextmanager

cache = functools.lru_cache
R = sk.Rect.MakeXYWH
W, H = 1920, 1080
cues = [
    (float(a), float(b), s)
    for a, b, s in [i.strip().split() for i in open("lines.txt")]
]
fps = 24
bg = "152a2b"
iv = "f8eed5"
ink = "1d3334"
red = "ac3526"
gold = "debd80"
base = "/usr/share/fonts/opentype/noto/"
fts = [
    sk.Typeface.MakeFromFile(p, i)
    for p, i in [
        ("brush.ttf", 0),
        (base + "NotoSerifCJK-Bold.ttc", 2),
        (base + "NotoSansCJK-Regular.ttc", 2),
        (base + "NotoSerifCJK-Regular.ttc", 2),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 0),
    ]
]


def unit(a):
    return min(1, max(a, 0))


def ease(a):
    a = unit(a)
    return a * a * (3 - 2 * a)


def fade(t, a=0, d=1):
    return ease((t - a) / d)


def co(col):
    return int("ff" + col if len(col) == 6 else col[6:8] + col[:6], 16)


@cache(1024)
def paint(c, w=0):
    p = sk.Paint(Color=co(c), AntiAlias=True)
    if w:
        p.setStrokeWidth(w)
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeJoin(sk.Paint.kRound_Join)
        p.setStrokeCap(sk.Paint.kRound_Cap)
    return p


def pc(c, w=0):
    if isinstance(c, str):
        return paint(c, w)
    if isinstance(c, sk.Paint):
        return c
    p = sk.Paint(AntiAlias=True)
    p.setShader(c)
    if w:
        p.setStrokeWidth(w)
        p.setStyle(sk.Paint.kStroke_Style)
    return p


def grad(x, y, u, v, *cs):
    return sk.GradientShader.MakeLinear([(x, y), (u, v)], [co(c) for c in cs])


def radial(x, y, r, *cs):
    return sk.GradientShader.MakeRadial((x, y), r, [co(c) for c in cs])


def rect(x, y, w, h, c):
    g.drawRect(R(x, y, w, h), pc(c))


def line(x, y, u, v, c, w=1):
    g.drawLine(x, y, u, v, pc(c, w))


def ellipse(x, y, a, b, c, w=0):
    g.drawOval(R(x - a, y - b, 2 * a, 2 * b), pc(c, w))


def dot(x, y, a, c):
    g.drawCircle(x, y, a, pc(c))


def path(points, c, w=0):
    p = sk.Path().moveTo(*points[0])
    for a in points[1:]:
        if len(a) == 2:
            p.lineTo(*a)
        if len(a) == 4:
            p.quadTo(*a)
        if len(a) == 6:
            p.cubicTo(*a)
    if not w:
        p.close()
    g.drawPath(p, pc(c, w))


def star(x, y, r, c):
    path(
        [
            (
                x + r * cos(pi * i / 5 - pi / 2) * (0.43 if i % 2 else 1),
                y + r * sin(pi * i / 5 - pi / 2) * (0.43 if i % 2 else 1),
            )
            for i in range(10)
        ],
        c,
    )


@contextmanager
def local(x=0, y=0, s=1, deg=0):
    g.save()
    g.translate(x, y)
    if deg:
        g.rotate(deg)
    if s != 1:
        g.scale(s, s)
    try:
        yield
    finally:
        g.restore()


def alpha(c, a):
    return c[:6] + ("%02x" % int(unit(a) * (255 if len(c) == 6 else int(c[6:], 16))))


@cache(256)
def typ(f, s):
    z = sk.Font(fts[f], s)
    z.setSubpixel(True)
    z.setHinting(sk.FontHinting.kNone)
    return z


def txt(st, x, y, s, c=ink, f=1, align=0, a=1, space=0, lim=1760):
    if a <= 0:
        return
    fo = typ(f, s)
    width = fo.measureText(st) + max(0, len(st) - 1) * space
    k = min(1, lim / max(1, width))
    x = x - width * k * align
    color = paint(alpha(c, a))
    with local(x, y):
        g.scale(k, 1)
        base = s * (0.34 if f == 0 else 0.36)
        if not space:
            g.drawString(st, 0, base, fo, color)
        else:
            z = 0
            for ch in st:
                g.drawString(ch, z, base, fo, color)
                z += fo.measureText(ch) + space


def tex(seed=6, paper=False):
    rnd = random.Random(seed)
    for i in range(1000):
        x = rnd.uniform(-200, W + 160)
        y = rnd.uniform(0, H)
        line(
            x,
            y,
            x + rnd.uniform(-32, 32),
            y + rnd.uniform(-2, 2),
            rnd.choice(["f1ddb915", "142d2d10", "392d1f0e"]),
            rnd.uniform(0.3, 1.6),
        )


def brush(x, y, w, p=1, c=red):
    if p <= 0:
        return
    w = w * ease(p)
    path(
        [
            (x, y + 2),
            (x + w * 0.25, y - 11, x + w * 0.8, y - 4, x + w, y + 3),
            (x + w * 0.61, y, x + w * 0.22, y + 9, x + 6, y + 11),
        ],
        c,
    )
    for j in range(4):
        line(
            x + 4 + j * 12,
            y + 10 + j,
            x + w * (0.7 + 0.06 * j),
            y + j * 0.4,
            c + "95",
            0.8,
        )


def seal(x, y, h=64):
    with local(x, y, h / 64, -6):
        rect(-31, -31, 62, 62, red)
        g.drawRect(R(-27, -27, 54, 54), paint("ffdeb8", 1.4))
        txt("长征", 0, -12, 21, iv, 0, 0.5)
        txt("精神", 0, 10, 21, iv, 0, 0.5)
        for i in range(17):
            dot(28 * sin(i * 63), 28 * sin(i * 161), 0.9, "d5986b")


def chapter(n, label, light=False):
    c = iv if light else ink
    rect(134, 113, 44, 44, "ae3a29")
    txt(n, 156, 134, 26, iv, 1, 0.5)
    txt(label, 202, 134, 28, c, 1, space=6)


def caption(t):
    for a, b, s in cues:
        if a <= t < b:
            p = min(fade(t, a, 0.22), fade(b, t, 0.2))
            txt(s, 962, 990, 47, "081617", 2, 0.5, p * 0.98, 1.2, 1700)
            txt(s, 960, 987, 47, "fff8e6", 2, 0.5, p, 1.2, 1700)
            break


def side(title, d, sub="", light=False, z=100, x=128, y=382, delay=0):
    c = iv if light else ink
    if sub:
        txt(
            sub,
            x + 8,
            y - 106,
            29,
            gold if light else "92372b",
            2,
            0,
            fade(d, delay, 0.7),
            4,
        )
    for i, s in enumerate(title.split("/")):
        p = fade(d, i * 0.42 + delay, 0.93)
        txt(s, x, y + i * z * 1.25 + 25 * (1 - p), z, c, 1, 0, p, 1, 835)
    brush(
        x + 7, y + z * 1.25 * title.count("/") + z * 0.85, 244, (d - 0.52 - delay) / 1.2
    )


def pic(fn, w=W, h=H):
    global g
    s = sk.Surface(w, h)
    old = g
    g = s.getCanvas()
    g.clear(0)
    fn()
    g = old
    return s.makeImageSnapshot()


smooth = sk.SamplingOptions(sk.FilterMode.kLinear)


def put(img, x=0, y=0, a=1):
    if a <= 0:
        return
    g.drawImage(img, x, y, smooth, sk.Paint(Alphaf=unit(a)))


def noise():
    r = np.random.default_rng(1010)
    a = r.normal(0, 1, (H, W))
    n = np.empty((H, W, 4), np.uint8)
    n[:, :, :3] = np.where(a[:, :, None] > 0, 245, 10)
    n[:, :, 3] = np.clip(abs(a) * 8, 0, 28).astype(np.uint8)
    return sk.Image.fromarray(n, colorType=sk.ColorType.kRGBA_8888_ColorType)


grain = noise()


def shade():
    rect(0, 0, W, H, radial(956, 476, 1220, "120f0600", "12181000", "10151b50"))
    rect(
        0,
        800,
        W,
        280,
        grad(0, 800, 0, 1080, "05151500", "06161969", "081619cb", "050f13ea"),
    )
    put(grain)
    tex(361)


g = None
veil = pic(shade)


def title(d):
    p = 0.83 + 0.17 * fade(d, 0, 1.1)
    txt("长征精神", 148, 159, 36, "8e3125", 1, a=p, space=14)
    line(373, 161, 576, 161, "98463b", 1.8)
    txt("一张", 129, 302, 144, ink, 0, a=p)
    txt("生死清单", 114, 485 - 10 * fade(d, 0, 3), 203, "192b2c", 0, a=p, space=-1)
    seal(985, 486, 76)
    brush(149, 615, 706, (d + 0.95) / 2, "b53827")


def sq(s):
    return s * s


def ridgeY(x, b, amp, se):
    return b + amp * (
        0.55 * sin(x * 0.004 + se)
        + 0.27 * sin(x * 0.009 + se * 0.6)
        + 0.11 * sin(x * 0.025 + se * 0.53)
        + 0.046 * sin(x * 0.08 + se * 32)
        + 0.023 * sin(x * 0.154 + se * 12)
        + 0.015 * sin(x * 0.29 + se)
    )


def ridge(b, amp, se, c, c2=None, trees=0):
    rnd = random.Random(se + 776)
    q = [
        (x, ridgeY(x, b, amp, se) + rnd.uniform(-4, 4)) for x in range(-100, W + 150, 3)
    ]
    path(
        q + [(2100, 1180), (-100, 1180)],
        grad(0, b - amp * 0.6, 0, b + amp * 1.24, c, c2 or c),
    )
    if trees:
        for x, y in q:
            if rnd.random() < 0.42:
                pine(x, y + 10, rnd.uniform(0.13, 0.95) * trees, c)


def pine(x, y, h, col):
    a = h / 65
    line(x, y, x, y - h, col, max(0.8, a * 2))
    for j in range(4):
        yy = y - h + 13 * a * j
        w = (7 + j * 3) * a
        path(
            [
                (x, yy),
                (x - w * 0.65, yy + 15 * a),
                (x - w, yy + 21 * a),
                (x, yy + 18 * a),
                (x + w * 0.9, yy + 21 * a),
                (x + w * 0.45, yy + 14 * a),
            ],
            col,
        )


def crag(x, y, w, h, s):
    r = random.Random(s)
    pts = [
        (-1, 1),
        (-0.64, 0.62),
        (-0.51, 0.57),
        (-0.42, 0.39),
        (-0.34, 0.36),
        (-0.23, 0.19),
        (-0.16, 0.17),
        (-0.06, 0.045),
        (0, 0),
        (0.06, 0.06),
        (0.11, 0.078),
        (0.26, 0.32),
        (0.35, 0.37),
        (0.61, 0.63),
        (0.7, 0.64),
        (1, 1),
    ]

    def rough(pts, m):
        out = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            for i in range(m):
                out.append(
                    (
                        x1 + (x2 - x1) * i / m,
                        y1 + (y2 - y1) * i / m + r.uniform(-0.014, 0.014),
                    )
                )
        return out + [pts[-1]]

    def mountain(pts, col):
        path([(x + a * w, y + b * h) for a, b in pts], col)

    top = rough(pts, 12)
    mountain(top, "718693")
    for sign, q in [(-1, list(reversed(top[:97]))), (1, top[96:])]:
        for j in range(0, len(q) - 3, 3):
            a, b = q[j]
            c, d = q[j + 3]
            aa = a + sign * r.uniform(0.0, 0.24)
            bb = b + r.uniform(0.12, 0.47)
            color = r.choice(
                ["566e80", "657e8f", "77909c", "8da1ad"]
                if sign > 0
                else ["9cadb5", "bac7c8", "a3b2b8", "cbcfcd"]
            )
            mountain([(a, b), (c, d), (aa, bb), (a, b + 0.12)], color)
        for j in range(0, 78, 2):
            a, b = q[j]
            c, d = q[j + 2]
            k = r.uniform(0.017, 0.32)
            mountain(
                [
                    (a, b),
                    (c, d),
                    (c + sign * k * 0.4, d + k * 0.63),
                    (a + sign * k * 0.35, d + k),
                    (a, b + k * 0.2),
                ],
                r.choice(
                    ["dce1df", "e5eae5", "c6d1d2", "f8f3e9"]
                    if sign < 0
                    else ["a0b0bd", "8b9fae", "f0eee4"]
                ),
            )
    mountain(
        [
            (0, 0),
            (0.02, 0.25),
            (0.066, 0.39),
            (0.11, 0.53),
            (0.04, 0.42),
            (-0.045, 0.31),
            (-0.06, 0.17),
        ],
        "eef1eb",
    )


def mist(y, sz, c, n):
    r = random.Random(n)
    for i in range(37):
        x = r.uniform(-120, 2200)
        yy = r.uniform(y - sz, y + sz)
        w = r.uniform(112, 580)
        with local(x, yy):
            g.scale(1, r.uniform(0.012, 0.10))
            dot(0, 0, w, radial(0, 0, w, c + "39", c + "1e", c + "00"))


def grass(x, y, h, r, c):
    for j in range(7):
        a = r.uniform(-0.58, 0.65)
        b = r.uniform(0.45, 1)
        path(
            [
                (x, y),
                (x + a * h * 0.25, y - h * 0.6 * b, x + a * h, y - h * b),
                (x + 1.9, y),
            ],
            c,
        )


def floorY(x, kind):
    if kind == "snow":
        return 901 - x * 0.165 + 12 * sin(x * 0.011) + 4 * sin(x * 0.032)
    if kind == "marsh" or kind == "empty":
        return 803 - 0.033 * x + 16 * sin(0.012 * x)
    if kind == "river":
        return 873 - x * 0.06 + 11 * sin(0.01 * x + 0.5)
    if kind == "night":
        return 888 - 0.04 * x + 18 * sin(0.007 * x)
    return 862 - 0.092 * x + 16 * sin(x * 0.007) + 8 * sin(x * 0.022)


def house(x, y, k, lamp):
    with local(x, y, k):
        path(
            [(-123, 0), (-122, -119), (-60, -181), (84, -167), (124, -116), (124, 0)],
            "e8cda1",
        )
        path(
            [(-60, -181), (-5, -122), (124, -116), (124, 0), (-5, 0), (-5, -122)],
            "ba916b",
        )
        path(
            [
                (-155, -113),
                (-64, -196),
                (96, -188),
                (153, -112),
                (-8, -117),
                (-63, -178),
                (-125, -119),
            ],
            "303d3b",
        )
        for j in range(11):
            line(-50 + j * 14, -190, 8 + j * 14, -119, "62635a", 1.6)
        for j in [-109, -27, 10, 105]:
            rect(j, -110, 6, 110, "554333")
        rect(-91, -76, 46, 76, "46372a")
        rect(29, -81, 58, 47, "593c28")
        rect(33, -77, 50, 39, "ffd889" if lamp else "725b40")
        line(58, -77, 58, -38, "644730", 3)
        line(33, -58, 83, -58, "644730", 3)
        if lamp:
            dot(59, -58, 103, radial(59, -58, 103, "ffae454b", "ffb45600"))
        rect(-124, -10, 247, 10, "56584a")
        rect(63, -223, 16, 34, "564c40")


def landscape(kind):
    snow = kind == "snow"
    lake = kind in ["marsh", "empty", "river"]
    river = kind == "river"
    dry = kind in ["dawn", "town", "home", "first", "last"]
    quiet = kind == "empty"
    r = random.Random(sum(map(ord, kind)))
    cs = (
        ["f1dbac", "f6e7cc", "e6c18e"]
        if dry
        else (
            ["b6cdd1", "e6ebdf", "f9eed9"] if snow else ["acc3c1", "ebead8", "ddc6a1"]
        )
    )
    if quiet:
        cs = ["667f88", "9aaeb0", "d5c69e"]
    if kind == "home":
        cs = ["e7c49b", "fff1d4", "ecbc7f"]
    if river:
        cs = ["c2cec4", "ecddc8", "ebc497"]
    rect(-200, -150, 2320, 1480, grad(0, -100, 0, 710, *cs))
    sunx, suny = (1545, 300) if kind in ["first", "last"] else (1460, 349)
    if not snow:
        dot(sunx, suny, 430, radial(sunx, suny, 430, "ffdda582", "ffeec500"))
        dot(
            sunx,
            suny,
            123 if dry else 87,
            grad(
                0,
                suny - 127,
                0,
                suny + 125,
                *(["cb5e3e", "e9955c", "eeb273"] if dry else ["e08356", "edb079"]),
            ),
        )
    mist(290, 158, "fdf2da", 69)
    se = 42 if kind == "first" else r.randint(1, 500)
    if snow:
        ridge(444, 135, 34, "8c9eaa", "c3cfd3")
        crag(372, 303, 863, 498, 82)
        crag(1032, 170, 689, 519, 14)
        crag(1645, 63, 775, 651, 30)
        mist(439, 80, "e9f4f2", 69)
        ridge(658, 121, 28, "849ca9", "9eafb0")
        ridge(798, 130, 77, "657d87", "ced7d2", 38)
    else:
        for i, (b, amp, c1, c2) in enumerate(
            [
                (
                    489,
                    151,
                    "b79c76" if dry else "8fa1a1",
                    "e9d6b8" if dry else "cad4c9",
                ),
                (
                    563,
                    130,
                    "9e926e" if dry else "748d8b",
                    "efdfb9" if dry else "b6bfb0",
                ),
                (637, 137, "697768", "b7b08c"),
                (720, 116, "3b5651", "77836e"),
            ]
        ):
            if lake and i > 1:
                break
            ridge(b, amp, se + i * 17, c1, c2, 0 if i < 2 else 24 + i * 3)
            mist(b + 44, 59, "fff4d9", i + 276)
        if lake:
            top = 562 if river else 604
            rect(
                -120,
                top,
                2300,
                600,
                grad(
                    0,
                    top,
                    0,
                    1010,
                    "a3b6ae" if not river else "a0b7b8",
                    "557575",
                    "374d51",
                ),
            )
            for i in range(1600):
                x = r.uniform(-125, 2100)
                y = r.uniform(top + 3, 945)
                col = r.choice(["fffee44a", "25565d32", "f0f3d45b", "b6b59159"])
                line(x, y, x + r.uniform(4, 143), y, col, r.uniform(0.3, 2.1))
            for j in range(172):
                x = r.gauss(sunx, 52 + (j / 2))
                y = r.uniform(top + 5, 847)
                line(x, y, x + r.uniform(2, 110), y, "ffc5758d", r.uniform(0.5, 3))
            if river:
                path(
                    [
                        (-120, 525),
                        (60, 514),
                        (360, 578),
                        (932, 578),
                        (190, 599),
                        (-120, 621),
                    ],
                    "476563",
                )
                path(
                    [(2100, 431), (1788, 586), (1442, 653), (1873, 662), (2100, 651)],
                    "395956",
                )
                for i in range(100):
                    x = r.randint(-80, 300)
                    pine(
                        x,
                        564 + x * 0.082 + r.uniform(-6, 8),
                        r.uniform(13, 82),
                        "3d5955",
                    )
            else:
                for j in range(59):
                    x = r.uniform(-103, 2023)
                    y = r.uniform(610, 862)
                    l = r.uniform(30, 189)
                    ellipse(x, y, l, 4 + l * 0.05, "47634e")
                    for i in range(22):
                        grass(
                            x + r.uniform(-l, l),
                            y,
                            r.uniform(5, 38),
                            r,
                            r.choice(["536c52", "434e30", "6d794d", "808151"]),
                        )
    if kind == "town":
        ridge(610, 74, 12, "8e7554", "d0a870", 12)
        for x, k in [
            (820, 0.51),
            (1060, 0.58),
            (1720, 0.59),
            (1530, 0.67),
            (1280, 0.67),
            (1030, 0.87),
            (1820, 1.13),
            (1390, 1.2),
        ]:
            y = 545 + k * 141 + (x % 19)
            for j in range(6):
                pine(x + r.uniform(-210, 210), y + 7, r.uniform(110, 241) * k, "364e44")
            house(x, y, k, k > 0.65)
        path(
            [(-150, 720), (967, 595, 1010, 762, 2040, 657), (2123, 1190), (-140, 1200)],
            "746f43",
        )
        for j in range(5):
            path(
                [
                    (-110, 730 + j * 109),
                    (980, 622 + 122 * j, 906, 809 + 71 * j, 2070, 713 + 78 * j),
                ],
                "c7a55f",
                41,
            )
        path(
            [
                (1321, 716),
                (953, 752, 1632, 864, 638, 1130),
                (1128, 1127),
                (1683, 839, 1052, 797, 1380, 716),
            ],
            "e1c284",
        )
        for i in range(150):
            x = r.uniform(-117, 1100)
            y = r.uniform(698, 1050)
            grass(x, y, r.uniform(19, 61), r, "565b33")
        return
    q = [(x, floorY(x, kind) + r.uniform(-4, 4)) for x in range(-154, W + 170, 3)]
    if snow:
        path(
            q + [(2100, 1200), (-154, 1200)],
            grad(0, 640, 170, 980, "dbe6e4", "f5f5e9", "9caeb1"),
        )
        for i in range(820):
            x = r.uniform(-137, 2060)
            y = floorY(x, kind) + r.uniform(20, 280)
            path(
                [(x, y), (x + 77, y - 18), (x + 29, y - 3)],
                r.choice(["728b993c", "c3cfce6d", "6e92a150", "ffffff62"]),
            )
    else:
        path(
            q + [(2100, 1200), (-154, 1200)],
            grad(
                0, 659, 0, 1035, "354e43" if not dry else "514f32", "1a302c", "112728"
            ),
        )
        for i in range(1100):
            x = r.uniform(-120, 2050)
            y = floorY(x, kind) + r.uniform(4, 200)
            path(
                [(x, y), (x + r.uniform(8, 88), y - 6), (x + 25, y + 1)],
                r.choice(["b6a26739", "ffd88421", "ced59724", "1c3028"]),
            )
        for i in range(450):
            x = r.uniform(-134, 2070)
            y = floorY(x, kind) + r.uniform(-2, 238)
            grass(
                x,
                y,
                r.uniform(8, 79),
                r,
                r.choice(["213833", "1a302c", "625f37", "374c33", "79733f"]),
            )
    if quiet:
        rect(-50, 0, 2070, 1080, "0b263952")
    tex()


def flag(t):
    line(19, -31, 33, -222, "473224", 3.4)
    a, b = sin(4.1 * t) * 9, sin(4.1 * t - 1.2) * 10
    path(
        [
            (33, -221),
            (-23, -248 + a, -72, -194 + b, -158, -228 + a),
            (-142, -193 + b, -145, -168 + a, -164, -141 + b),
            (-80, -112 + a, -32, -165 + b, 27, -137),
        ],
        grad(-142, -213, 17, -120, "99251d", "db452b", "ad251b", "e3472d"),
    )
    path(
        [
            (-158, -228 + a),
            (-90, -205 + b, -18, -234 + a, 33, -221),
            (27, -183),
            (-22, -230 + a, -85, -189 + b, -158, -228 + a),
        ],
        "ff7e464b",
    )
    path(
        [
            (-164, -141 + b),
            (-93, -127 + a, -44, -161 + b, 27, -137),
            (-37, -165 + a, -93, -118 + b, -158, -158 + a),
        ],
        "701f1f5c",
    )
    dot(33, -222, 3, "b87838")


def walker(x, y, z, t, i, tilt):
    with local(x, y, z):
        phase = t * 2.65 + i * 2.4
        u = sin(phase)
        v = cos(phase)
        front = "233837"
        rear = "17292b"
        rim = "c6a565"
        for j in [-1, 1]:
            fx = -16 * u * j - 2
            fy = fx * tilt - min(1, max(0, -v * j)) * 12
            kx = fx * 0.54 + 3 + max(0, -v * j) * 11
            path(
                [
                    (-10, -56),
                    (10, -55),
                    (kx + 8, -27),
                    (fx + 5, fy - 3),
                    (fx - 5, fy - 3),
                    (kx - 8, -28),
                ],
                front if j > 0 else rear,
            )
            line(fx - 4, fy - 3, fx + 10, fy - 3, "102328", 6)
            for m in range(4):
                xx = fx + (kx - fx) * (0.14 + m * 0.188)
                line(xx - 5, fy - 8 - 3 * m, xx + 5, fy - 10 - 3 * m, "68776a", 2)
        with local(0, -abs(v) * 2, 1, 10):
            if i == 0:
                flag(t)
            path(
                [(-16, -105), (-10, -116), (13, -111), (18, -53), (-18, -50)], "233632"
            )
            path([(9, -94), (19, -78), (20 + 11 * u, -64)], rear, 10)
            path([(-22, -99), (-6, -108), (11, -102), (16, -58), (-17, -52)], "384e47")
            path([(-5, -105), (3, -119), (14, -115), (15, -102), (8, -97)], "6d5140")
            path(
                [
                    (-5, -116),
                    (-6, -131),
                    (10, -136),
                    (20, -126),
                    (18, -117),
                    (21, -113),
                    (17, -111),
                    (16, -107),
                    (4, -107),
                ],
                "936d4d",
            )
            path(
                [
                    (-7, -116),
                    (-8, -132),
                    (-4, -138),
                    (8, -136),
                    (14, -139),
                    (21, -128),
                    (16, -125),
                    (4, -124),
                    (2, -114),
                ],
                "2d4544",
            )
            line(5, -127, 26, -126, front, 3.7)
            star(14, -132, 4, "dc4a2e")
            line(-7, -132, 5, -135, "798579", 2.2)
            path([(-13, -107), (5, -100), (15, -105), (7, -94), (-8, -100)], "9c3629")
            path(
                [(-40, -111), (-19, -115), (-10, -101), (-15, -67), (-41, -75)],
                "3f5245",
            )
            path([(-39, -112), (-15, -111), (-16, -77), (-39, -81)], "606650")
            line(-31, -112, -33, -74, "2d3f38", 4)
            line(-21, -109, -24, -73, "b1986b", 3)
            ellipse(-27, -111, 18, 8, "989373")
            ellipse(-25, -111, 10, 4, "655f48", 1.6)
            line(-16, -99, 9, -61, "b0996d", 3.4)
            line(-17, -65, 15, -68, "463628", 6)
            ellipse(-16, -61, 10, 11, "283d3b")
            ellipse(-16, -62, 6, 6, "63705a")
            hand = 24 if i == 0 else 10 - u * 14
            line(-2, -98, 2 - u * 8, -78, "253c3c", 14)
            line(2 - u * 8, -78, hand, -65, "263d3d", 10)
            dot(hand, -65, 4.6, "967250")
            if i:
                line(hand + 1, -67, hand + 8, 0, "382e26", 2.5)


@cache(5)
def back(kind):
    return pic(lambda: landscape(kind))


def vista(kind, t, d, people=True):
    img = back(kind)
    k = 1.022 + 0.002 * d
    with local(-950 * (k - 1), -515 * (k - 1), k):
        put(img)
        if kind in ("empty", "river", "marsh"):
            for j in range(65):
                x = (j * 421) % 2020 + sin(t * 0.83 + j) * 18
                y = 612 + (j * 51) % 136
                line(x, y, x + 38 + 27 * cos(j + t), y, "ffe5b95e", 1.8)
        if people:
            for i in range(-13, 8):
                x = 1293 + 151 * i + 24 * d + 12 * sin(13 * i)
                if x < -150 or x > 2100:
                    continue
                z = (0.84 + 0.145 * sin(i * 8.39)) if i else 1.22
                walker(x, floorY(x, kind), z, t, i, -0.17 if kind == "snow" else -0.07)
        if kind == "snow":
            p = paint("fafdfaaf", 2.15)
            for i in range(475):
                z = 0.55 + ((i * 23) % 101) / 85
                x = (i * 31.71 - t * 163 * z) % 2210 - 120
                y = (i * 173.1 + t * 119 * z) % 1270 - 100
                g.drawLine(x, y, x - 6 * z, y + 5 * z, p)
        elif kind == "town":
            for i in range(14):
                a = (t * 0.125 + i / 14) % 1
                ellipse(
                    1465 + a**1.5 * 123 + cos(a * 17) * 14,
                    460 - 200 * a,
                    13 + a * 32,
                    17 + a * 20,
                    alpha("fff5dc", 0.21 * (1 - a)),
                )
        elif kind not in ("marsh", "empty"):
            for i in range(6):
                x = 1023 + 54 * i + t * 15 % 420
                y = 201 + sin(i * 7) * 28 - i * 4
                a = sin(t * 3.8 + i) * 7
                path(
                    [
                        (x - 12, y - a),
                        (x - 6, y - 3, x, y + 4),
                        (x + 6, y - 2, x + 12, y - a),
                    ],
                    "344041a6",
                    2.6,
                )


def scenic(s, t, d):
    kinds = {
        0: "first",
        24: "start",
        31: "river",
        43: "snow",
        55: "marsh",
        111: "empty",
        131: "night",
        136: "dawn",
        142: "home",
        148: "last",
        174: "town",
        211: "last",
    }
    kind = kinds[s]
    vista(kind, t, d, s not in [111, 174])
    if s == 0:
        title(d)
        return
    if s in [24, 31, 43, 55]:
        chapter("壹", "生存")
    if s in [131, 136, 142, 148]:
        chapter("叁", "信念")
    if s == 24:
        side("中央苏区", d, "1934 年 10 月  ·  长征出发", y=331)
    if s == 31:
        txt("湘江", 134, 226, 65, ink, 0)
        p = fade(d, 5.3, 0.9)
        for a, label, n in [(1 - p, "长征出发时", "8.6"), (p, "突破湘江封锁线后", "3")]:
            if a == 0:
                continue
            txt(label, 136, 307, 34, ink, 1, 0, a, 5)
            c = red if n == "3" else ink
            txt(n, 125, 411, 129, c, 4, 0, a)
            txt("万余人", 244 if n == "3" else 365, 425, 55, c, 1, 0, a)
    if s == 43:
        side("夹金山", d, "1935 年 6 月", False, 112, y=327)
    if s == 55:
        side("松潘草地", d, "1935 年 8 月", False, 111, y=328)
    if s == 111:
        rect(0, 0, W, H, grad(0, 0, 0, 930, "152a3390", "0e1d2848", "071e271a"))
        txt("离草地的尽头，已经很近了。", 960, 432, 62, iv, 3, 0.5, fade(d, 1, 1.8), 6)
    if s == 131:
        side("为什么，/还要向前？", d, "", False, 96, y=253)
    if s == 136:
        side("抵达陕北", d, "1935 年 10 月")
    if s == 142:
        side("胜利会师", d, "1936 年 10 月", y=336)
        txt("会宁  ·  将台堡", 143, 498, 36, ink, 1, 0, fade(d, 1, 1), 6)
    if s == 148:
        side("民族独立/人民解放", d, "他们心中的共同理想", False, 96, y=342)
    if s == 174:
        chapter("肆", "今天的选择")
        side("第四趟，/还去吗？", d, "面对肩上的责任", False, 96, y=340)
    if s == 211:
        txt("长征精神", 147, 146, 34, red, 1, space=13)
        p = fade(d, 0, 1)
        txt("有些东西，", 126, 258, 117, ink, 0, 0, p)
        txt("永远不能划掉。", 117, 398, 136, ink, 0, 0, fade(d, 0.6, 1.3), 1)
        brush(152, 488, 754, (d - 1.15) / 1.45)
        txt("理想    责任    担当", 148, 552, 43, ink, 1, 0, fade(d, 3, 2), 5)


def setup():
    global arr, g
    arr = np.zeros((1080, 1920, 4), np.uint8)
    g = sk.Canvas.MakeRasterDirect(sk.ImageInfo.MakeN32Premul(W, H), arr)


def save(n):
    g.flush()
    Image.fromarray(arr[:, :, [2, 1, 0]]).resize(
        (960, 540), Image.Resampling.LANCZOS
    ).save(n)


def table():
    rect(0, 0, W, H, grad(0, 0, 1740, 1019, "15292b", "203b39", "233731", "142222"))
    rect(0, 0, W, H, radial(1340, 364, 1141, "dbab635a", "d3924e24", "a6723d00"))
    r = random.Random(112)
    for j in range(543):
        y = r.uniform(-32, 1140)
        x = r.uniform(-450, 1350)
        path(
            [(x, y), (x + 650, y - 11, x + 1209, y - 38, x + 1995, y - 81)],
            r.choice(["f2daaa09", "a077500b", "0d0f1112"]),
            r.uniform(0.6, 3.1),
        )
    for y in [314, 716, 984]:
        line(0, y, 1960, y - 73, "0f100d4a", 4)
        line(0, y + 4, 1960, y - 69, "dac79814", 2)
    for x, y in [(1815, 317), (394, 721), (1107, 361)]:
        for j in range(9):
            ellipse(x, y, 12 + j * 13, 3 + j * 1.94, "16160f12", 1.1)
    tex(131)


def snowdust(t):
    for i in range(34):
        x = (2431.61 * i - 4 * t) % 2017
        y = (i * 229.48 - 9 * t + 21 * sin(0.21 * t + i)) % 1140
        dot(
            x,
            y,
            1 + sin(i) ** 2 * 1.9,
            alpha("ffe0a1", 0.07 + 0.11 * (sin(t + i) * 0.5 + 0.5)),
        )


@cache(1)
def board():
    return pic(table)


def desk(t):
    put(board())
    snowdust(t)


def pencil(x, y, ang, z=1):
    with local(x, y, z, ang):
        path([(5, 7), (-12, -36), (-12, -361), (31, -361), (31, -37)], "1d181558")
        path([(0, 0), (-16, -41), (-16, -390), (16, -390), (16, -41)], "be8c54")
        rect(
            -16,
            -379,
            32,
            336,
            grad(-16, 0, 16, 0, "603a23", "bd7043", "cd9053", "8d4627"),
        )
        rect(-11, -370, 8, 327, "e7ac69")
        rect(-16, -393, 32, 24, "823826")
        rect(-16, -369, 32, 20, grad(-16, 0, 16, 0, "564d3c", "dbb776", "685538"))
        for k in [0, 4, 14, 18]:
            line(-16, -368 + k, 16, -368 + k, "625433", 1.6)
        path(
            [
                (-16, -41),
                (0, 0),
                (16, -41),
                (11, -49, 6, -41),
                (0, -50, -5, -41),
                (-11, -49, -16, -41),
            ],
            "e3bd82",
        )
        path([(-4, -12), (0, 0), (4, -12)], "232420")
        for j in range(5):
            line(-7, -283 + j * 6, 4, -283 + j * 6, "d49e55", 1)


@cache(3)
def stationery(w, h):
    def basepaper():
        rect(
            0,
            0,
            w,
            h,
            grad(30, 0, w * 0.75, h, "c8b184", "eddfbc", "f4e8cc", "e7d6af", "c8b189"),
        )
        rect(
            0,
            0,
            w,
            h,
            radial(0.39 * w, 0.49 * h, h * 0.72, "f6ead3bc", "f4e2b788", "9a692e11"),
        )
        r = random.Random(791)
        for i in range(1900):
            x = r.uniform(0, w)
            y = r.uniform(0, h)
            line(
                x,
                y,
                x + r.uniform(-10, 10),
                y + r.uniform(-3, 3),
                r.choice(["7f63351a", "ae7d3b28", "fbf9e44a"]),
                r.uniform(0.4, 1.4),
            )
        for j in range(63):
            x = r.uniform(0, w)
            y = r.uniform(0, h)
            k = r.uniform(4, 43)
            dot(x, y, k, radial(x, y, k, "9463261a", "80562a00"))
        for x in [26, w - 26]:
            line(x, 26, x, h - 26, "9c694b85", 1.3)
        for y in [26, h - 26]:
            line(26, y, w - 26, y, "9c694b85", 1.3)

    return pic(basepaper, w, h)


def sheet(x, y, w, h, deg, z=1):
    return local(x, y, z, deg)


def page(w, h):
    for j in [42, 26, 15, 6, 1]:
        rect(
            -w / 2 - j * 0.65,
            -h / 2 - j * 0.55 + 17,
            w + 1.3 * j,
            h + j * 1.1,
            "090e1024",
        )
    rect(-w / 2 - 5, -h / 2 + 9, w, h, "aa916d")
    put(stationery(w, h), -w / 2, -h / 2)
    g.translate(-w / 2, -h / 2)


def ring(x, y, rx, ry, p):
    if p <= 0:
        return
    p = ease(p) * 1.07
    pts = []
    for j in range(1 + int(p * 100)):
        a = j * 0.02 * pi - 0.55
        v = sin(3 * a) * 1.2 + sin(j * 0.73) * 0.42 + j * 0.052
        pts.append((x + cos(a) * (rx + v), y + sin(a) * (ry + v) - cos(a) * 8))
        if j:
            line(
                *pts[-2],
                *pts[-1],
                "ad3627",
                2.8 + sin(j * 0.2) * 0.5 + 1.4 * sin(j * 0.03),
            )


def listpage(s, t, d):
    desk(t)
    new = s in (156, 184)
    if new:
        chapter("肆", "今天的选择", True)
        if s == 156:
            side("清单的背面，/是今天的你。", d, "写给自己的问题", True, 89, y=404)
        else:
            side("人生清单，/你会留下什么？", d, "面对压力和选择", True, 90, y=404)
    elif s == 12:
        chapter("序", "生死之间", True)
        side("哪一样，/你最不愿失去？", d, "请在心里，作一次选择", True, 96, y=391)
        if d >= 7.7:
            txt("想一想，为什么？", 145, 713, 42, gold, 0, a=fade(d, 7.7, 1.3), space=3)
    else:
        chapter("贰", "同行", True)
        if d < 4.8:
            side("再看一眼，/你的答案。", d, "回到最初的选择", True, 97, y=397)
        else:
            side(
                "一口干粮，/一个人的明天。",
                d - 4.8,
                "两个选择，一个答案",
                True,
                94,
                y=397,
            )
    h = 808 if new else 846
    w = 671
    with sheet(1345, 494, w, h, -3.25 + sin(0.15 * t) * 0.45, 1 + d * 0.002):
        page(w, h)
        txt("我的人生清单" if new else "行军清单", w / 2, 88, 59, ink, 0, 0.5, 1, 13)
        for y in [146, 152]:
            line(65, y, w - 65, y, "a35639", 1.9 if y == 146 else 1)
        items = (
            ["理想", "责任", "担当", "坚持", "选择"]
            if new
            else ["食物", "水", "药品", "御寒衣物", "战友", "信念", "革命理想"]
        )
        for j, it in enumerate(items):
            y = 208 + (101 if new else 82) * j
            p = fade(d, j * 0.41, 0.7) if s in (12, 156) else 1
            line(66, y + 36, w - 66, y + 36, "a678524d", 1.3)
            g.drawRect(R(100, y - 14, 28, 28), paint(alpha("5f6956", p), 2))
            txt(it, 175, y + 6 - p * 6, 49, ink, 0, 0, p, 4)
            txt("%02d" % (j + 1), w - 87, y, 22, "866945", 4, 1, p)
        if s == 119:
            ring(227, 208, 85, 30, (d - 1.3) / 1.1)
            ring(227, 536, 85, 30, (d - 5.5) / 1.1)
            p = fade(d, 6.5, 1.8)
            if p > 0:
                path(
                    [
                        (333 + 168 * sin(j / 100 * pi), 207 + 330 * j / 100)
                        for j in range(int(100 * p) + 1)
                    ],
                    "af3a28",
                    3,
                )
                if p > 0.96:
                    star(500, 371, 12, red)
        if new:
            txt("日期       年       月       日", 82, h - 83, 25, "815d40", 3)
        seal(w - 96, h - 81, 58)
    pencil(1724, 866, 12, 1.13)
    if s == 156 and d < 1.27:
        p = 1 - fade(d, 0.05, 1.21)
        with local(977, 242, 1, -p * 2):
            g.scale(max(0.001, p), 1)
            put(stationery(671, 846), -1, -143)


def bowlbase(kind):
    ellipse(46, 55, 386, 353, "0f151552")
    for i in range(26):
        ellipse(19 + i * 1.7, 25 + 1.4 * i, 359 + i * 0.76, 325 + 1.1 * i, "0c111117")
    ellipse(0, 12, 353, 329, "83948d")
    ellipse(
        0,
        0,
        361,
        327,
        grad(-340, -200, 310, 250, "dfd9bc", "b6c2b2", "82948c", "d0d5c3"),
    )
    ellipse(0, 0, 355, 322, "325668", 10)
    ellipse(0, 0, 345, 314, "f0e9d2", 6)
    ellipse(0, 0, 332, 302, "708685", 2)
    ellipse(
        0, 0, 316, 287, radial(57, 108, 427, "f0e8cf", "d7d7bf", "b1bfad", "627975")
    )
    ellipse(0, 0, 242, 218, "9d9d802a", 2)
    if kind == "soup":
        ellipse(
            0, 0, 297, 266, radial(64, 143, 437, "dac481", "c8a660", "a77640", "71512d")
        )
        ellipse(0, 0, 295, 265, "eed58a", 3)
    r = random.Random(391)
    for j in range(36):
        a = r.random() * pi * 2
        k = r.choice([306, 317, 339, 353])
        x, y = cos(a) * k, sin(a) * k * 0.905
        dot(x, y, r.uniform(0.5, 3.8), "523e2d8a")
    for a in [2.5, 4.2, 4.32, 5.1, 0.44]:
        with local(cos(a) * 353, sin(a) * 320, 1, a * 180 / pi):
            path([(6, -15), (-6, -13), (-7, -4), (-15, 2), (-4, 22), (2, 14)], "685340")
            dot(-11, -10, 3, "77573b")
    if kind == "soup":
        r = random.Random(793)
        for j in range(117):
            a = r.uniform(0, 2 * pi)
            k = 243 * r.random() ** 0.55
            x, y = cos(a) * k, sin(a) * k
            if j % 11 == 0:
                with local(x, y, 1, r.uniform(-180, 180)):
                    path(
                        [
                            (-29, 0),
                            (-10, -21, 10, -13, 24, -3),
                            (5, 7, -22, 14, -29, 0),
                        ],
                        r.choice(["526437", "808037", "626239"]),
                    )
                    line(-28, 0, 14, -3, "aab060", 1.9)
            else:
                dot(x, y, r.uniform(1.5, 6), "f4dc8a7f")
                ellipse(x, y, 6, 5, "97683667", 1)
        with local(-11, -3, 0.99, 13):
            path(
                [
                    (-142, 0),
                    (-72, -65, 44, -65, 105, -8),
                    (142, -45),
                    (131, 0),
                    (142, 42),
                    (98, 7),
                    (47, 61, -73, 61, -142, 0),
                ],
                grad(0, -48, 0, 40, "8d7945", "c7a869", "ebd29a"),
            )
            dot(-94, -10, 7, "6e5937")
            for i in range(11):
                path(
                    [(-41 + i * 10, -24), (-28 + i * 10, -8, -39 + i * 10, 9)],
                    "e8c687",
                    2,
                )
            path([(4, 10), (17, 47), (43, 31)], "ab8c52")
            path([(-66, -35), (-34, -3, -64, 33)], "a07d43", 4)
    if kind == "bones":
        for i in range(8):
            with local(
                -175 + i * 35,
                109 + 52 * sin(i * 1.3),
                0.8 + r.uniform(0, 0.56),
                r.uniform(-141, 121),
            ):
                path(
                    [(0, 34), (11, 11, -16, 0, 0, -53)],
                    r.choice(["635531", "896e39", "6e6239"]),
                    6,
                )
                path([(0, -42), (-30, -63, -11, -75)], "7e653a", 2)
                path([(1, -38), (17, -48, 11, -68)], "786536", 2)
        with local(29, -50, 1, 17):
            path([(-174, 9), (-32, -14, 102, 0, 147, -6)], "796240", 8)
            path([(-174, 5), (-32, -18, 102, -3, 147, -9)], "f6edcb", 5)
            for i in range(16):
                x = -132 + i * 16
                y = -8 - 4 * sin(i * 0.15)
                h = 33 + 19 * sin(i * 0.28)
                for j in [-1, 1]:
                    path(
                        [(x, y + 3), (x + 1, y + j * h * 0.67, x - 24, y + j * h)],
                        "876e43",
                        4,
                    )
                    path(
                        [(x, y), (x - 3, y + j * h * 0.64, x - 26, y + j * h)],
                        "f5e7c1",
                        3,
                    )
            path([(128, -6), (166, -38), (175, 19)], "ded1a3")
            line(134, -6, 167, -19, "856f48", 1.3)


@cache(3)
def bowlimg(kind):
    def f():
        with local(466, 436):
            bowlbase(kind)

    return pic(f, 970, 950)


def meal(s, t, d):
    desk(t)
    kind = {67: "grain", 92: "soup", 103: "bones"}[s]
    if s == 67:
        chapter("壹", "生存", True)
        side("仅剩的/一口干粮", d, "当明天的食物越来越少", True, 105, y=387)
    else:
        chapter("贰", "同行", True)
        side(
            "他们的碗里，/有一碗热汤。" if s == 92 else "他的碗里，/还剩下什么？",
            d,
            "《金色的鱼钩》  ·  课文改述",
            True,
            94,
            y=389,
        )
    with local(1320, 478, 1.035 + 0.006 * d, -9 + d * 0.38):
        put(bowlimg(kind), -466, -436)
        if s == 67:
            r = random.Random(566)
            q = fade(d, 1, 9)
            for j in range(204):
                a = r.uniform(0, pi * 2)
                k = r.random() ** 0.5 * (67 if j < 14 else 170)
                fadeout = unit(1 + (204 - j - 190 * q) / 6)
                if fadeout < 0.01:
                    continue
                with local(cos(a) * k, sin(a) * k * 0.92, 1, a * 510):
                    ellipse(0, 2, 13, 6, alpha("644629", fadeout))
                    ellipse(
                        0,
                        0,
                        13,
                        5.5,
                        alpha(
                            r.choice(["d3a662", "e4c17f", "d4a862", "c69953"]), fadeout
                        ),
                    )
                    line(-9, 0, 7, 0, alpha("926538", fadeout), 1.1)
        elif s == 92:
            for i in range(3):
                a = (t * 0.14 + i / 3) % 1
                ellipse(
                    0,
                    0,
                    111 + a * 174,
                    100 + a * 152,
                    alpha("ffedc8", 0.4 * (1 - a)),
                    2,
                )
    if s == 92:
        for j in range(12):
            p = (t * 0.17 + j * 0.0833) % 1
            x = 1218 + j * 20 + 34 * sin(t + j)
            y = 461 - p * 308
            path(
                [(x, y), (x - 68, y - 53, x + 67, y - 105, x + 10, y - 150)],
                alpha("fff2d5", 0.27 * (1 - p) * sin(pi * p)),
                4 + p * 12,
            )


def objects(s, t, d):
    if s in [12, 119, 156, 184]:
        listpage(s, t, d)
    elif s in [67, 92, 103]:
        meal(s, t, d)
    elif s in [79, 205]:
        hook(s, t, d)
    elif s == 162:
        experiment(t, d)
    elif s == 196:
        response(t, d)
    elif s == 224:
        credits(t, d)
    else:
        raise ValueError(s)


def hook(s, t, d):
    desk(t)
    end = s == 205
    if end:
        chapter("终", "长征精神", True)
        side("一口热汤，/一个明天。", d, "有些东西，值得用生命守护", True, 96, y=390)
    else:
        chapter("贰", "同行", True)
        side("一枚/金色的鱼钩", d, "课文故事改述", True, 107, y=390)
    k = 1 if end else fade(d, 6.5, 3.45)
    with local(1250, 444, 1.28 + 0.008 * d, -20 + 2.4 * cos(t * 1.23)):
        dot(
            60,
            9,
            375,
            radial(60, 9, 375, "f1ba5469" if end else "e7c98136", "d9874900"),
        )
        path([(0, -206), (-74, -463, 387, -132, 391, -521)], "edc887", 2.2)
        path([(0, -206), (-68, -471, 377, -129, 381, -526)], "f6c5818b", 1.3)
        col = "ffe095" if end or k == 1 else ("ed6d3c" if d > 5.8 else "e2dcbe")
        pts = [(0, -178), (0, 51)]
        x = 0
        y = 51
        for j in range(72):
            a = k * 3.29 * min(1, j / 61)
            x += 4.1 * sin(a)
            y += 4.1 * cos(a)
            pts.append((x, y))
        for off, w, colr in [
            (9, 13, "100e0c48"),
            (2, 10, "6c4d34"),
            (0, 7.5, col),
            (-1.5, 2.4, "fff4c4"),
        ]:
            with local(off, off):
                path(pts, colr, w)
                ellipse(0, -194, 8.7, 17.5, colr, w * 0.74)
        with local(x, y, 1, 180 - 188.5 * k):
            path([(-4, 1), (0, -28), (5, 2)], col)
        if k > 0.46:
            starX, starY = 0, 163 - 253 * fade(d, 8, 4)
            if end:
                starY = 147 - 293 * ease(d / 6)
            dot(starX, starY, 84, radial(starX, starY, 84, "ffe598b4", "ffb53900"))
            for j in range(4):
                with local(starX, starY, 1, j * 90):
                    path([(-5, 0), (0, -31 - 15 * sin(d * 2.5)), (5, 0)], "fff3be8b")


def experiment(t, d):
    desk(t)
    chapter("肆", "今天的选择", True)
    side("第十七次，/仍未成功。", d, "面对科研难题", True, 95, y=406)
    w, h = 733, 803
    with local(1332, 486, 1 + d * 0.0019, -3.2):
        page(w, h)
        txt("实验记录", 64, 87, 53, ink, 0, space=7)
        txt("17", 655, 85, 57, red, 4, 1)
        line(64, 151, w - 64, 151, "7e6045", 2)
        for j in range(17):
            x = 81 + j * 35.5
            line(x, 218, x, 564, "7e644632", 1.3)
        for j in range(11):
            y = 214 + j * 35
            line(81, y, 659, y, "7e644632", 1.3)
        line(81, 200, 81, 564, ink, 2)
        line(81, 564, 670, 564, ink, 2)
        points = [
            (81 + i * 35.5, y)
            for i, y in enumerate(
                [
                    491,
                    462,
                    445,
                    428,
                    435,
                    390,
                    374,
                    364,
                    336,
                    323,
                    293,
                    274,
                    280,
                    246,
                    269,
                    236,
                    503,
                ]
            )
        ]
        for i, (x, y) in enumerate(points):
            if d < 0.53 + i * 0.27:
                continue
            if i > 0:
                p = fade(d, 0.53 + i * 0.27, 0.26)
                x0, y0 = points[i - 1]
                line(
                    x0,
                    y0,
                    x0 + (x - x0) * p,
                    y0 + (y - y0) * p,
                    red if i == 16 else "365c53",
                    4,
                )
            if d > 0.72 + i * 0.27:
                dot(x, y, 9 if i == 16 else 6, red if i == 16 else "365c53")
        ring(649, 503, 34, 32, (d - 5.6) / 1.25)
        txt("保留原始数据，继续核查。", 78, 677, 42, red, 0, a=fade(d, 7.55, 1.4))
        brush(75, 728, 438, (d - 8.5) / 1.35)
    pencil(1734, 833, 14, 1.1)


def response(t, d):
    desk(t)
    w, h = 1574, 799
    with local(967, 486, 1 + d * 0.0022, -1.1):
        page(w, h)
        for j in range(9):
            line(110, 121 + j * 76, w - 110, 121 + j * 76, "a7724628")
        txt("请留给自己一个答案", w / 2, 120, 44, "754828", 1, 0.5, 1, 8)
        txt("我不愿划掉", 193, 292, 75, ink, 0)
        txt("明天，我会", 193, 474, 75, ink, 0)
        for y in [335, 518]:
            line(626, y, 1325, y, "81553d", 2)
        txt("给自己九秒钟", w / 2, 641, 28, "856044", 3, 0.5, 1, 6)
        line(526, 693, 1048, 693, "7f67485b", 2)
        line(526, 693, 526 + 522 * unit(d / 9), 693, red, 4)
        seal(1430, 660, 88)
        pencil(1261, 547, 36, 1.03)


def credits(t, d):
    rect(0, 0, W, H, radial(960, 468, 1021, "2d4339", "182d2b", "102426"))
    star(960, 174, 26, "cf4731")
    txt("一张生死清单", 960, 318, 92, iv, 0, 0.5, 1, 19)
    line(725, 419, 1195, 419, "d9b67e", 1.4)
    txt("长征精神", 960, 491, 40, gold, 1, 0.5, 1, 20)
    txt("延伸阅读", 960, 630, 27, "cfb78b", 2, 0.5, 1, 9)
    txt("《中国共产党历史》第一卷", 960, 696, 34, iv, 3, 0.5)
    txt("《金色的鱼钩》", 960, 756, 34, iv, 3, 0.5)
    txt("片中清单为课堂情境设计，历史场景为原创绘制。", 960, 898, 26, "d4c6ab", 2, 0.5)
