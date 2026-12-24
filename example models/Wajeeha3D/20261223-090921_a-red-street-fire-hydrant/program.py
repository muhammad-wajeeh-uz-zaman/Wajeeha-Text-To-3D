import sand3d as s3d


def hydrant():
    foot = s3d.at(pedestal(), x=10, y=-8)
    body = s3d.at(barrel(), x=10, y=-8, z=65)
    return s3d.assembly("hydrant", foot, body)


def pedestal(w=420, d=420, h=90, rim=28, top_d=270):
    solid = s3d.revolve(
        "foot",
        s3d.poly(
            [
                (0, 0),
                (w / 2 - 15, 0),
                (w / 2, 18),
                (w / 2, 30),
                (w / 2 - 15, 42),
                (top_d / 2 + 15, 48),
                (top_d / 2, h),
                (0, h),
            ]
        ),
    )
    s3d.material(solid, "painted_metal", color="#b92c26")
    return s3d.group("pedestal", solid)


def barrel(w=250, d=245, h=310):
    solid = s3d.loft(
        "barrel",
        s3d.station(z=0, w=w, d=d),
        s3d.station(z=65, w=265, d=260),
        s3d.station(z=170, w=260, d=250),
        s3d.station(z=220, w=245, d=240),
        s3d.station(z=h, w=225, d=225),
    )
    s3d.material(solid, "painted_metal", color="#b92c26")
    crown_placed = s3d.at(crown(), z=280)
    outlet_placed = s3d.at(outlet(), x=145, y=-12, z=105)
    outlet_image = s3d.transform(s3d.copy(outlet_placed), mirror="x")
    return s3d.group("barrel", solid, crown_placed, outlet_placed, outlet_image)


def crown(w=280, d=275, h=160, neck_d=225, dome_h=95):
    solid = s3d.revolve(
        "crown",
        s3d.poly(
            [
                (0, 0),
                (neck_d / 2, 0),
                (128, 25),
                (128, 42),
                (w / 2, 46),
                (w / 2, 57),
                (125, 70),
                (96, 82),
                (65, dome_h),
                (0, dome_h),
            ]
        ),
    )
    s3d.material(solid, "painted_metal", color="#b92c26")
    boss = s3d.at(s3d.cylinder("boss", d=85, h=48), z=dome_h - 8)
    s3d.material(boss, "painted_metal", color="#a71f19")
    cap = s3d.at(s3d.dome("cap", d=65, h=25), z=h - 25)
    s3d.material(cap, "steel", color="#8c8b80")
    bolts = s3d.at(s3d.cylinder("bolts", d=24, h=12), on=s3d.ring(n=6, r=116), z=57)
    s3d.material(bolts, "steel", color="#8c8b80")
    return s3d.group("crown", solid, boss, cap, bolts)


def outlet(w=120, d=110, h=140):
    solid = s3d.at(s3d.cylinder("neck", d=95, h=w), x=-w / 2, z=h / 2, ry=90)
    s3d.material(solid, "painted_metal", color="#b92c26")
    rim = s3d.at(s3d.cylinder("cap_rim", d=d, h=18), x=25, z=h / 2, ry=90)
    s3d.material(rim, "painted_metal", color="#a71f19")
    cap = s3d.at(s3d.cone("cap", d=100, h=48, d2=65), x=36, z=h / 2, ry=90)
    s3d.material(cap, "painted_metal", color="#a71f19")
    handle = s3d.at(s3d.box("handle", w=18, d=48, h=15), x=65, z=h - 20)
    s3d.material(handle, "steel", color="#8c8b80")
    return s3d.group("outlet", solid, rim, cap, handle)
