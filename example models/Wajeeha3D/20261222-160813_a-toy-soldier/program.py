import sand3d as s3d


def toy_soldier():
    base = s3d.at(turntable(), x=1, y=-2)
    body = s3d.at(torso(), x=1, y=-2, z=40)
    leg = s3d.at(leg_foot(), x=28, y=-2, z=0)
    twin = s3d.transform(s3d.copy(leg), mirror="x", x=2)
    gun = s3d.at(gun_mount(), x=1, y=46, z=25)
    return s3d.assembly("toy_soldier", base, body, leg, twin, gun)


def turntable(d=170, h=28, rim=9):
    solid = s3d.revolve(
        "base",
        s3d.poly(
            [
                (0, 0),
                (d / 2 - 5, 0),
                (d / 2, 6),
                (d / 2, 18),
                (d / 2 - 4, 23),
                (d / 2 - 12, h),
                (0, h),
            ]
        ),
    )
    s3d.material(solid, "plastic", color="#59a62b")
    ring = s3d.at(s3d.tube("rim", d=d - 8, d_in=d - 2 * rim - 7, h=4), z=h - 1)
    s3d.material(ring, "plastic", color="#256c20")
    return s3d.group("turntable", solid, ring)


def torso(w=68, d=62, h=96):
    solid = s3d.loft(
        "body",
        s3d.station(z=0, w=48, d=48, n=3),
        s3d.station(z=18, w=58, d=58, n=2.5),
        s3d.station(z=48, w=w, d=d, y=-2, n=2.5),
        s3d.station(z=68, w=60, d=58, y=-2, n=3),
        s3d.station(z=h - 10, w=48, d=48, n=3),
    )
    s3d.material(solid, "plastic", color="#59a62b")
    head_placed = s3d.at(head(), y=-1, z=87)
    arm = s3d.at(bent_arm(), x=40, y=-1, z=28.5)
    twin = s3d.transform(s3d.copy(arm), mirror="x")
    return s3d.group("torso", solid, head_placed, arm, twin)


def head(w=60, d=60, h=48):
    solid = s3d.loft(
        "head",
        s3d.station(z=0, w=42, d=42),
        s3d.station(z=15, w=w, d=d, y=-2),
        s3d.station(z=30, w=w - 2, d=d - 2, y=-2),
        s3d.station(z=h - 4, w=48, d=48, y=-2),
        s3d.station(z=h, w=26, d=26, y=-2),
    )
    s3d.material(solid, "plastic", color="#59a62b")
    face = s3d.at(s3d.box("face", w=28, d=4, h=18), y=-29, z=10)
    s3d.material(face, "plastic", color="#cbb72f")
    cap = s3d.at(s3d.cylinder("cap", d=26, h=5), x=-18, y=-2, z=h - 4, ry=-25)
    s3d.material(cap, "plastic", color="#cbb72f")
    twin = s3d.transform(s3d.copy(cap), mirror="x")
    return s3d.group("head", solid, face, cap, twin)


def bent_arm(w=40, d=28, h=65):
    solid = s3d.loft(
        "arm",
        s3d.station(z=8, w=18, d=22, x=7),
        s3d.station(z=28, w=20, d=d, x=4),
        s3d.station(z=45, w=22, d=26, x=-2),
        s3d.station(z=h - 8, w=18, d=20, x=-12),
    )
    s3d.material(solid, "plastic", color="#59a62b")
    hand = s3d.at(s3d.box("hand", w=14, d=22, h=12), x=10, z=2)
    s3d.material(hand, "plastic", color="#cbb72f")
    return s3d.group("bent_arm", solid, hand)


def leg_foot(w=28, d=46, h=50):
    foot = s3d.loft(
        "foot",
        s3d.station(z=0, w=w - 4, d=d - 6, n=3),
        s3d.station(z=10, w=w, d=d, n=2.5),
        s3d.station(z=22, w=w - 4, d=d - 8, x=-2),
    )
    s3d.material(foot, "plastic", color="#59a62b")
    shin = s3d.loft(
        "shin",
        s3d.station(z=18, w=18, d=20, x=-4),
        s3d.station(z=34, w=18, d=22, x=-6),
        s3d.station(z=h, w=22, d=26, x=-8),
    )
    s3d.material(shin, "plastic", color="#cbb72f")
    return s3d.group("leg_foot", foot, shin)


def gun_mount(w=40, d=58, h=66):
    solid = s3d.loft(
        "pedestal",
        s3d.station(z=0, w=w, d=d - 12, y=-8, n=3),
        s3d.station(z=24, w=w - 6, d=22, y=5, n=3),
        s3d.station(z=h - 8, w=26, d=20, y=1, n=3),
    )
    s3d.material(solid, "plastic", color="#59a62b")
    barrel = s3d.at(s3d.cylinder("barrel", d=18, h=48), y=-20, z=h - 12, rx=-90)
    s3d.material(barrel, "plastic", color="#cbb72f")
    collar = s3d.at(s3d.tube("collar", d=26, d_in=15, h=8), y=18, z=h - 12, rx=-90)
    s3d.material(collar, "plastic", color="#cbb72f")
    wing = s3d.at(s3d.box("wing", w=16, d=24, h=5), x=22, y=-8, z=25, ry=-15)
    s3d.material(wing, "plastic", color="#cbb72f")
    twin = s3d.transform(s3d.copy(wing), mirror="x")
    return s3d.group("gun_mount", solid, barrel, collar, wing, twin)
