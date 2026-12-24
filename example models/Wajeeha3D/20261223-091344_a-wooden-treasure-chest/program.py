import sand3d as s3d


def chest():
    body = s3d.at(chest_body(), x=10, y=-25)
    lid = s3d.at(barrel_lid(), x=10, y=-25, z=286)
    band = s3d.at(wrapping_band(), x=-149, y=-25, z=7)
    twin = s3d.transform(s3d.copy(band), mirror="x", x=20)
    latch = s3d.at(front_latch(), x=10, y=186, z=105)
    return s3d.assembly("chest", body, lid, band, twin, latch)


def chest_body(w=490, d=350, h=290, rail=28, post=48):
    wood = s3d.loft(
        "wood",
        s3d.station(z=18, w=w - 20, d=d - 26, n=16),
        s3d.station(z=h / 2, w=w - 24, d=d - 30, y=-5, n=16),
        s3d.station(z=h, w=w - 18, d=d - 18, n=16),
    )
    s3d.material(wood, "oak", color="#794c2b")
    bottom = s3d.extrude("bottom_rail", s3d.rect(w=w + 10, d=d, r=12), h=rail)
    top = s3d.at(s3d.box("rim", w=w + 8, d=d + 10, h=rail), z=h - rail)
    posts = s3d.at(
        s3d.box("corner", w=post, d=42, h=h), on=s3d.grid(nx=2, ny=2, px=w - post, py=d - 42)
    )
    for ob in [bottom, top, posts]:
        s3d.material(ob, "painted_metal", color="#514b40")
    return s3d.group("chest_body", wood, bottom, top, posts)


def barrel_lid(w=468, d=326, h=146):
    profile = s3d.poly(
        [
            (-d / 2, 0),
            (d / 2, 0),
            (d / 2, 51),
            s3d.spline(
                [
                    (d / 2, 51),
                    (145, 86),
                    (95, 125),
                    (0, h),
                    (-95, 125),
                    (-145, 86),
                    (-d / 2, 51),
                ]
            ),
        ]
    )
    solid = s3d.at(s3d.extrude("lid", profile, h=w), x=-w / 2, rx=90, rz=90)
    s3d.material(solid, "oak", color="#8c562e")
    edge_rim_placed = s3d.at(edge_rim(), x=-217, z=-4)
    edge_rim_image = s3d.transform(s3d.copy(edge_rim_placed), mirror="x")
    return s3d.group("barrel_lid", solid, edge_rim_placed, edge_rim_image)


def edge_rim(w=58, d=360, h=142, t=22):
    outline = s3d.poly(
        [
            (-d / 2, 0),
            (d / 2, 0),
            (d / 2, 55),
            s3d.spline([(d / 2, 55), (145, 98), (85, 126), (0, h), (-85, 126), (-145, 98), (-d / 2, 55)]),
        ]
    )
    rim = s3d.at(s3d.extrude("end_rim", outline, h=w), x=-w / 2, rx=90, rz=90)
    inner = s3d.poly(
        [
            (-145, 38),
            (145, 38),
            (145, 67),
            s3d.spline([(145, 67), (95, 102), (0, 116), (-95, 102), (-145, 67)]),
        ]
    )
    tool = s3d.at(s3d.extrude("opening", inner, h=w + 2), x=-w / 2 - 1, rx=90, rz=90)
    rim = s3d.cut(rim, tool)
    s3d.material(rim, "painted_metal", color="#655b48")
    return s3d.group("edge_rim", rim)


def wrapping_band(w=48, d=372, h=310, t=16):
    outline = s3d.poly(
        [
            (-d / 2, 0),
            (d / 2, 0),
            (d / 2, 225),
            s3d.spline([(d / 2, 225), (165, 275), (85, h), (-85, h), (-165, 275), (-d / 2, 225)]),
        ]
    )
    band = s3d.extrude("band", outline, h=w)
    inner = s3d.poly(
        [
            (-d / 2 + t, -t),
            (d / 2 - t, -t),
            (d / 2 - t, 210),
            s3d.spline([(d / 2 - t, 210), (145, 250), (80, h - t), (-80, h - t), (-145, 250)]),
            (-d / 2 + t, 210),
        ]
    )
    tool = s3d.at(s3d.extrude("inside", inner, h=w + 2), z=-1)
    band = s3d.cut(band, tool)
    band = s3d.at(band, x=-w / 2, rx=90, rz=90)
    s3d.material(band, "painted_metal", color="#4c5048")
    return s3d.group("wrapping_band", band)


def front_latch(w=116, d=28, h=176):
    plate = s3d.extrude("lock_plate", s3d.rect(w=w, d=h * 0.65, r=24), h=d / 2)
    plate = s3d.at(plate, y=-d / 2, z=h * 0.4, rx=-90)
    s3d.material(plate, "brass", color="#b88a26")
    strap = s3d.wire(
        "hasp",
        path=[(-25, 0, 15), (-28, 8, 75), (-22, 10, 125), (22, 10, 125), (28, 8, 75), (25, 0, 15)],
        d=12,
        fillet=12,
    )
    s3d.material(strap, "steel", color="#696b60")
    ring = s3d.at(s3d.torus("lock_ring", d=48, d_wire=9), y=18, z=72, rx=90)
    s3d.material(ring, "brass", color="#c5a046")
    return s3d.group("front_latch", plate, strap, ring)
