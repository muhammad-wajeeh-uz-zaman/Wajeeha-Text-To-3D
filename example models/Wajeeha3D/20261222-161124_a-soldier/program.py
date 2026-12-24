import sand3d as s3d


def gun_sculpture():
    base = s3d.at(pedestal(), x=10, y=-2)
    body = s3d.at(upright_body(), x=10, y=-5, z=480)
    return s3d.assembly("gun_sculpture", base, body)


def pedestal(w=960, d=960, h=520, rim=48, drum=760):
    foot = s3d.extrude("foot", s3d.polygon(n=12, d=w), h=rim)
    step = s3d.at(s3d.extrude("step", s3d.polygon(n=12, d=850), h=65), z=rim - 4)
    drum_ob = s3d.at(s3d.extrude("drum", s3d.polygon(n=16, d=drum), h=290), z=85)
    shoulder = s3d.at(s3d.cone("shoulder", d=790, d2=650, h=65), z=365)
    neck = s3d.at(s3d.cylinder("neck", d=480, h=h - 420), z=420)
    solid = s3d.join(foot, step, drum_ob, shoulder, neck)
    s3d.material(solid, "painted_metal", color="#59a14c")
    return s3d.group("pedestal", solid)


def upright_body(w=280, d=650, h=720):
    solid = s3d.loft(
        "body",
        s3d.station(z=0, w=w, d=d - 40, n=4),
        s3d.station(z=160, w=w, d=d, y=-25, n=4),
        s3d.station(z=420, w=w, d=d - 60, y=25, n=4),
        s3d.station(z=h, w=w - 30, d=260, y=80, n=4),
    )
    s3d.material(solid, "painted_metal", color="#59a14c")
    barrel_placed = s3d.at(barrel(), x=-10, y=-275, z=460)
    rear_block_placed = s3d.at(rear_block(), y=285, z=10)
    bent_support_placed = s3d.at(bent_support(), x=190, y=165, z=-10)
    bent_support_image = s3d.transform(s3d.copy(bent_support_placed), mirror="x")
    return s3d.group(
        "upright_body",
        solid,
        barrel_placed,
        rear_block_placed,
        bent_support_placed,
        bent_support_image,
    )


def barrel(w=180, d=650, h=270, bore=48):
    tube = s3d.at(s3d.cylinder("barrel", d=95, h=d), y=-d / 2, z=h * 0.6, rx=-90)
    muzzle = s3d.at(s3d.tube("muzzle", d=w, d_in=bore, h=145), y=-d / 2, z=h * 0.6, rx=-90)
    breech = s3d.at(s3d.box("breech", w=125, d=210, h=155), y=d / 2 - 80, z=45)
    rod = s3d.at(s3d.cylinder("lower_rod", d=28, h=460), x=-75, y=-160, z=25, rx=-90)
    twin = s3d.transform(s3d.copy(rod), mirror="x")
    solid = s3d.join(tube, muzzle, breech, rod, twin)
    s3d.material(solid, "painted_metal", color="#4c852e")
    return s3d.group("barrel", solid)


def rear_block(w=190, d=260, h=650):
    solid = s3d.loft(
        "stock",
        s3d.station(z=0, w=w, d=d, y=-35, n=4),
        s3d.station(z=h * 0.6, w=w - 25, d=d - 30, y=-15, n=4),
        s3d.station(z=h, w=w - 25, d=d - 40, y=-25, n=4),
    )
    s3d.material(solid, "painted_metal", color="#59a14c")
    cap = s3d.at(s3d.box("cap", w=w + 15, d=d - 20, h=65), y=-25, z=h - 65)
    s3d.material(cap, "painted_metal", color="#4c852e")
    return s3d.group("rear_block", solid, cap)


def bent_support(w=170, d=390, h=390):
    solid = s3d.wire(
        "support", path=[(-60, -145, 280), (-20, -60, 80), (25, 65, 75), (45, 145, 220)], d=38
    )
    s3d.material(solid, "painted_metal", color="#4c852e")
    foot = s3d.at(s3d.box("support_foot", w=95, d=110, h=35), x=25, y=65)
    s3d.material(foot, "painted_metal", color="#4c852e")
    return s3d.group("bent_support", solid, foot)
