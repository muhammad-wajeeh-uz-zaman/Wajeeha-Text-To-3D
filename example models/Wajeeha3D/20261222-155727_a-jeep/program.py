import sand3d as s3d


def jeep():
    base = s3d.at(chassis(), y=-20, z=450)
    fw = s3d.at(front_wheel(), x=865, y=-915, z=10)
    rw = s3d.at(rear_wheel(), x=865, y=785, z=10)
    ff = s3d.at(front_fender(), x=825, y=-845, z=695)
    rf = s3d.at(rear_fender(), x=825, y=650, z=725)
    tub = s3d.at(cabin_tub(), y=180, z=665)
    seat = s3d.at(front_seat(), x=345, y=190, z=865)
    dash = s3d.at(dashboard(), y=-275, z=1000)
    bumper = s3d.at(front_bumper(), y=-1300, z=525)
    tail = s3d.at(rear_bumper(), y=1260, z=545)
    spare = s3d.at(spare_wheel(), x=-285, y=1390, z=725)
    return s3d.assembly(
        "jeep",
        base,
        fw,
        s3d.transform(s3d.copy(fw), mirror="x"),
        rw,
        s3d.transform(s3d.copy(rw), mirror="x"),
        ff,
        s3d.transform(s3d.copy(ff), mirror="x"),
        rf,
        s3d.transform(s3d.copy(rf), mirror="x"),
        tub,
        seat,
        s3d.transform(s3d.copy(seat), mirror="x"),
        dash,
        bumper,
        tail,
        spare,
    )


def chassis(w=1500, d=2600, h=420, rail=85):
    beam = s3d.at(s3d.box("frame_rail", w=rail, d=d, h=h / 2), x=w / 4)
    twin = s3d.transform(s3d.copy(beam), mirror="x")
    floor = s3d.at(s3d.box("floor", w=1050, d=1150, h=65), y=180, z=390)
    axle = s3d.at(s3d.cylinder("axle", d=85, h=1750), x=-875, y=-895, z=205, ry=90)
    rear = s3d.transform(s3d.copy(axle), y=1680)
    diff = s3d.at(s3d.sphere("differential", d=300), y=780, z=45)
    shaft = s3d.wire("driveshaft", path=[(0, -895, 205), (0, 780, 160)], d=65)
    for ob in [beam, twin, floor, axle, rear, diff, shaft]:
        s3d.material(ob, "painted_metal", color="#4c594b")
    return s3d.group("chassis", beam, twin, floor, axle, rear, diff, shaft)


def front_wheel(w=280, d=910):
    tire = wheel_shape(w=w, d=d)
    rim = s3d.at(s3d.tube("rim", d=560, d_in=420, h=35), x=w / 2 - 25, z=d / 2, ry=90)
    hub = s3d.at(s3d.cylinder("hub", d=180, h=65), x=w / 2 - 45, z=d / 2, ry=90)
    spoke = s3d.box("spoke", w=45, d=260, h=25)
    spokes = s3d.at(spoke, on=s3d.ring(n=8, r=145), z=w / 2 - 15)
    spokes = s3d.transform(spokes, ry=90, z=d / 2)
    for ob in [rim, hub, spokes]:
        s3d.material(ob, "painted_metal", color="#bca64c")
    return s3d.group("front_wheel", tire, rim, hub, spokes)


def wheel_shape(w=280, d=910):
    tire = s3d.tube("tire", d=d, d_in=510, h=w)
    s3d.fillet(tire, r=45)
    tire = s3d.at(tire, x=-w / 2, z=d / 2, ry=90)
    s3d.material(tire, "rubber", color="#262827")
    return tire


def rear_wheel(w=280, d=910):
    tire = wheel_shape(w=w, d=d)
    rim = s3d.at(s3d.tube("rim", d=560, d_in=420, h=35), x=w / 2 - 25, z=d / 2, ry=90)
    hub = s3d.at(s3d.cylinder("hub", d=180, h=65), x=w / 2 - 45, z=d / 2, ry=90)
    spoke = s3d.box("spoke", w=45, d=260, h=25)
    spokes = s3d.at(spoke, on=s3d.ring(n=8, r=145), z=w / 2 - 15)
    spokes = s3d.transform(spokes, ry=90, z=d / 2)
    for ob in [rim, hub, spokes]:
        s3d.material(ob, "painted_metal", color="#bca64c")
    return s3d.group("rear_wheel", tire, rim, hub, spokes)


def front_fender(w=350, d=1250, h=470, t=45):
    profile = s3d.poly(
        [
            (-600, 180),
            (-490, 400),
            (180, 420),
            (360, 270),
            (550, 100),
            (550, 55),
            (335, 225),
            (165, 375),
            (-465, 355),
            (-585, 155),
        ]
    )
    solid = s3d.at(s3d.extrude("fender", profile, h=w), x=-w / 2, rx=90, rz=90)
    s3d.material(solid, "painted_metal", color="#cbb54b")
    lamp = s3d.at(s3d.cylinder("headlamp", d=185, h=65), y=-525, z=365, rx=90)
    s3d.material(lamp, "glass", color="#dedbb0")
    return s3d.group("front_fender", solid, lamp)


def rear_fender(w=350, d=1180, h=420, t=45):
    profile = s3d.poly(
        [
            (-600, 170),
            (-490, 390),
            (260, 400),
            (480, 260),
            (580, 80),
            (545, 55),
            (445, 215),
            (235, 355),
            (-470, 350),
            (-565, 145),
        ]
    )
    solid = s3d.at(s3d.extrude("fender", profile, h=w), x=-w / 2, rx=90, rz=90)
    s3d.material(solid, "painted_metal", color="#cbb54b")
    return s3d.group("rear_fender", solid)


def cabin_tub(w=1660, d=1780, h=650, t=45):
    floor = s3d.box("floor", w=w - 160, d=d, h=65)
    side = s3d.loft(
        "side_panel",
        s3d.station(z=80, w=t, d=d - 100, x=w / 2 - 95, n=4),
        s3d.station(z=h - 60, w=t, d=d - 180, x=w / 2 - 85, y=60, n=4),
    )
    twin = s3d.transform(s3d.copy(side), mirror="x")
    back = s3d.loft(
        "rear_panel",
        s3d.station(z=70, w=w - 180, d=t, y=d / 2 - 65, n=4),
        s3d.station(z=h - 60, w=w - 220, d=t, y=d / 2 - 65, n=4),
    )
    for ob in [floor, side, twin, back]:
        s3d.material(ob, "painted_metal", color="#cbb54b")
    wind = s3d.at(s3d.box("windshield", w=w - 200, d=35, h=480), y=-760, z=310, rx=-25)
    s3d.material(wind, "glass", color="#303c40")
    rail = s3d.at(s3d.box("windshield_rail", w=w - 160, d=65, h=65), y=-790, z=580)
    s3d.material(rail, "painted_metal", color="#cbb54b")
    return s3d.group("cabin_tub", floor, side, twin, back, wind, rail)


def front_seat(w=470, d=650, h=650):
    cushion = s3d.at(s3d.box("cushion", w=w, d=510, h=125), y=-80, z=90)
    s3d.fillet(cushion, r=45)
    back = s3d.loft(
        "backrest",
        s3d.station(z=160, w=w - 60, d=100, y=120, n=4),
        s3d.station(z=h, w=w - 150, d=85, y=220, n=4),
    )
    support = s3d.at(s3d.box("seat_base", w=w - 60, d=420, h=95), y=-70, z=0)
    for ob in [cushion, back, support]:
        s3d.material(ob, "leather", color="#bda16a")
    return s3d.group("front_seat", cushion, back, support)


def dashboard(w=1450, d=260, h=480):
    solid = s3d.loft(
        "dashboard",
        s3d.station(z=-170, w=w - 160, d=90, y=65, n=4),
        s3d.station(z=h / 2, w=w, d=d, y=0, n=4),
        s3d.station(z=h, w=w - 80, d=100, y=70, n=4),
    )
    s3d.material(solid, "painted_metal", color="#cbb54b")
    wheel = s3d.at(s3d.torus("steering_wheel", d=360, d_wire=25), x=380, y=170, z=360, rx=25)
    column = s3d.wire("column", path=[(380, -80, 0), (380, 140, 360)], d=35)
    s3d.material(wheel, "rubber", color="#20272a")
    s3d.material(column, "steel", color="#69706b")
    return s3d.group("dashboard", solid, wheel, column)


def front_bumper(w=1850, d=240, h=260):
    bar = s3d.at(s3d.box("bumper", w=w, d=95, h=130), y=-35, z=75)
    s3d.fillet(bar, r=25)
    guard = s3d.wire(
        "guard",
        path=[(-420, -65, 80), (-390, -115, 360), (390, -115, 360), (420, -65, 80)],
        d=45,
    )
    s3d.material(bar, "painted_metal", color="#cbb54b")
    s3d.material(guard, "steel", color="#777f79")
    return s3d.group("front_bumper", bar, guard)


def rear_bumper(w=1860, d=240, h=260):
    bar = s3d.at(s3d.box("bumper", w=w, d=100, h=150), y=-35, z=70)
    s3d.fillet(bar, r=25)
    guard = s3d.wire(
        "guard", path=[(-460, 65, 80), (-400, 95, 410), (400, 95, 410), (460, 65, 80)], d=45
    )
    s3d.material(bar, "painted_metal", color="#cbb54b")
    s3d.material(guard, "steel", color="#777f79")
    return s3d.group("rear_bumper", bar, guard)


def spare_wheel(w=860, d=260):
    tire = s3d.tube("spare_tire", d=w, d_in=480, h=d)
    s3d.fillet(tire, r=45)
    tire = s3d.at(tire, y=d / 2, z=w / 2, rx=90)
    rim = s3d.at(s3d.tube("spare_rim", d=510, d_in=360, h=45), y=d / 2 - 20, z=w / 2, rx=90)
    hub = s3d.at(s3d.cylinder("spare_hub", d=180, h=65), y=d / 2 - 25, z=w / 2, rx=90)
    spoke = s3d.box("spare_spoke", w=45, d=30, h=220)
    spokes = s3d.at(spoke, on=s3d.ring(n=6, r=145), z=-110)
    spokes = s3d.transform(spokes, rx=90, y=d / 2 - 25, z=w / 2)
    for ob in [tire, rim, hub, spokes]:
        s3d.material(ob, "rubber", color="#262827")
    return s3d.group("spare_wheel", tire, rim, hub, spokes)
