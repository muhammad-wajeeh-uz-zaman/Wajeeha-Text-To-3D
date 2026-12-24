import sand3d as s3d
import random
import numpy as np

def cosy_stone_tower(seed=0):
    s3d.facets(16, smooth=True)
    ground = bare_soil_patch(seed=seed + 1)
    body = s3d.at(tower_body(seed=seed + 2), z=85)
    door = s3d.at(wooden_doorway(seed=seed + 3), y=-405, z=65)
    windows = s3d.at(recessed_windows(seed=seed + 4), x=315, y=-275, z=895)
    twin = s3d.transform(s3d.copy(windows), mirror='x')
    roof = s3d.at(conical_roof(seed=seed + 5), x=15, y=20, z=1640)
    return s3d.assembly('cosy_stone_tower', ground, body, door, windows, twin, roof)

def bare_soil_patch(seed=1, w=1380, d=1360, h=55):
    with s3d.facets(12):
        soil = s3d.extrude('warm_bare_soil', s3d.superellipse(w, d, n=2.5), h)
    s3d.displace(soil, 9, 240, faces='top', seed=seed, direction='+Z', step=85)
    s3d.material(soil, 'soil', color='#76604a')
    return soil

def tower_body(seed=2, d=810, h=1600, foot_d=910, band_h=65):
    body = s3d.loft('warm_stone', s3d.station(0, foot_d, foot_d), s3d.station(h * 0.12, d, d), s3d.station(h * 0.78, d - 45, d - 45), s3d.station(h, d - 65, d - 65))
    s3d.material(body, 'concrete', color='#bba982')
    foot = s3d.tube('heavy_foot', foot_d + 30, 610, band_h)
    s3d.material(foot, 'concrete', color='#e4ce8a')
    bands = []
    for z in (h * 0.25, h * 0.7):
        band = s3d.at(s3d.tube('stone_band', d + 15, d - 25, band_h), z=z)
        s3d.material(band, 'concrete', color='#e8ddaa')
        bands.append(band)
    tooth = s3d.box('battlement', 145, 105, 95)
    s3d.fillet(tooth, 22)
    s3d.material(tooth, 'concrete', color='#e8ddaa')
    teeth = s3d.at(tooth, on=s3d.ring(10, 345), z=h - 25)
    return s3d.group('tower_body', body, foot, bands, teeth)

def wooden_doorway(seed=3, w=460, d=180, h=1290):
    panel = s3d.at(s3d.box('door_panel', 275, 65, 850), y=25, z=65)
    s3d.material(panel, 'oak', color='#bba06a')
    jamb = s3d.wire('thick_jamb', [(145, -25, 0), (175, -25, 480), (195, -25, 850), (195, -25, h)], 65)
    s3d.material(jamb, 'oak', color='#eabf70')
    other = s3d.transform(s3d.copy(jamb), mirror='x')
    lintel = s3d.at(s3d.box('door_lintel', w, d, 125), y=-15, z=960)
    s3d.material(lintel, 'oak', color='#eabf70')
    brace = s3d.wire('diagonal_brace', [(-185, -45, 260), (185, -45, 690)], 48)
    s3d.material(brace, 'oak', color='#eabf70')
    strap = s3d.at(s3d.box('iron_strap', 300, 22, 48), y=-45, z=690)
    s3d.material(strap, 'steel', color='#4c514a')
    return s3d.group('wooden_doorway', panel, jamb, other, lintel, brace, strap)

def recessed_windows(seed=4, w=210, h=460, depth=85):
    frame = s3d.box('window_frame', 65, 115, h)
    tool = s3d.at(s3d.box('opening', 90, 145, h - 75), z=25)
    frame = s3d.cut(frame, tool)
    s3d.material(frame, 'oak', color='#e8c67a')
    pane = s3d.at(s3d.box('recessed_glass', 18, 90, h - 85), x=-25, z=40)
    s3d.material(pane, 'glass', color='#658c70', roughness=0.25)
    bar = s3d.at(s3d.box('window_vertical', 35, 35, h - 25), x=-15, z=15)
    cross = s3d.at(s3d.box('window_crossbar', 45, 60, 35), x=-15, z=h * 0.48)
    s3d.material(bar, 'oak', color='#eabf70')
    s3d.material(cross, 'oak', color='#eabf70')
    return s3d.group('recessed_windows', s3d.at(s3d.group('window_unit', frame, pane, bar, cross), rz=-18))

def conical_roof(seed=5, d=920, h=460):
    roof = s3d.cone('pointed_stone_roof', d, h, d2=25)
    s3d.material(roof, 'concrete', color='#cbb17a')
    rim = s3d.tube('thick_eave_rim', d + 40, d - 65, 48)
    s3d.material(rim, 'concrete', color='#e9ddaa')
    cap = s3d.at(s3d.cone('small_crown', 210, 75, d2=35), x=65, y=65, z=h - 25)
    s3d.material(cap, 'concrete', color='#e8ddaa')
    return s3d.group('conical_roof', roof, rim, cap)
