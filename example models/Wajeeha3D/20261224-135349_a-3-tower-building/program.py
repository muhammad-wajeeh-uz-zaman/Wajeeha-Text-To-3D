import sand3d as s3d


def tower_bank():
    base = s3d.at(arched_base(), x=-20, y=58)
    middle = s3d.at(central_tower(), x=-19, y=64, z=700)
    outer = s3d.at(outer_tower(), x=-19, y=-1080, z=700)
    other = s3d.at(companion_tower(), x=-20, y=1150, z=700)
    sign = s3d.at(upper_sign(), x=-20, y=64, z=4890)
    arrow = s3d.at(blue_arrow(), x=-20, y=-1080, z=4550)
    return s3d.assembly("tower_bank", base, middle, outer, other, sign, arrow)


def arched_base(w=2670, d=4900, h=1000, t=180):
    outline = s3d.poly(
        [
            (-w / 2, 0),
            (w / 2, 0),
            (w / 2, 550),
            s3d.spline([(w / 2, 550), (850, 850), (0, h), (-850, 850), (-w / 2, 550)]),
        ]
    )
    body = s3d.at(s3d.extrude("arched_hull", outline, h=d), y=d / 2, rx=90)
    s3d.material(body, "concrete", color="#bba6a1")
    pieces = [body]
    for y in [-d / 2 + t / 2, -850, 0, 850, d / 2 - t / 2]:
        band = s3d.at(s3d.extrude("projecting_band", outline, h=t), y=y + t / 2, rx=90)
        s3d.material(band, "concrete", color="#c8c7d5")
        pieces.append(band)
    for x in [-w / 2 + t / 2, w / 2 - t / 2]:
        rail = s3d.at(s3d.box("edge_rail", w=t, d=d, h=420), x=x)
        s3d.material(rail, "concrete", color="#8c796b")
        pieces.append(rail)
    return s3d.group("arched_base", *pieces)


def central_tower(w=650, d=650, h=4200):
    body = tower_body(w=w, d=d, h=h)
    cap = s3d.at(central_cap(), z=4180)
    return s3d.group("central_tower", body, cap)


def tower_body(w, d, h):
    core = s3d.loft(
        "tower", s3d.station(z=0, w=w, d=d, n=6), s3d.station(z=h - 420, w=510, d=510, n=6)
    )
    s3d.material(core, "glass", color="#a8c9f7")
    pieces = [core]
    for i in range(16):
        z = 180 + i * 245
        width = w + (510 - w) * z / (h - 420)
        floor = s3d.at(s3d.box("floor", w=width, d=560, h=38), z=z)
        s3d.material(floor, "concrete", color="#c8c7d5")
        pieces.append(floor)
        for x in [-245, 245]:
            wall = s3d.at(s3d.box("recessed_wall", w=28, d=410, h=215), x=x, z=z + 35)
            s3d.material(wall, "concrete", color="#c8c7d5")
            pieces.append(wall)
            for y in [-205, 205]:
                brace = s3d.wire("diagonal", path=[(x, y, z + 65), (x, -y, z + 190)], d=22)
                s3d.material(brace, "concrete", color="#c8c7d5")
                pieces.append(brace)
    for x in [-265, 265]:
        rib = s3d.at(s3d.box("vertical_rib", w=65, d=60, h=h - 180), x=x, z=90)
        s3d.material(rib, "concrete", color="#c8c7d5")
        pieces.append(rib)
    return s3d.merge(*pieces)


def central_cap(w=620, d=620, h=420):
    cap = cap_shape(w=w, d=d, h=h)
    return s3d.group("central_cap", cap)


def cap_shape(w, d, h):
    body = s3d.extrude("cap", s3d.rect(w=w, d=d, r=105), h=260)
    s3d.material(body, "concrete", color="#c8c7d5")
    rim = s3d.at(s3d.tube("rim", d=490, d_in=390, h=65), z=260)
    s3d.material(rim, "painted_metal", color="#5dc8f1")
    mast = s3d.at(s3d.cylinder("mast", d=22, h=h - 300), x=-90, z=300)
    s3d.material(mast, "steel", color="#c8c7d5")
    return s3d.merge(body, rim, mast)


def outer_tower(w=650, d=650, h=4200):
    body = tower_body(w=w, d=d, h=h)
    cap = s3d.at(outer_cap(), z=4180)
    return s3d.group("outer_tower", body, cap)


def outer_cap(w=620, d=620, h=420):
    return s3d.group("outer_cap", cap_shape(w=w, d=d, h=h))


def companion_tower(w=650, d=650, h=4200):
    body = tower_body(w=w, d=d, h=h)
    cap = s3d.at(companion_cap(), z=4180)
    return s3d.group("companion_tower", body, cap)


def companion_cap(w=620, d=620, h=420):
    return s3d.group("companion_cap", cap_shape(w=w, d=d, h=h))


def upper_sign(w=590, d=590, h=510):
    disk = s3d.at(s3d.cylinder("blue_disk", d=w, h=65), z=240)
    s3d.material(disk, "painted_metal", color="#2f5ca8")
    rim = s3d.at(s3d.tube("sign_rim", d=w + 15, d_in=w - 65, h=45), z=270)
    s3d.material(rim, "concrete", color="#c8c7d5")
    text = s3d.at(s3d.extrude("info", s3d.text("MF", size=115), h=16), z=305, rz=25)
    s3d.material(text, "plastic", color="#f8fafb")
    return s3d.group("upper_sign", disk, rim, text)


def blue_arrow(w=240, d=260, h=520):
    shaft = s3d.wire("shaft", path=[(0, 0, 0), (80, -100, h)], d=22)
    s3d.material(shaft, "steel", color="#c8c7d5")
    fin = s3d.at(s3d.extrude("fin", s3d.poly([(-w / 2, 0), (w / 2, 0), (0, 260)]), h=18), rx=90)
    fin = s3d.transform(fin, ry=-25, x=70, y=-85, z=h - 240)
    s3d.material(fin, "painted_metal", color="#5dc8f1")
    return s3d.group("blue_arrow", shaft, fin)
