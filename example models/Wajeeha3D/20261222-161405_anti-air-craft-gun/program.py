import sand3d as s3d


def air_craft():
    body = s3d.at(receiver(), x=-20, y=15, z=68)
    barrel = s3d.at(barrel_cluster(), x=-20, y=-247, z=90)
    grip = s3d.at(rear_grip(), x=-20, y=222, z=-10)
    guard = s3d.at(trigger_guard(), x=-20, y=86, z=25.5)
    stock = s3d.at(shoulder_stock(), x=-20, y=347, z=29)
    return s3d.assembly("air_craft", body, barrel, grip, guard, stock)


def receiver(w=86, d=350, h=112, rail_w=28, rail_h=22):
    core = s3d.body(
        "housing",
        plan=[(-d / 2, w * 0.7), (-d / 3, w), (d / 4, w), (d / 2, w * 0.65)],
        top=[(-d / 2, h * 0.8), (0, h), (d / 2, h * 0.7)],
        bottom=18,
        n=3,
    )
    s3d.material(core, "painted_metal", color="#4c956b")
    rail = s3d.at(s3d.box("side_rail", w=rail_w, d=d * 0.85, h=rail_h), x=58, y=-25, z=32)
    s3d.material(rail, "painted_metal", color="#4c956b")
    twin = s3d.transform(s3d.copy(rail), mirror="x")
    spine = s3d.at(s3d.box("top_ridge", w=28, d=d * 0.65, h=18), y=-45, z=96)
    s3d.material(spine, "painted_metal", color="#4c956b")
    bridge = s3d.at(s3d.box("rear_bridge", w=76, d=65, h=65), y=125, z=28)
    s3d.material(bridge, "painted_metal", color="#4c956b")
    return s3d.group("receiver", core, rail, twin, spine, bridge)


def barrel_cluster(w=108, d=376, h=102, bore=28, pitch=58):
    tube = s3d.tube("barrel", d=bore + 8, d_in=bore - 6, h=d)
    s3d.material(tube, "painted_metal", color="#4c956b")
    tubes = s3d.at(tube, on=s3d.grid(nx=2, px=pitch), y=d / 2, z=h * 0.6, rx=90)
    collar = s3d.tube("muzzle_collar", d=bore + 24, d_in=bore - 6, h=18)
    s3d.material(collar, "painted_metal", color="#4c956b")
    collars = s3d.at(collar, on=s3d.grid(nx=2, px=pitch), y=-d / 2 + 18, z=h * 0.6, rx=90)
    rod = s3d.cylinder("lower_rod", d=14, h=d * 0.85)
    s3d.material(rod, "painted_metal", color="#4c956b")
    rods = s3d.at(rod, on=s3d.grid(nx=2, px=pitch), y=d / 2, z=18, rx=90)
    block = s3d.at(s3d.box("lower_mount", w=76, d=65, h=48), y=110, z=-18)
    s3d.material(block, "painted_metal", color="#4c956b")
    return s3d.group("barrel_cluster", tubes, collars, rods, block)


def rear_grip(w=42, d=170, h=180):
    grip = s3d.loft(
        "grip",
        s3d.station(z=0, w=w * 0.6, d=55, y=35, n=3),
        s3d.station(z=h * 0.2, w=w * 0.8, d=65, y=28, n=3),
        s3d.station(z=h * 0.7, w=w, d=85, y=-12, n=3),
        s3d.station(z=h, w=w * 0.8, d=90, y=-25, n=3),
    )
    s3d.material(grip, "rubber", color="#4c956b")
    cap = s3d.at(s3d.box("grip_cap", w=w + 12, d=85, h=22), y=28, z=12)
    s3d.material(cap, "rubber", color="#4c956b")
    return s3d.group("rear_grip", grip, cap)


def trigger_guard(w=28, d=105, h=75):
    guard = s3d.wire(
        "guard",
        path=[(0, -d / 2, h), (0, -d * 0.4, 18), (0, 20, 18), (0, d / 2, h)],
        d=9,
        fillet=15,
    )
    s3d.material(guard, "painted_metal", color="#4c956b")
    trigger = s3d.wire("trigger", path=[(0, -18, h), (0, -8, 35), (0, 12, 25)], d=7)
    s3d.material(trigger, "painted_metal", color="#4c956b")
    return s3d.group("trigger_guard", guard, trigger)


def shoulder_stock(w=86, d=280, h=146):
    stock = s3d.body(
        "stock",
        plan=[(-d / 2, w * 0.5), (-70, w * 0.6), (55, w), (d / 2, w * 0.8)],
        top=[(-d / 2, 95), (-45, 85), (35, 105), (d / 2, 78)],
        bottom=[(-d / 2, 38), (0, 25), (d / 2, 0)],
        n=3,
    )
    s3d.material(stock, "plastic", color="#4c956b")
    pad = s3d.at(s3d.box("butt_pad", w=w + 8, d=18, h=78), y=d / 2 - 9, z=0)
    s3d.material(pad, "rubber", color="#4c956b")
    brace = s3d.wire(
        "brace", path=[(-w * 0.3, -105, 85), (-w * 0.3, 25, 125), (0, 75, 125)], d=9
    )
    s3d.material(brace, "painted_metal", color="#4c956b")
    twin = s3d.transform(s3d.copy(brace), mirror="x")
    return s3d.group("shoulder_stock", stock, pad, brace, twin)
