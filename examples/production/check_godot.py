"""Stage the Courier in a clean Godot project and check its native game view."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
from tempfile import TemporaryDirectory
import time


PROJECT = Path(__file__).resolve().with_name("godot")


def run(command, env, log):
    result = subprocess.run(command, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=90)
    log.write_text(result.stdout, encoding="utf-8")
    if result.returncode or re.search(r"^\s*(SCRIPT ERROR|ERROR):", result.stdout, re.M):
        raise SystemExit(f"{log.name} failed (exit {result.returncode}):\n{result.stdout}")
    return result.stdout.strip()


@contextmanager
def display_for_capture(mode, env, out):
    """Never borrow the desktop unless the caller explicitly chooses its driver."""
    env = dict(env)
    if mode != "virtual":
        yield [], mode, env
        return
    env.update(LIBGL_ALWAYS_SOFTWARE="1", LP_NUM_THREADS="2")
    if shutil.which("xvfb-run") and shutil.which("Xvfb"):
        yield ["xvfb-run", "-a", "-s", "-screen 0 800x600x24"], "x11", env
        return
    if not (shutil.which("kwin_wayland") and shutil.which("dbus-run-session")):
        raise SystemExit("no Xvfb or virtual KWin; use --display x11/wayland only on an intended display")
    # AF_UNIX paths must fit in sun_path; capture/project paths need not.
    # Keep the fallback socket private inside a new mode-0700 directory, not
    # on the user's compositor. Logs and frames still go to --out.
    roots = [out, *(Path(os.environ[k]) for k in ('XDG_RUNTIME_DIR', 'TMPDIR') if os.environ.get(k))]
    parent = next((p for p in roots if p.is_absolute() and p.is_dir()
                   and len(os.fsencode(p / 'bws-0123456789abcdef/w')) < 108), None)
    if parent is None:
        raise SystemExit('Wayland needs a short writable runtime path; choose a shorter --out or TMPDIR.')
    with TemporaryDirectory(prefix='bws-', dir=parent) as private:
        with launch_private_wayland(out, Path(private), env) as display:
            yield display


@contextmanager
def launch_private_wayland(out, runtime, env):
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "SESSION_MANAGER"):
        env.pop(name, None)
    env.update(XDG_RUNTIME_DIR=str(runtime), HOME=str(out))
    command = ["dbus-run-session", "--", "kwin_wayland", "--virtual", "--socket", "w",
               "--width", "800", "--height", "600", "--no-lockscreen", "--no-global-shortcuts", "--no-kactivities"]
    with (out / "display.log").open("w") as log:
        proc = subprocess.Popen(command, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)
        try:
            for _ in range(150):
                if (runtime / "w").is_socket():
                    break
                if proc.poll() is not None:
                    raise SystemExit(f"private KWin failed: see {log.name}")
                time.sleep(0.05)
            else:
                raise SystemExit(f"no private Wayland socket: see {log.name}")
            env["WAYLAND_DISPLAY"] = "w"
            yield [], "wayland", env
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()


def contains(outer, inner):
    x, y, w, h = inner
    a, b, c, d = outer
    return w == 0 or h == 0 or (x >= a and y >= b and x + w <= a + c and y + h <= b + d)


def assess(data, digest, action):
    asset, anim = data["asset"], data["animation"]
    shots, pixels = data["shots"], data["pixels"]
    near = shots["near_thin"]["state"]
    far = shots["far_wide"]["state"]
    thin = pixels["far_thin_vs_none"]["pixels_64"]
    wide = pixels["far_wide_vs_none"]["pixels_64"]
    far_height = shots["far_wide"]["subject_box_xywh"][3]
    mats = asset["materials"]
    checks = {
        "exact_staged_glb": asset["sha256"] == digest,
        "grounded_metre_scale": abs(asset["world_min_m"][1]) < .03 and 1.80 < asset["world_max_m"][1] < 2.20,
        "grounded_root_and_neck_pivot": math.dist(asset["root_pivot_m"], [0, 0, 0]) < .02
            and 1.40 < asset["head_pivot_m"][1] < 1.80,
        "both_authored_meshes_face_positive_z": asset["distinct_mark_meshes"] and asset["mark_parented_to_head"]
            and min(asset["mark_min_z_m"].values()) > asset["head_pivot_m"][2] + .025,
        "triangle_meshes_imported": asset["mesh_instances"] > 2 and asset["unsupported_surfaces"] == 0
            and all(n > 0 for n in asset["mark_triangles"].values()),
        "portable_unlit_palette": len({m.get("albedo_hex_property") for m in mats}) >= 3
            and all(m["type"] == "StandardMaterial3D" and m["unshaded"] for m in mats),
        "imported_action_turns_head_about_fixed_pivot": anim["name"] == action and anim["max_head_turn_deg"] > 8
            and anim["max_pivot_travel_m"] < .02 and anim["max_mark_travel_m"] > .01,
        "real_active_game_camera": data["engine"]["display"].lower() != "headless"
            and data["engine"]["renderer"] == "gl_compatibility"
            and all(s["state"]["active"] and s["state"]["viewport_px"] == [640, 360] for s in shots.values()),
        "camera_moves_not_image_resize": near["camera_m"][2] < far["camera_m"][2]
            and near["camera_path"] == far["camera_path"] and near["vertical_fov_deg"] == far["vertical_fov_deg"]
            and near["pose_s"] == far["pose_s"] and near["head_q_xyzw"] == far["head_q_xyzw"]
            and 110 <= far_height <= 190 and shots["near_thin"]["subject_box_xywh"][3] > far_height,
        "locked_control_views": far == shots["far_thin"]["state"] == shots["far_none"]["state"]
            and near == shots["near_material"]["state"] == shots["near_none"]["state"] == shots["near_light"]["state"],
        "only_intended_mark_visible": all((shot["thin"], shot["wide"]) == (key in ("near_thin", "near_material", "near_light", "far_thin"),
            key == "far_wide") for key, shot in shots.items()),
        "mark_effect_local_to_face": all(contains(shots[key.split("_vs_")[0]]["projected_mark_roi_xywh"], val["box_xywh_at_24"])
            for key, val in pixels.items()),
        "near_thin_ink_is_visible": pixels["near_thin_vs_none"]["pixels_64"] >= 6,
        "wide_beats_far_thin_at_native_size": wide >= max(8, 2 * thin, thin + 6),
        "material_only_probe_changes_face_pixels": pixels["near_material_vs_import"]["pixels_24"] > 0,
        "flat_palette_not_a_live_blender_face_shader": data["relight"]["same_rgb8"]
            and data["relight"]["key_energy"] > 0 and not data["relight"]["head_has_EdgeSoftness_property"],
        "mesh_lod_generation_off_for_line_test": not asset["generate_mesh_lods"],
    }
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--glb", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--godot", default=os.getenv("GODOT4", "godot"))
    parser.add_argument("--action", default="HeadTurn", help="exact imported animation name")
    parser.add_argument("--display", default="virtual", choices=("virtual", "x11", "wayland"),
                        help="private display by default; x11/wayland explicitly use the current display")
    args = parser.parse_args()
    if not args.glb.is_file():
        parser.error(f"input GLB not found: {args.glb}")
    out = args.out.resolve()
    if out.is_relative_to(PROJECT.parents[2]) or (out.exists() and
            (not out.is_dir() or any(out.iterdir()))):
        parser.error("--out must be an empty or new directory outside the source tree")
    engine = shutil.which(args.godot)
    if not engine:
        parser.error(f"Godot executable not found: {args.godot}")
    project = out / "project"
    project.mkdir(parents=True)
    for source in [PROJECT / "project.godot", *PROJECT.glob("*.gd"), *PROJECT.glob("*.tscn")]:
        shutil.copyfile(source, project / source.name)
    shutil.copyfile(args.glb, project / "Courier.glb")
    env = os.environ.copy()
    for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "TMPDIR"):
        folder = out / key.lower()
        folder.mkdir(mode=0o700)
        env[key] = str(folder)
    version = run([engine, "--version"], env, out / "version.log")
    if version != "4.5.1.stable.official.f62fdbde1":
        parser.error(f"expected Godot 4.5.1 stable official; found {version}")
    common = [engine, "--path", str(project), "--language", "en", "--audio-driver", "Dummy", "--accessibility", "disabled"]
    importer = common + ["--headless", "--import"]
    probe = common + ["--headless", "--quit-after", "120", "--", "--probe", f"--action={args.action}"]
    run(importer, env, out / "import.log")
    run(probe, env, out / "probe.log")
    with display_for_capture(args.display, env, out) as (prefix, driver, capture_env):
        game = prefix + common + ["--display-driver", driver, "--rendering-method", "gl_compatibility",
                                  "--rendering-driver", "opengl3", "--fixed-fps", "60", "--quit-after", "300",
                                  "--", f"--action={args.action}", f"--capture={out}"]
        (out / "commands.txt").write_text("\n".join(map(shlex.join, (importer, probe, game))) + "\n")
        run(game, capture_env, out / "game.log")
    native = out / "native.json"
    if not native.is_file():
        raise SystemExit(f"no completed native-render report; see {out / 'game.log'}")
    data = json.loads(native.read_text())
    with args.glb.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    data["checks"] = assess(data, digest, args.action)
    asset = data["asset"]
    base = asset["base_triangles_both_variants"]
    data["example_budget"] = {
        "scenario": "One desktop dialogue NPC; if reused in crowds, prototype a separate far body LOD.",
        "near_target_max_triangles": 32000, "crowd_far_goal_max_triangles_untested": 8000,
        "near_base_triangles": base - asset["mark_triangles"]["FaceContourFar"],
        "far_base_triangles": base - asset["mark_triangles"]["FaceContour"],
        "texture_allowance": "At most one shared 512x512 base-color page; this palette needs none.",
        "actual_unique_textures": len(asset["unique_texture_sizes_px"]),
        "policy": "Only the face mark changes at 6 m. No body decimation or frame-time claim.",
    }
    data["engine"]["official_build"] = version
    data["input_name"] = args.glb.name
    for shot in data["shots"].values():
        path = out / shot["image"]
        shot["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    target = out / "godot-report.json"
    target.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n")
    failed = [name for name, passed in data["checks"].items() if not passed]
    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}; inspect {target}")
    p = data["pixels"]
    print(f"PASS {version}; {data['asset']['mesh_instances']} meshes, "
          f"{args.action} {data['animation']['max_head_turn_deg']:.1f}°; far strong pixels "
          f"thin={p['far_thin_vs_none']['pixels_64']} wide={p['far_wide_vs_none']['pixels_64']}; {target}")


if __name__ == "__main__":
    main()
