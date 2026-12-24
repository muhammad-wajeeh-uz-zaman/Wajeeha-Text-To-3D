"""
Wajeeha runner  --  executed by the *external* Python 3.13 (the one that has bpy + sand3d).

This file is deliberately standalone: it never imports anything from the Wajeeha GUI,
so the compiled .exe can ship it as a plain data file and hand it to python.exe.

Protocol: progress is printed to stdout as lines starting with  @@WJ@@ <json>
"""
import argparse
import ast
import json
import math
import os
import sys
import time
import traceback

TAG = "@@WJ@@ "


def emit(event, **data):
    data["event"] = event
    sys.stdout.write(TAG + json.dumps(data) + "\n")
    sys.stdout.flush()


# --------------------------------------------------------------------------- check mode
def do_check():
    info = {"python": sys.version.split()[0], "bpy": None, "sand3d": None, "error": None}
    try:
        import bpy  # noqa
        info["bpy"] = bpy.app.version_string
    except Exception as exc:  # pragma: no cover
        info["error"] = "bpy: %s" % exc
    try:
        import sand3d  # noqa
        try:
            from importlib.metadata import version
            info["sand3d"] = version("sand3d")
        except Exception:
            info["sand3d"] = getattr(sand3d, "__version__", "installed")
    except Exception as exc:
        info["error"] = ((info["error"] + "; ") if info["error"] else "") + "sand3d: %s" % exc
    emit("check", **info)
    return 0 if (info["bpy"] and info["sand3d"]) else 2


# --------------------------------------------------------------------------- helpers
def prepare_program(program):
    """Exactly the logic from the Dust model card: in 'parts' form, call the first function."""
    tree = ast.parse(program)
    defs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    builds = any(
        isinstance(x, ast.Call)
        for n in tree.body
        if not isinstance(n, (ast.FunctionDef, ast.Import, ast.ImportFrom))
        for x in ast.walk(n)
    )
    if defs and not builds:
        program += "\n\n%s()\n" % defs[0]
    return program


def mesh_objects(bpy):
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]


def scene_bounds(bpy):
    from mathutils import Vector
    bpy.context.view_layer.update()
    lo = Vector((1e18, 1e18, 1e18))
    hi = Vector((-1e18, -1e18, -1e18))
    n = 0
    for o in mesh_objects(bpy):
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
            n += 1
    if n == 0:
        return None
    return lo, hi


def mesh_stats(bpy):
    verts = faces = 0
    for o in mesh_objects(bpy):
        verts += len(o.data.vertices)
        faces += len(o.data.polygons)
    return verts, faces


def export_all(bpy, outdir, stem, formats):
    files = {}
    if "glb" in formats or True:  # GLB is always produced
        p = os.path.join(outdir, stem + ".glb")
        bpy.ops.export_scene.gltf(filepath=p)
        files["glb"] = p
    if "obj" in formats:
        p = os.path.join(outdir, stem + ".obj")
        try:
            bpy.ops.wm.obj_export(filepath=p)
        except Exception:
            bpy.ops.export_scene.obj(filepath=p)
        files["obj"] = p
    if "stl" in formats:
        p = os.path.join(outdir, stem + ".stl")
        try:
            bpy.ops.wm.stl_export(filepath=p)
        except Exception:
            bpy.ops.export_mesh.stl(filepath=p)
        files["stl"] = p
    if "ply" in formats:
        p = os.path.join(outdir, stem + ".ply")
        try:
            bpy.ops.wm.ply_export(filepath=p)
        except Exception:
            bpy.ops.export_mesh.ply(filepath=p)
        files["ply"] = p
    return files


# --------------------------------------------------------------------------- preview rendering
def setup_world(bpy, strength=1.0):
    world = bpy.data.worlds.new("WajeehaWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    try:
        nt = world.node_tree
        bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
        bg.inputs[0].default_value = (0.82, 0.85, 0.95, 1.0)
        bg.inputs[1].default_value = strength
    except Exception:
        world.color = (0.8, 0.83, 0.92)


def add_light(bpy, name, kind, loc, energy, rot=None, size=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    if size is not None and hasattr(data, "size"):
        data.size = size
    if kind == "SUN" and hasattr(data, "angle"):
        data.angle = math.radians(8)
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    return ob


def render_turntable(bpy, outdir, stem, frames, size, engine, samples, elevation_deg):
    from mathutils import Vector

    scene = bpy.context.scene
    b = scene_bounds(bpy)
    if b is None:
        raise RuntimeError("The program produced no mesh objects to preview.")
    lo, hi = b
    centre = (lo + hi) / 2.0
    radius = max((hi - lo).length / 2.0, 1e-6)

    # ---- engine
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    used = engine
    if engine == "workbench":
        try:
            scene.render.engine = "BLENDER_WORKBENCH"
            sh = scene.display.shading
            sh.light = "STUDIO"
            sh.color_type = "MATERIAL"
            try:
                sh.show_cavity = True
                sh.show_object_outline = True
            except Exception:
                pass
            try:
                scene.display.render_aa = "8"
            except Exception:
                pass
        except Exception:
            used = "cycles"
    if used == "cycles":
        scene.render.engine = "CYCLES"
        cy = scene.cycles
        cy.device = "CPU"
        cy.samples = int(samples)
        try:
            cy.use_denoising = False
        except Exception:
            pass
        try:
            cy.max_bounces = 4
        except Exception:
            pass
        setup_world(bpy, 0.8)
        # key / fill / rim lights scaled to the object
        add_light(bpy, "key", "SUN", (0, 0, 0), 2.4, rot=(math.radians(50), math.radians(10), math.radians(-35)))
        add_light(bpy, "fill", "SUN", (0, 0, 0), 1.0, rot=(math.radians(65), 0, math.radians(140)))
        # shadow-catcher floor
        bpy.ops.mesh.primitive_plane_add(size=radius * 12, location=(centre.x, centre.y, lo.z - radius * 0.002))
        floor = bpy.context.active_object
        floor.name = "wj_floor"
        try:
            floor.is_shadow_catcher = True
        except Exception:
            pass

    # ---- camera
    cam_data = bpy.data.cameras.new("wj_cam")
    cam_data.lens = 50
    cam_data.clip_start = radius * 0.01
    cam_data.clip_end = radius * 40
    cam = bpy.data.objects.new("wj_cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    dist = radius * 3.1
    elev = math.radians(elevation_deg)

    paths = []
    t0 = time.time()
    for i in range(frames):
        az = 2 * math.pi * i / frames + math.radians(-35)
        pos = Vector((
            centre.x + dist * math.cos(elev) * math.cos(az),
            centre.y + dist * math.cos(elev) * math.sin(az),
            centre.z + dist * math.sin(elev),
        ))
        cam.location = pos
        direction = centre - pos
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(outdir, "%s_f%02d.png" % (stem, i))
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)
        emit("progress", stage="render", current=i + 1, total=frames,
             message="Rendering preview %d/%d" % (i + 1, frames))
    emit("log", message="Preview rendered with %s in %.1fs" % (used.upper(), time.time() - t0))
    return paths, used


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--program")
    ap.add_argument("--outdir")
    ap.add_argument("--stem", default="asset")
    ap.add_argument("--formats", default="glb")
    ap.add_argument("--frames", type=int, default=12)
    ap.add_argument("--size", type=int, default=480)
    ap.add_argument("--engine", default="cycles", choices=["cycles", "workbench", "none"])
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--elevation", type=float, default=22.0)
    args = ap.parse_args()

    if args.check:
        return do_check()

    os.makedirs(args.outdir, exist_ok=True)
    emit("progress", stage="start", message="Loading Blender engine…")
    import bpy  # noqa

    with open(args.program, "r", encoding="utf-8") as fh:
        program = fh.read()

    try:
        program = prepare_program(program)
    except SyntaxError as exc:
        emit("error", stage="syntax", message="The generated program has a syntax error: %s (line %s)" % (exc.msg, exc.lineno))
        return 3

    bpy.ops.wm.read_factory_settings(use_empty=True)
    emit("progress", stage="build", message="Running Sand3D program…")
    t0 = time.time()
    try:
        exec(compile(program, "<dust-program>", "exec"), {})
    except BaseException:
        emit("error", stage="exec", message="The generated program crashed while building the model.",
             traceback=traceback.format_exc(limit=8))
        return 4
    emit("log", message="Program executed in %.2fs" % (time.time() - t0))

    b = scene_bounds(bpy)
    if b is None:
        emit("error", stage="empty", message="The program ran but produced no 3D geometry.")
        return 5
    lo, hi = b
    dims = [round(hi[i] - lo[i], 3) for i in range(3)]
    verts, faces = mesh_stats(bpy)

    emit("progress", stage="export", message="Exporting model files…")
    formats = {f.strip().lower() for f in args.formats.split(",") if f.strip()}
    try:
        files = export_all(bpy, args.outdir, args.stem, formats)
    except BaseException:
        emit("error", stage="export", message="Export failed.", traceback=traceback.format_exc(limit=6))
        return 6

    frames, used = [], None
    if args.engine != "none":
        try:
            frames, used = render_turntable(bpy, args.outdir, args.stem, args.frames, args.size,
                                            args.engine, args.samples, args.elevation)
        except BaseException:
            emit("log", message="Preview rendering failed (model files are still exported):\n"
                 + traceback.format_exc(limit=5))

    emit("done", files=files, frames=frames, dims=dims, vertices=verts, faces=faces,
         objects=len(mesh_objects(bpy)), engine=used)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        emit("error", stage="runner", message="Unexpected runner failure.", traceback=traceback.format_exc(limit=8))
        sys.exit(1)
