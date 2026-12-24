import sand3d as s3d


def tank():
    hull_placed = s3d.at(hull(), y=20, z=450)
    track_band_placed = s3d.at(track_band(), x=1160, y=-80, z=10)
    track_band_image = s3d.transform(s3d.copy(track_band_placed), mirror="x")
    turret_placed = s3d.at(turret(), y=240, z=1575)
    return s3d.assembly("tank", hull_placed, track_band_placed, track_band_image, turret_placed)


def hull(w=2680, d=5150, h=1220):
    solid = s3d.body(
        "armour",
        plan=[(-d / 2, 1800), (-2100, w), (1900, w), (d / 2, 2250)],
        top=[(-d / 2, 450), (-1800, 1000), (0, h), (1600, 1150), (d / 2, 760)],
        bottom=[(-d / 2, 320), (-2000, 55), (1800, 55), (d / 2, 480)],
        n=8,
    )
    s3d.material(solid, "painted_metal", color="#6c795b")
    deck = s3d.at(s3d.box("engine_deck", w=1800, d=1250, h=240), y=-1650, z=960)
    s3d.material(deck, "painted_metal", color="#6c795b")
    return s3d.group("hull_group", solid, deck)


def track_band(w=580, d=4860, h=1260):
    outline = s3d.poly(
        [
            (-d / 2, 750),
            (-2150, 1080),
            (1950, 1160),
            (2250, 850),
            (2050, 350),
            (1450, 60),
            (-1750, 60),
            (-2250, 360),
        ],
        fillet=180,
    )
    solid = s3d.extrude("track", outline, h=w)
    tool = s3d.at(s3d.extrude("opening", s3d.offset(outline, t=-100), h=w + 2), z=-1)
    solid = s3d.cut(solid, tool)
    solid = s3d.at(solid, rx=90, rz=90, x=-w / 2)
    s3d.material(solid, "steel", color="#565b4c")
    wheels = []
    for y, z, diam in [(-1580, 575, 820), (-350, 590, 650), (1280, 650, 650)]:
        wheel = s3d.at(s3d.cylinder("road_wheel", d=diam, h=360), ry=90, x=-240, y=y, z=z)
        s3d.material(wheel, "painted_metal", color="#6c795b")
        hub = s3d.at(s3d.cylinder("hub", d=diam / 3, h=380), ry=90, x=-240, y=y, z=z)
        s3d.material(hub, "steel", color="#676b5c")
        wheels.extend([wheel, hub])
    return s3d.group("track_band_group", solid, *wheels)


def turret(w=1950, d=2450, h=850):
    solid = s3d.loft(
        "turret_armour",
        s3d.station(z=180, w=w, d=d, y=-100, n=2.6),
        s3d.station(z=470, w=1850, d=2200, y=-100, n=2.6),
        s3d.station(z=650, w=1650, d=1850, y=-120, n=2.6),
    )
    s3d.material(solid, "painted_metal", color="#6c795b")
    hatch = s3d.at(s3d.cylinder("hatch", d=650, h=85), x=-350, y=180, z=680)
    s3d.material(hatch, "painted_metal", color="#6c795b")
    gun_placed = s3d.at(gun(), y=2410, z=225)
    antenna_placed = s3d.at(antenna(), x=-485, y=-660, z=665)
    return s3d.group("turret_group", solid, hatch, gun_placed, antenna_placed)


def gun(w=620, d=3160, h=490):
    barrel = s3d.at(s3d.cylinder("barrel", d=185, h=d), rx=-90, y=-d / 2, z=h / 2)
    s3d.material(barrel, "painted_metal", color="#6c795b")
    sleeve = s3d.at(s3d.cylinder("sleeve", d=245, h=850), rx=-90, y=-d / 2, z=h / 2)
    s3d.material(sleeve, "painted_metal", color="#6c795b")
    muzzle = s3d.tube("muzzle", d=215, d_in=115, h=420)
    muzzle = s3d.at(muzzle, rx=-90, y=d / 2 - 420, z=h / 2)
    s3d.material(muzzle, "steel", color="#4c5048")
    mantlet = s3d.at(s3d.box("mantlet", w=w, d=420, h=360), y=-d / 2 + 100, z=(h - 360) / 2)
    s3d.material(mantlet, "painted_metal", color="#6c795b")
    return s3d.group("gun_group", barrel, sleeve, muzzle, mantlet)


def antenna(w=85, d=110, h=1420):
    base = s3d.cylinder("socket", d=w, h=160)
    rod = s3d.at(s3d.cone("aerial", d=24, h=h - 140, d2=8), z=140)
    s3d.material(base, "painted_metal", color="#6c795b")
    s3d.material(rod, "steel", color="#565b4c")
    return s3d.group("antenna_group", base, rod)
