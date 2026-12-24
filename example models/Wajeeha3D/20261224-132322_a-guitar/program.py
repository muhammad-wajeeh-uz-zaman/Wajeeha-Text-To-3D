import sand3d as s3d


def guitar():
    body_placed = s3d.at(body(), x=-2, y=48, z=-160)
    neck_placed = s3d.at(neck(), x=-2, y=-205, z=79)
    bridge_placed = s3d.at(bridge(), x=-2, y=137, z=-28.5)
    strings_placed = s3d.at(strings(), x=-2, y=-164, z=18)
    return s3d.assembly("guitar", body_placed, neck_placed, bridge_placed, strings_placed)


def body(w=407.5, d=496, h=80, wall=12, hole_d=125):
    half = s3d.spline(
        [
            (0, -248),
            (135, -218),
            (w / 2, -130),
            (185, -45),
            (119, 65),
            (142, 155),
            (120, 211),
            (0, 248),
        ]
    )
    outline = s3d.mirror(s3d.poly([(0, -248), half, (0, 248)]), flip="x")
    solid = s3d.extrude("body", outline, h=h)
    s3d.material(solid, "painted_metal", color="#ff5c00")
    rim = s3d.at(s3d.extrude("binding", outline, h=4), z=h - 4)
    s3d.material(rim, "plastic", color="#161616")
    inside = s3d.at(s3d.extrude("soundboard", s3d.offset(outline, t=-wall), h=2), z=h - 1)
    s3d.material(inside, "painted_metal", color="#ff8c00")
    s3d.hole(inside, d=hole_d, on=(0, -55))
    s3d.hole(solid, d=hole_d, on=(0, -55), depth=h / 2)
    return s3d.group("body_group", solid, rim, inside)


def neck(w=68, d=470, h=28, tip_w=49):
    solid = s3d.loft("neck", s3d.station(z=0, w=w, d=h, n=3), s3d.station(z=d, w=tip_w, d=18, n=3))
    solid = s3d.at(solid, y=d / 2, z=h / 2, rx=90)
    s3d.material(solid, "wood" if False else "walnut", color="#c67a45")
    board = s3d.loft(
        "fingerboard",
        s3d.station(z=-210, w=w, d=5, y=18, n=4),
        s3d.station(z=d / 2, w=tip_w, d=6, y=18, n=4),
    )
    board = s3d.at(board, z=h - 3, rx=90)
    s3d.material(board, "plastic", color="#161616")
    frets = []
    for i in range(22):
        y = -185 + d * (1 - 2 ** (-i / 12))
        width = w + (tip_w - w) * (y + 210) / d
        bar = s3d.at(s3d.box("fret", w=width, d=1.5, h=2), y=y, z=h + 2)
        s3d.material(bar, "brass", color="#e7c64a")
        frets.append(bar)
    head_placed = s3d.at(head(), x=-1, y=-280, z=-29.5)
    return s3d.group("neck_group", solid, board, *frets, head_placed)


def head(w=86, d=146, h=22):
    profile = s3d.spline(
        [
            (-18, 73),
            (-39, 42),
            (-w / 2, -25),
            (-30, -65),
            (0, -73),
            (30, -65),
            (w / 2, -25),
            (39, 42),
            (18, 73),
        ],
        closed=True,
    )
    solid = s3d.extrude("head", profile, h=h)
    s3d.material(solid, "painted_metal", color="#ff2b00")
    tuning_pegs_placed = s3d.at(tuning_pegs(), x=45, y=-1, z=-6.5)
    tuning_pegs_image = s3d.transform(s3d.copy(tuning_pegs_placed), mirror="x", x=2)
    return s3d.group("head_group", solid, tuning_pegs_placed, tuning_pegs_image)


def tuning_pegs(w=24, d=86, h=30):
    pieces = []
    for y in [-27, 15, 39]:
        shaft = s3d.at(s3d.cylinder("shaft", d=5, h=w), x=-w / 2, y=y, z=h / 2, ry=90)
        button = s3d.at(s3d.sphere("button", d=16), x=4, y=y, z=h / 2 - 8)
        s3d.material(shaft, "brass", color="#e7c64a")
        s3d.material(button, "painted_metal", color="#ffdc00")
        pieces.extend([shaft, button])
    return s3d.group("tuning_pegs_group", *pieces)


def bridge(w=158, d=32, h=47):
    solid = s3d.box("bridge", w=w, d=16, h=20)
    s3d.material(solid, "plastic", color="#4c4c4c")
    saddle = s3d.at(s3d.box("saddle", w=85, d=6, h=9), y=5, z=18)
    s3d.material(saddle, "ceramic", color="#e7e7e7")
    return s3d.group("bridge_group", solid, saddle)


def strings(w=54, d=750, h=26):
    pieces = []
    for i in range(4):
        x = (i - 1.5) * w / 3
        wire = s3d.wire("string", path=[(x, 365, 8), (x * 0.7, -280, 20), (x, -365, 2)], d=1)
        s3d.material(wire, "brass", color="#e7c64a")
        pieces.append(wire)
    return s3d.group("strings_group", *pieces)
