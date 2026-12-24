import sand3d as s3d


def ambulance():
    body = s3d.at(van_body(), y=-20, z=450)
    fw = s3d.at(front_wheel(), x=1060, y=-1180, z=75)
    rw = s3d.at(rear_wheel(), x=1060, y=1190, z=75)
    fa = s3d.at(front_arch(), x=1120, y=-1180, z=465)
    ra = s3d.at(rear_arch(), x=1120, y=1190, z=465)
    fb = s3d.at(front_bumper(), y=-1790, z=405)
    rb = s3d.at(rear_bumper(), y=1800, z=425)
    glass = s3d.at(windshield(), y=-865, z=1500)
    cab = s3d.at(cab_window(), x=975, y=-650, z=1325)
    mi = s3d.at(mirror(), x=1240, y=-825, z=1565)
    return s3d.assembly(
        "ambulance",
        body,
        fw,
        s3d.transform(s3d.copy(fw), mirror="x"),
        rw,
        s3d.transform(s3d.copy(rw), mirror="x"),
        fa,
        s3d.transform(s3d.copy(fa), mirror="x"),
        ra,
        s3d.transform(s3d.copy(ra), mirror="x"),
        fb,
        rb,
        glass,
        cab,
        s3d.transform(s3d.copy(cab), mirror="x"),
        mi,
        s3d.transform(s3d.copy(mi), mirror="x"),
    )


def van_body(w=2180, d=3650, h=1940):
    sections = [
        body_section(w=w - 180, d=d - 100, z=0, y=-50),
        body_section(w=w, d=d, z=650, y=0),
        body_section(w=2040, d=3170, z=1170, y=180),
        body_section(w=1900, d=2860, z=1740, y=260),
        body_section(w=1750, d=2660, z=1880, y=300),
        body_section(w=1450, d=2480, z=h, y=330),
    ]
    panels = [s3d.loft("body_panel", a, b) for a, b in zip(sections[:-1], sections[1:])]
    ob = s3d.join(panels[0], panels[1:])
    s3d.material(ob, "painted_metal", color="#c4cecf")
    roof = s3d.at(s3d.extrude("roof_cap", s3d.rect(w=1650, d=2580, r=260), h=35), y=300, z=h - 15)
    s3d.material(roof, "painted_metal", color="#c4cecf")
    strip = s3d.at(s3d.box("roof_strip", w=420, d=2260, h=25), y=280, z=h + 15)
    s3d.material(strip, "painted_metal", color="#e95a00")
    return s3d.group("van_body", ob, roof, strip)


def body_section(w, d, z, y):
    p = s3d.poly(
        [
            (-w / 2, -d / 2 + 160),
            (-w * 0.42, -d / 2),
            (0, -d / 2 - 20),
            (w * 0.42, -d / 2),
            (w / 2, -d / 2 + 160),
            (w / 2, d / 2 - 180),
            (w * 0.43, d / 2),
            (0, d / 2 + 30),
            (-w * 0.43, d / 2),
            (-w / 2, d / 2 - 180),
        ]
    )
    return s3d.at(p, y=y, z=z)


def front_wheel(w=290, d=850, h=850):
    tire = s3d.tube("tire", d=d, d_in=510, h=w)
    s3d.fillet(tire, r=45)
    tire = s3d.at(tire, x=-w / 2, z=h / 2, ry=90)
    s3d.material(tire, "rubber", color="#171b1c")
    rim = s3d.tube("rim", d=510, d_in=420, h=w - 30)
    hub = s3d.at(s3d.cylinder("hub", d=160, h=w), z=0)
    spoke = s3d.at(s3d.box("spoke", w=55, d=210, h=45), y=145, z=w - 65)
    spokes = s3d.at(spoke, on=s3d.ring(n=8, r=0))
    rim = s3d.join(rim, hub, spokes)
    rim = s3d.at(rim, x=-w / 2 + 15, z=h / 2, ry=90)
    s3d.material(rim, "aluminium", color="#aebbb8")
    return s3d.group("front_wheel", tire, rim)


def rear_wheel(w=290, d=850, h=850):
    tire = s3d.tube("tire", d=d, d_in=510, h=w)
    s3d.fillet(tire, r=45)
    tire = s3d.at(tire, x=-w / 2, z=h / 2, ry=90)
    s3d.material(tire, "rubber", color="#171b1c")
    rim = s3d.tube("rim", d=510, d_in=420, h=w - 30)
    hub = s3d.at(s3d.cylinder("hub", d=160, h=w), z=0)
    spoke = s3d.at(s3d.box("spoke", w=55, d=210, h=45), y=145, z=w - 65)
    spokes = s3d.at(spoke, on=s3d.ring(n=8, r=0))
    rim = s3d.join(rim, hub, spokes)
    rim = s3d.at(rim, x=-w / 2 + 15, z=h / 2, ry=90)
    s3d.material(rim, "aluminium", color="#aebbb8")
    return s3d.group("rear_wheel", tire, rim)


def front_arch(w=260, d=1120, h=740):
    ob = s3d.extrude(
        "arch",
        s3d.poly(
            [
                (-d / 2, 0),
                (-d / 2, 390),
                (-350, 650),
                (350, 650),
                (d / 2, 410),
                (d / 2, 0),
                (480, 0),
                (480, 390),
                (270, 550),
                (-270, 550),
                (-480, 390),
                (-480, 0),
            ]
        ),
        h=w,
    )
    ob = s3d.at(ob, x=-w / 2, rx=90, rz=90)
    s3d.material(ob, "painted_metal", color="#e95a00")
    return s3d.group("front_arch", ob)


def rear_arch(w=260, d=1120, h=740):
    ob = s3d.extrude(
        "arch",
        s3d.poly(
            [
                (-d / 2, 0),
                (-d / 2, 390),
                (-350, 650),
                (350, 650),
                (d / 2, 410),
                (d / 2, 0),
                (480, 0),
                (480, 390),
                (270, 550),
                (-270, 550),
                (-480, 390),
                (-480, 0),
            ]
        ),
        h=w,
    )
    ob = s3d.at(ob, x=-w / 2, rx=90, rz=90)
    s3d.material(ob, "painted_metal", color="#e95a00")
    return s3d.group("rear_arch", ob)


def front_bumper(w=2260, d=480, h=470):
    ob = s3d.extrude("bumper", s3d.rect(w=w, d=d, chamfer=150), h=h * 0.65)
    s3d.material(ob, "painted_metal", color="#e95a00")
    grille = s3d.at(s3d.box("grille", w=1250, d=85, h=340), y=-75, z=h - 30)
    s3d.material(grille, "plastic", color="#202a2c")
    lamp = s3d.at(s3d.cylinder("headlight", d=260, h=65), x=890, y=-100, z=740, rx=90)
    s3d.material(lamp, "glass", color="#eef4f0")
    lens = s3d.at(s3d.cylinder("lens", d=205, h=18), x=890, y=-160, z=740, rx=90)
    s3d.material(lens, "glass", color="#fffdbb")
    return s3d.group(
        "front_bumper", ob, grille, lamp, s3d.transform(s3d.copy(lamp), mirror="x"), lens, s3d.transform(s3d.copy(lens), mirror="x")
    )


def rear_bumper(w=2260, d=410, h=450):
    ob = s3d.extrude("bumper", s3d.rect(w=w, d=d, chamfer=90), h=h * 0.7)
    s3d.material(ob, "painted_metal", color="#e95a00")
    lamp = s3d.at(s3d.box("tail_lamp", w=160, d=65, h=280), x=980, y=-45, z=h - 70)
    s3d.material(lamp, "plastic", color="#a52c18")
    return s3d.group("rear_bumper", ob, lamp, s3d.transform(s3d.copy(lamp), mirror="x"))


def windshield(w=1690, d=470, h=760):
    ob = s3d.loft(
        "windshield",
        s3d.station(z=0, w=w, d=55, y=-200, n=4),
        s3d.station(z=h, w=1480, d=45, y=190, n=4),
    )
    s3d.material(ob, "glass", color="#263b40")
    return s3d.group("windshield", ob)


def cab_window(w=170, d=850, h=650):
    ob = s3d.loft(
        "side_glass",
        s3d.station(z=0, w=45, d=d, x=65, n=4),
        s3d.station(z=h, w=40, d=580, x=-120, y=90, n=4),
    )
    s3d.material(ob, "glass", color="#263b40")
    return s3d.group("cab_window", ob)


def mirror(w=220, d=180, h=250):
    ob = s3d.box("mirror", w=w * 0.7, d=d, h=h)
    s3d.fillet(ob, r=45)
    s3d.material(ob, "painted_metal", color="#e95a00")
    arm = s3d.at(s3d.box("arm", w=w * 1.6, d=45, h=45), x=-w / 2, z=h / 4)
    s3d.material(arm, "plastic", color="#202a2c")
    return s3d.group("mirror", ob, arm)
