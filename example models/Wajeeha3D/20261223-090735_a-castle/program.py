import sand3d as s3d


def castle():
    base = s3d.at(foundation(), x=20, y=-15)
    keep = s3d.at(central_keep(), x=20, y=-15, z=40)
    a = s3d.at(tower_front(), x=-680, y=-790, z=40)
    b = s3d.transform(s3d.copy(a), mirror="x", x=40)
    c = s3d.at(tower_back(), x=-680, y=650, z=40)
    e = s3d.transform(s3d.copy(c), mirror="x", x=40)
    f = s3d.at(flag_pole(), x=790, y=-825, z=40)
    return s3d.assembly("castle", base, keep, a, b, c, e, f)


def foundation(w=1960, d=1960, h=40):
    ob = s3d.box("base", w=w, d=d, h=h)
    s3d.material(ob, "painted_metal", color="#8c522b")
    return s3d.group("foundation", ob)


def central_keep(w=1060, d=1060, h=1460, roof_w=1280, roof_d=1280, roof_h=260):
    body = s3d.loft(
        "keep",
        s3d.station(z=0, w=w, d=d, n=4),
        s3d.station(z=h * 0.55, w=w, d=d, n=4),
        s3d.station(z=h - roof_h, w=w * 0.85, d=d * 0.85, n=4),
    )
    s3d.material(body, "painted_metal", color="#9b6c2f")
    roof = s3d.loft(
        "roof",
        s3d.station(z=h - roof_h - 10, w=roof_w, d=roof_d, n=4),
        s3d.station(z=h - 70, w=650, d=650, n=4),
        s3d.station(z=h, w=80, d=80, n=4),
    )
    s3d.material(roof, "painted_metal", color="#a29b7c")
    return s3d.group("central_keep", body, roof)


def tower_front(w=510, d=510, h=1680, cap_h=240):
    shaft = s3d.extrude("shaft", s3d.polygon(n=6, d=w), h=h - cap_h + 10)
    s3d.material(shaft, "painted_metal", color="#9b6c2f")
    cap = s3d.at(s3d.cone("cap", d=w * 1.15, h=cap_h, d2=80), z=h - cap_h)
    s3d.material(cap, "painted_metal", color="#a29b7c")
    return s3d.group("tower_front", shaft, cap)


def tower_back(w=510, d=510, h=1680, cap_h=240):
    shaft = s3d.extrude("shaft", s3d.polygon(n=6, d=w), h=h - cap_h + 10)
    s3d.material(shaft, "painted_metal", color="#9b6c2f")
    cap = s3d.at(s3d.cone("cap", d=w * 1.15, h=cap_h, d2=80), z=h - cap_h)
    s3d.material(cap, "painted_metal", color="#a29b7c")
    return s3d.group("tower_back", shaft, cap)


def flag_pole(w=460, d=150, h=1840, pole_d=38):
    pole = s3d.cylinder("pole", d=pole_d, h=h)
    s3d.material(pole, "painted_metal", color="#a29b7c")
    flag = s3d.at(s3d.box("flag", w=w, d=18, h=420), x=-w / 2 + 65, z=h - 550)
    s3d.material(flag, "fabric", color="#e7c94a")
    return s3d.group("flag_pole", pole, flag)
