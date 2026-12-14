"""Vibrant, animated Roblox-style environments with doors, windows, swaying trees, cars, and lights."""

from __future__ import annotations

import math
from typing import Any

import bpy

from common_utils import make_box, make_cylinder, make_material, make_text_sign


def _make_tree(name: str, loc: tuple[float, float, float]) -> bpy.types.Object:
    trunk_mat = make_material("TreeTrunk", (0.42, 0.24, 0.11), roughness=0.72)
    leaf_mat1 = make_material("TreeLeaf1", (0.12, 0.72, 0.24), roughness=0.58)
    leaf_mat2 = make_material("TreeLeaf2", (0.22, 0.84, 0.30), roughness=0.55)
    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = loc
    make_cylinder(f"{name}_Trunk", 0.26, 2.2, (0.0, 0.0, 1.1), trunk_mat, parent=piv)
    make_box(f"{name}_Canopy1", (2.0, 2.0, 1.6), (0.0, 0.0, 2.7), leaf_mat1, 0.10, parent=piv)
    make_box(f"{name}_Canopy2", (1.35, 1.35, 1.15), (0.0, 0.0, 3.75), leaf_mat2, 0.10, parent=piv)
    return piv


def _make_cloud(name: str, loc: tuple[float, float, float], scale: float = 1.0) -> bpy.types.Object:
    cloud_mat = make_material("SkyCloudMat", (0.98, 0.99, 1.0), roughness=0.85, emission_strength=0.35, vibrant_boost=1.0)
    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = loc
    make_box(f"{name}_C1", (3.2 * scale, 1.6 * scale, 1.0 * scale), (0.0, 0.0, 0.0), cloud_mat, 0.18, parent=piv)
    make_box(f"{name}_C2", (1.8 * scale, 1.4 * scale, 1.3 * scale), (-0.7 * scale, 0.0, 0.45 * scale), cloud_mat, 0.18, parent=piv)
    make_box(f"{name}_C3", (1.6 * scale, 1.3 * scale, 1.1 * scale), (0.85 * scale, 0.0, 0.32 * scale), cloud_mat, 0.18, parent=piv)
    return piv


def _make_streetlamp(name: str, loc: tuple[float, float, float], is_night: bool) -> dict[str, Any]:
    pole_mat = make_material("LampPoleMat", (0.14, 0.16, 0.22), roughness=0.35, metallic=0.6)
    bulb_col = (1.0, 0.86, 0.48) if is_night else (0.95, 0.97, 1.0)
    bulb_emit = 4.5 if is_night else 0.8
    bulb_mat = make_material(f"{name}_BulbMat", bulb_col, emission_strength=bulb_emit, force_unique=True)

    lx, ly, lz = loc
    make_cylinder(f"{name}_Post", 0.09, 3.8, (lx, ly, lz + 1.9), pole_mat)
    make_box(f"{name}_Arm", (0.85, 0.12, 0.12), (lx, ly - 0.35, lz + 3.82), pole_mat, 0.02)
    make_box(f"{name}_Head", (0.36, 0.36, 0.24), (lx, ly - 0.70, lz + 3.66), bulb_mat, 0.03)

    light_data = bpy.data.lights.new(name=f"{name}_Light", type="POINT")
    light_data.energy = 120.0 if is_night else 25.0
    light_data.color = (1.0, 0.85, 0.50)
    light_obj = bpy.data.objects.new(name=f"{name}_Light", object_data=light_data)
    bpy.context.scene.collection.objects.link(light_obj)
    light_obj.location = (lx, ly - 0.70, lz + 3.35)
    return {"light_data": light_data, "bulb_mat": bulb_mat, "base_energy": light_data.energy}


def _make_building_block(
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    wall_color: tuple[float, float, float],
    roof_color: tuple[float, float, float] = (0.86, 0.26, 0.22),
    is_night: bool = False,
    with_animated_door: bool = False,
) -> dict[str, Any]:
    wall_mat = make_material(f"{name}_WallMat", wall_color, roughness=0.52)
    trim_mat = make_material(f"{name}_TrimMat", (0.98, 0.98, 0.98), roughness=0.45, vibrant_boost=1.0)
    roof_mat = make_material(f"{name}_RoofMat", roof_color, roughness=0.48)
    win_col = (1.0, 0.86, 0.42) if is_night else (0.58, 0.88, 1.0)
    win_emit = 1.6 if is_night else 0.35
    win_mat = make_material(f"{name}_WinMat", win_col, roughness=0.12, emission_strength=win_emit)
    door_mat = make_material(f"{name}_DoorMat", (0.48, 0.24, 0.12), roughness=0.45)
    knob_mat = make_material(f"{name}_KnobMat", (1.0, 0.82, 0.18), roughness=0.2, metallic=0.8)

    w, d, h = size
    make_box(name, (w, d, h), (loc[0], loc[1], h * 0.5), wall_mat, 0.04)
    # Two-tier vibrant pitched/stepped roof with white fascia trim
    make_box(f"{name}_Trim", (w + 0.22, d + 0.22, 0.20), (loc[0], loc[1], h + 0.08), trim_mat, 0.02)
    make_box(f"{name}_Roof", (w + 0.5, d + 0.5, 0.55), (loc[0], loc[1], h + 0.40), roof_mat, 0.05)
    make_box(f"{name}_RoofPeak", (w * 0.68, d * 0.68, 0.48), (loc[0], loc[1], h + 0.88), roof_mat, 0.05)

    # Framed windows
    for side_lbl, sx in (("L", -w * 0.29), ("R", w * 0.29)):
        wx, wy, wz = loc[0] + sx, loc[1] - d * 0.5 - 0.03, h * 0.60
        make_box(f"{name}_WinFrame{side_lbl}", (1.16, 0.10, 1.16), (wx, wy, wz), trim_mat, 0.02)
        make_box(f"{name}_Win{side_lbl}", (0.98, 0.14, 0.98), (wx, wy - 0.02, wz), win_mat, 0.01)

    door_piv = None
    dx, dy = loc[0], loc[1] - d * 0.5 - 0.04
    make_box(f"{name}_DoorFrame", (1.30, 0.12, 2.34), (dx, dy + 0.02, 1.17), trim_mat, 0.02)
    if with_animated_door:
        door_piv = bpy.data.objects.new(f"{name}_DoorPivot", None)
        bpy.context.scene.collection.objects.link(door_piv)
        door_piv.location = (dx - 0.54, dy - 0.02, 0.0)
        make_box(f"{name}_DoorLeaf", (1.08, 0.12, 2.18), (0.54, 0.0, 1.09), door_mat, 0.02, parent=door_piv)
        make_box(f"{name}_DoorKnob", (0.12, 0.18, 0.12), (0.94, -0.08, 1.05), knob_mat, 0.02, parent=door_piv)
    else:
        make_box(f"{name}_Door", (1.10, 0.14, 2.20), (dx, dy - 0.02, 1.10), door_mat, 0.02)
        make_box(f"{name}_DoorKnob", (0.12, 0.18, 0.12), (dx + 0.40, dy - 0.08, 1.05), knob_mat, 0.02)
    return {"door_pivot": door_piv}


def _make_moving_car(name: str, loc: tuple[float, float, float], color: tuple[float, float, float] = (0.98, 0.22, 0.26), yaw_deg: float = 0.0, is_night: bool = False) -> dict[str, Any]:
    car_mat = make_material(f"{name}_Body", color, roughness=0.28)
    cab_mat = make_material(f"{name}_Glass", (0.68, 0.90, 1.0), roughness=0.15)
    wheel_mat = make_material(f"{name}_Wheel", (0.10, 0.11, 0.14), roughness=0.6)
    head_mat = make_material(f"{name}_Headlight", (1.0, 0.94, 0.65), emission_strength=4.8 if is_night else 1.5)

    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = loc
    piv.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    make_box(f"{name}_Chassis", (3.2, 1.65, 0.72), (0.0, 0.0, 0.56), car_mat, 0.06, parent=piv)
    make_box(f"{name}_Cabin", (1.65, 1.45, 0.62), (-0.1, 0.0, 1.20), cab_mat, 0.05, parent=piv)
    make_box(f"{name}_HeadL", (0.10, 0.28, 0.20), (1.60, -0.52, 0.58), head_mat, 0.01, parent=piv)
    make_box(f"{name}_HeadR", (0.10, 0.28, 0.20), (1.60, 0.52, 0.58), head_mat, 0.01, parent=piv)

    wheels: list[bpy.types.Object] = []
    for wx in (-0.98, 0.98):
        for wy in (-0.82, 0.82):
            w = make_cylinder(
                f"{name}_W_{wx}_{wy}",
                0.34,
                0.22,
                (wx, wy, 0.34),
                wheel_mat,
                parent=piv,
                rotation=(math.radians(90), 0.0, 0.0),
            )
            wheels.append(w)
    return {"car_pivot": piv, "wheels": wheels}


def animate_environment(
    env_refs: dict[str, Any],
    frame_start: int,
    frame_end: int,
    env_actions: list[str] | None = None,
) -> None:
    """Animate trees, clouds, moving vehicles, doors, windows, drawers, chairs, and practical lights."""
    if frame_end <= frame_start:
        return
    actions = set(env_actions or [])
    total = max(1, frame_end - frame_start)

    # 1. Gentle wind sway on trees
    for idx, tree in enumerate(env_refs.get("trees", [])):
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            t = i / 24.0
            sway = math.sin(t * 2.1 + idx * 1.3) * 0.035
            tree.rotation_euler = (sway * 0.5, sway, 0.0)
            tree.keyframe_insert(data_path="rotation_euler", frame=f)

    # 2. Gentle cloud drift across sky
    for idx, cld in enumerate(env_refs.get("clouds", [])):
        bx, by, bz = cld.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            cld.location = (bx + u * (1.2 + idx * 0.3), by, bz)
            cld.keyframe_insert(data_path="location", frame=f)

    # 3. Moving car(s) with rotating wheels and crosswalk intersection yield
    car_info = env_refs.get("car")
    if car_info is not None:
        cpiv = car_info["car_pivot"]
        bx, by, bz = cpiv.location
        speed_dist = 17.5 if ({"car_swerve", "traffic_cars"} & actions) else 13.5
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            # Smooth intersection pause if driving normal road lane near crosswalk
            if "car_swerve" in actions:
                prog = u
                swerve_y = math.sin(u * math.pi) * 0.65
            else:
                # Brief yield slowdown mid-shot before accelerating across crosswalk
                prog = u * 0.82 + 0.18 * (u ** 2)
                swerve_y = 0.0
            dx = prog * speed_dist
            cpiv.location = (bx + dx, by + swerve_y, bz)
            cpiv.keyframe_insert(data_path="location", frame=f)
            wheel_angle = -(dx / 0.34)
            for w in car_info["wheels"]:
                w.rotation_euler = (math.radians(90), wheel_angle, 0.0)
                w.keyframe_insert(data_path="rotation_euler", frame=f)

    car2_info = env_refs.get("car2")
    if car2_info is not None:
        cpiv2 = car2_info["car_pivot"]
        bx2, by2, bz2 = cpiv2.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            dx2 = -u * 15.0
            cpiv2.location = (bx2 + dx2, by2, bz2)
            cpiv2.keyframe_insert(data_path="location", frame=f)
            wheel_angle = -(dx2 / 0.34)
            for w in car2_info["wheels"]:
                w.rotation_euler = (math.radians(90), wheel_angle, 0.0)
                w.keyframe_insert(data_path="rotation_euler", frame=f)

    # 3c. Indoor spinning ceiling fan & swaying curtains
    fan_piv = env_refs.get("ceiling_fan")
    if fan_piv is not None:
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            fan_piv.rotation_euler = (0.0, 0.0, math.radians(720.0 * u))
            fan_piv.keyframe_insert(data_path="rotation_euler", frame=f)

    for idx, curt in enumerate(env_refs.get("curtains", [])):
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            t = i / 18.0
            curt.rotation_euler = (0.0, math.sin(t * 2.4 + idx) * 0.08, 0.0)
            curt.keyframe_insert(data_path="rotation_euler", frame=f)

    # 3b. Pool water splash burst when Alex lands in swimming pool
    for idx, sp in enumerate(env_refs.get("splashes", [])):
        sx, sy, sz = sp.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            burst = max(0.0, (u - 0.52) / 0.48)
            arc_z = math.sin(burst * math.pi) * (1.8 + (idx % 3) * 0.45)
            spread = burst * (1.1 + (idx % 2) * 0.5)
            ang = idx * (math.pi / 4.0)
            sp.location = (sx + math.cos(ang) * spread, sy + math.sin(ang) * spread, sz + arc_z)
            sc = 1.0 if burst > 0.02 else 0.05
            sp.scale = (sc, sc, sc)
            sp.keyframe_insert(data_path="location", frame=f)
            sp.keyframe_insert(data_path="scale", frame=f)

    # 4. Coordinated hinged Door animations (open / close / slam / door_cycle)
    door_piv = env_refs.get("door_pivot")
    if door_piv is not None and ({"door_open", "door_close", "door_slam", "door_cycle"} & actions):
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            if "door_cycle" in actions:
                # Opens when NPC reaches handle (0.42..0.60), holds open as NPC enters, closes behind (0.78..0.95)
                if u < 0.42:
                    ang = 0.0
                elif u < 0.60:
                    p = (u - 0.42) / 0.18
                    ang = math.radians(-88.0 * (p * p * (3.0 - 2.0 * p)))
                elif u < 0.78:
                    ang = math.radians(-88.0)
                elif u < 0.95:
                    p = (u - 0.78) / 0.17
                    ang = math.radians(-88.0 * (1.0 - p * p * (3.0 - 2.0 * p)))
                else:
                    ang = 0.0
            elif "door_open" in actions:
                # Character reaches at 30%, pushes door open cleanly by 80%
                prog = max(0.0, min(1.0, (u - 0.25) / 0.50))
                smooth = prog * prog * (3.0 - 2.0 * prog)
                ang = math.radians(-88.0 * smooth)
            elif "door_slam" in actions:
                prog = max(0.0, min(1.0, (u - 0.30) / 0.25))
                ang = math.radians(-85.0 * (1.0 - prog))
            else:  # door_close
                prog = max(0.0, min(1.0, (u - 0.25) / 0.50))
                smooth = prog * prog * (3.0 - 2.0 * prog)
                ang = math.radians(-82.0 * (1.0 - smooth))
            door_piv.rotation_euler = (0.0, 0.0, ang)
            door_piv.keyframe_insert(data_path="rotation_euler", frame=f)

    # 5. Coordinated sliding Window animation (window_close / window_open / window_knock)
    win_sash = env_refs.get("window_sash")
    if win_sash is not None and ({"window_close", "window_open", "window_knock"} & actions):
        wx, wy, wz = win_sash.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            if "window_knock" in actions:
                rattle = math.sin(i * 2.8) * 0.08 if (0.28 <= u <= 0.68) else 0.0
                win_sash.location = (wx + rattle, wy + rattle * 0.5, wz)
            else:
                prog = max(0.0, min(1.0, (u - 0.32) / 0.42))
                smooth = prog * prog * (3.0 - 2.0 * prog)
                dz = (0.75 * (1.0 - smooth)) if "window_close" in actions else (0.75 * smooth)
                win_sash.location = (wx, wy, wz + dz)
            win_sash.keyframe_insert(data_path="location", frame=f)

    # 9b. Superpower town showcase animations (flying, fire blasts, lifted car)
    fly_hero = env_refs.get("fly_hero")
    if fly_hero is not None:
        fx0, fy0, fz0 = fly_hero.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            fly_hero.location = (fx0 + u * 8.5, fy0, fz0 + math.sin(u * math.pi * 4.0) * 0.35)
            fly_hero.keyframe_insert(data_path="location", frame=f)
    for idx, fb in enumerate(env_refs.get("flame_bursts", [])):
        bx0, by0, bz0 = fb.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            p = (u * 1.8 + idx * 0.25) % 1.0
            fb.location = (bx0 + p * 2.8, by0, bz0 + math.sin(p * math.pi) * 0.22)
            sc = 0.75 + 0.55 * (1.0 - p)
            fb.scale = (sc, sc, sc)
            fb.keyframe_insert(data_path="location", frame=f)
            fb.keyframe_insert(data_path="scale", frame=f)
    lift_car = env_refs.get("lift_car")
    if lift_car is not None:
        lx0, ly0, lz0 = lift_car.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            lift_car.location = (lx0, ly0, lz0 + math.sin(u * math.pi * 4.0) * 0.26)
            lift_car.rotation_euler = (0.0, math.sin(u * math.pi * 2.0) * 0.08, math.radians(15.0 * math.sin(u * math.pi)))
            lift_car.keyframe_insert(data_path="location", frame=f)
            lift_car.keyframe_insert(data_path="rotation_euler", frame=f)

    # 6. Sliding Drawer animation
    drawer = env_refs.get("drawer")
    if drawer is not None and ({"drawer_open", "drawer_close"} & actions):
        dx, dy, dz = drawer.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            prog = max(0.0, min(1.0, (u - 0.25) / 0.45))
            smooth = prog * prog * (3.0 - 2.0 * prog)
            off_y = (-0.42 * smooth) if "drawer_open" in actions else (-0.42 * (1.0 - smooth))
            drawer.location = (dx, dy + off_y, dz)
            drawer.keyframe_insert(data_path="location", frame=f)

    # 7. Chair scoot when sitting/standing
    chair = env_refs.get("chair")
    if chair is not None and "chair_scoot" in actions:
        cx, cy, cz = chair.location
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            prog = max(0.0, min(1.0, u / 0.45))
            chair.location = (cx, cy - 0.32 * prog, cz)
            chair.keyframe_insert(data_path="location", frame=f)

    # 8. Practical room lamp & streetlamp flicker / switch off
    prac = env_refs.get("practical_light")
    if prac is not None and ({"light_flicker", "light_off"} & actions):
        ld = prac["light_data"]
        base_e = prac["base_energy"]
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            if "light_off" in actions:
                ld.energy = base_e if u < 0.45 else 4.0
            else:
                dip = (0.20 <= u <= 0.42) or (0.65 <= u <= 0.85)
                ld.energy = base_e * (0.12 if (dip and i % 2 == 0) else 1.0)
            ld.keyframe_insert(data_path="energy", frame=f)

    # 9. Wall clock second hand ticking continuously
    clock_hand = env_refs.get("clock_hand")
    if clock_hand is not None:
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / total
            clock_hand.rotation_euler = (0.0, math.radians(-u * 180.0), 0.0)
            clock_hand.keyframe_insert(data_path="rotation_euler", frame=f)


def build_environment(
    env_id: str,
    frame_start: int = 1,
    frame_end: int = 1,
    env_actions: list[str] | None = None,
    lighting: str = "sunny_day",
) -> dict[str, Any]:
    """Populate scene with vibrant, interactive Roblox-style environments and animate them."""
    is_night = lighting in ("dark_secret", "tense_dusk")
    actions = set(env_actions or [])

    grass_mat = make_material("EnvGrass", (0.14, 0.74, 0.26), roughness=0.72)
    road_mat = make_material("EnvRoad", (0.14, 0.15, 0.19), roughness=0.72)
    stripe_mat = make_material("EnvRoadStripe", (0.98, 0.82, 0.14), roughness=0.45, emission_strength=0.15)
    sidewalk_mat = make_material("EnvSidewalk", (0.86, 0.88, 0.92), roughness=0.62)
    curb_mat = make_material("EnvCurb", (0.72, 0.75, 0.80), roughness=0.65)
    floor_warm = make_material("EnvFloorWarm", (0.76, 0.50, 0.28), roughness=0.48)
    rug_mat = make_material("EnvRug", (0.88, 0.26, 0.30), roughness=0.75)
    wall_cream = make_material("EnvWallCream", (0.98, 0.94, 0.84), roughness=0.58)
    wall_blue = make_material("EnvWallBlue", (0.78, 0.88, 0.98), roughness=0.58)
    concrete_mat = make_material("EnvConcrete", (0.28, 0.31, 0.38), roughness=0.70)
    dark_steel = make_material("EnvDarkSteel", (0.14, 0.16, 0.22), roughness=0.42, metallic=0.35)
    trim_white = make_material("EnvTrimWhite", (0.98, 0.98, 0.98), roughness=0.45, vibrant_boost=1.0)
    wood_mat = make_material("EnvWood", (0.58, 0.34, 0.16), roughness=0.52)

    refs: dict[str, Any] = {"trees": [], "clouds": []}

    if env_id == "residential_street":
        make_box("GrassPlane", (40.0, 40.0, 0.4), (0, 0, -0.2), grass_mat, 0.0)
        make_box("MainRoad", (40.0, 5.6, 0.44), (0, -2.5, -0.18), road_mat, 0.0)
        make_box("SidewalkNorth", (40.0, 2.4, 0.50), (0, 1.5, -0.15), sidewalk_mat, 0.02)
        make_box("SidewalkSouth", (40.0, 2.2, 0.50), (0, -6.2, -0.15), sidewalk_mat, 0.02)
        make_box("CurbNorth", (40.0, 0.24, 0.54), (0, 0.35, -0.15), curb_mat, 0.02)
        make_box("CurbSouth", (40.0, 0.24, 0.54), (0, -5.2, -0.15), curb_mat, 0.02)
        for sx in range(-14, 16, 4):
            make_box(f"RoadDash_{sx}", (1.8, 0.22, 0.46), (sx, -2.5, -0.17), stripe_mat, 0.0)
        for cx in (-1.2, -0.4, 0.4, 1.2):
            make_box(f"Crosswalk_{cx}", (0.42, 4.2, 0.46), (cx + 5.5, -2.5, -0.17), trim_white, 0.0)

        b1 = _make_building_block("HouseBlue", (-6.8, 6.4, 0), (5.5, 4.6, 4.2), (0.26, 0.66, 0.98), (0.18, 0.32, 0.72), is_night, with_animated_door=True)
        _make_building_block("HouseYellow", (0.4, 6.7, 0), (5.2, 4.6, 4.4), (1.0, 0.84, 0.24), (0.90, 0.26, 0.22), is_night)
        _make_building_block("HouseCoral", (7.6, 6.4, 0), (5.5, 4.6, 4.0), (0.98, 0.42, 0.38), (0.24, 0.68, 0.52), is_night)
        refs["door_pivot"] = b1["door_pivot"]

        # Picket fence accents
        for fx in (-9.2, -4.4, 3.6, 10.2):
            make_box(f"FenceRail_{fx}", (2.2, 0.10, 0.65), (fx, 3.3, 0.35), trim_white, 0.02)

        refs["trees"].append(_make_tree("StreetTree1", (-3.5, 2.9, 0)))
        refs["trees"].append(_make_tree("StreetTree2", (4.5, 2.9, 0)))
        refs["practical_light"] = _make_streetlamp("StreetLamp1", (-2.6, 1.4, 0), is_night)
        _make_streetlamp("StreetLamp2", (3.6, 1.4, 0), is_night)
        if {"car_swerve", "traffic_cars"} & actions:
            refs["car"] = _make_moving_car("TownCar", (-8.8, 1.35, 0.05), (0.98, 0.22, 0.26), 0.0, is_night)
            if "traffic_cars" in actions:
                refs["car2"] = _make_moving_car("TownCar2", (8.8, 2.75, 0.05), (0.16, 0.56, 0.98), 180.0, is_night)
        elif "skip_near_car" not in actions:
            refs["car"] = _make_moving_car("TownCar", (-10.5, -3.7, 0.05), (0.98, 0.22, 0.26), 0.0, is_night)
            refs["car2"] = _make_moving_car("TownCar2", (9.5, -1.25, 0.05), (0.18, 0.62, 0.98), 180.0, is_night)
        refs["clouds"].append(_make_cloud("Cloud1", (-5.0, 14.0, 11.5), 1.1))
        refs["clouds"].append(_make_cloud("Cloud2", (4.5, 16.0, 12.8), 1.3))
        if "superpower_town" in actions:
            # 1) Flying superpower NPC soaring overhead with cyan cape
            fly_piv = bpy.data.objects.new("FlyHeroPivot", None)
            bpy.context.scene.collection.objects.link(fly_piv)
            fly_piv.location = (-4.5, 2.2, 4.1)
            fly_mat = make_material("FlyCapeMat", (0.12, 0.92, 1.0), emission_strength=2.6)
            fly_suit = make_material("FlySuitMat", (0.20, 0.56, 0.98), roughness=0.3)
            make_box("FlyTorso", (0.78, 0.42, 0.85), (0, 0, 0), fly_suit, 0.03, parent=fly_piv, rotation=(0, math.radians(65), 0))
            make_box("FlyHead", (0.56, 0.56, 0.56), (0.65, 0, 0.25), make_material("FlySkin", (0.95, 0.78, 0.62)), 0.06, parent=fly_piv)
            make_box("FlyCape", (1.25, 0.52, 0.08), (-0.75, 0, 0.12), fly_mat, 0.02, parent=fly_piv)
            refs["fly_hero"] = fly_piv

            # 2) Fire-shooting superpower NPC firing animated orange flames
            fire_suit = make_material("FlameSuitMat", (0.94, 0.24, 0.18), roughness=0.35)
            fire_glow = make_material("FlameGlowMat", (1.0, 0.54, 0.08), emission_strength=4.5)
            make_box("FlameHeroBody", (0.76, 0.42, 1.45), (-3.6, 2.6, 0.95), fire_suit, 0.03)
            make_box("FlameHeroHead", (0.56, 0.56, 0.56), (-3.6, 2.6, 1.98), make_material("FlameSkin", (0.92, 0.74, 0.58)), 0.06)
            bursts: list[bpy.types.Object] = []
            for fi in range(3):
                fb = make_box(f"FlameBurst_{fi}", (0.34, 0.34, 0.34), (-2.9, 2.6, 1.35), fire_glow, 0.04)
                bursts.append(fb)
            refs["flame_bursts"] = bursts

            # 3) Super-strength NPC lifting a bright yellow car overhead
            str_suit = make_material("StrongSuitMat", (0.20, 0.80, 0.38), roughness=0.35)
            make_box("StrongHeroBody", (0.86, 0.48, 1.55), (3.6, 2.8, 0.98), str_suit, 0.03)
            make_box("StrongHeroHead", (0.58, 0.58, 0.58), (3.6, 2.8, 2.02), make_material("StrongSkin", (0.86, 0.68, 0.52)), 0.06)
            lift_piv = bpy.data.objects.new("LiftCarPivot", None)
            bpy.context.scene.collection.objects.link(lift_piv)
            lift_piv.location = (3.6, 2.8, 2.85)
            lift_mat = make_material("LiftedCarMat", (1.0, 0.84, 0.14), roughness=0.25)
            make_box("LiftedCarBody", (2.2, 1.15, 0.56), (0, 0, 0), lift_mat, 0.05, parent=lift_piv)
            make_box("LiftedCarCab", (1.2, 1.0, 0.46), (0, 0, 0.44), make_material("LiftCab", (0.68, 0.90, 1.0)), 0.04, parent=lift_piv)
            refs["lift_car"] = lift_piv

    elif env_id in ("house", "kitchen", "hospital"):
        is_hosp = env_id == "hospital"
        make_box("RoomFloor", (18.0, 18.0, 0.3), (0, 0, -0.15), sidewalk_mat if is_hosp else floor_warm, 0.0)
        if not is_hosp:
            make_box("RoomRug", (4.6, 3.2, 0.04), (0.0, 0.8, 0.02), rug_mat, 0.02)
        wall_col = make_material("HospitalWall", (0.86, 0.94, 1.0), roughness=0.52) if is_hosp else wall_blue
        # Back wall built around a real openable window frame!
        make_box("BackWallLow", (18.0, 0.4, 1.6), (0, 6.2, 0.8), wall_col, 0.02)
        make_box("BackWallHigh", (18.0, 0.4, 6.2), (0, 6.2, 6.9), wall_col, 0.02)
        make_box("BackWallL", (7.4, 0.4, 2.2), (-5.3, 6.2, 2.7), wall_col, 0.02)
        make_box("BackWallR", (7.4, 0.4, 2.2), (5.3, 6.2, 2.7), wall_col, 0.02)
        make_box("Baseboard", (18.0, 0.46, 0.24), (0, 6.18, 0.12), trim_white, 0.01)

        # Framed animated window in back wall (center x=0, z=2.7) + swaying curtains
        make_box("WinFrameOuter", (3.4, 0.48, 2.3), (0, 6.16, 2.7), trim_white, 0.02)
        win_sky_col = (0.14, 0.16, 0.42) if is_night else (0.48, 0.84, 1.0)
        win_pane_mat = make_material("RoomWinGlass", win_sky_col, roughness=0.1, emission_strength=0.65, alpha=0.55)
        sash = make_box("WindowSash", (3.0, 0.16, 1.9), (0.0, 6.14, 2.7), win_pane_mat, 0.02)
        refs["window_sash"] = sash
        curtain_mat = make_material("CurtainMat", (0.94, 0.34, 0.44), roughness=0.7)
        c_l = make_box("CurtainL", (0.55, 0.12, 2.1), (-1.45, 5.95, 2.7), curtain_mat, 0.03)
        c_r = make_box("CurtainR", (0.55, 0.12, 2.1), (1.45, 5.95, 2.7), curtain_mat, 0.03)
        refs["curtains"] = [c_l, c_r]

        # Ceiling fan rotating continuously
        fan_piv = bpy.data.objects.new("CeilingFanPivot", None)
        bpy.context.scene.collection.objects.link(fan_piv)
        fan_piv.location = (0.0, 2.2, 7.6)
        make_cylinder("FanHub", 0.24, 0.25, (0, 0, 0), dark_steel, parent=fan_piv)
        make_box("FanBlade1", (2.6, 0.28, 0.06), (0, 0, -0.05), wood_mat, 0.02, parent=fan_piv)
        make_box("FanBlade2", (0.28, 2.6, 0.06), (0, 0, -0.05), wood_mat, 0.02, parent=fan_piv)
        refs["ceiling_fan"] = fan_piv

        # Corner staircase
        for st in range(4):
            make_box(f"RoomStair_{st}", (1.6, 0.55, 0.35), (5.8, 3.2 + st * 0.55, 0.18 + st * 0.35), wood_mat, 0.02)

        # Hinged interior door on left back corner
        door_piv = bpy.data.objects.new("RoomDoorPivot", None)
        bpy.context.scene.collection.objects.link(door_piv)
        door_piv.location = (-3.6, 5.95, 0.0)
        make_box("RoomDoorFrame", (1.36, 0.20, 2.45), (-2.95, 5.98, 1.22), trim_white, 0.02)
        door_mat = make_material("RoomDoorMat", (0.52, 0.28, 0.14), roughness=0.45)
        make_box("RoomDoorLeaf", (1.16, 0.12, 2.28), (0.58, 0.0, 1.14), door_mat, 0.02, parent=door_piv)
        refs["door_pivot"] = door_piv

        make_box("LeftWall", (0.4, 18.0, 10.0), (-7.2, 0, 5.0), wall_col, 0.02)
        make_box("RightWall", (0.4, 18.0, 10.0), (7.2, 0, 5.0), wall_col, 0.02)
        make_box("Ceiling", (18.0, 18.0, 0.3), (0, 0, 9.8), wall_cream, 0.0)

        # Desk with animated drawer + chair + wall clock + practical lamp
        make_box("RoomDesk", (2.2, 1.0, 0.92), (2.5, 4.6, 0.46), wood_mat, 0.02)
        drawer_mat = make_material("DrawerMat", (0.28, 0.56, 0.94), roughness=0.4)
        refs["drawer"] = make_box("DeskDrawer", (0.88, 0.86, 0.26), (2.5, 4.52, 0.68), drawer_mat, 0.02)
        chair_piv = bpy.data.objects.new("RoomChairPivot", None)
        bpy.context.scene.collection.objects.link(chair_piv)
        chair_piv.location = (2.5, 3.6, 0.0)
        make_box("RoomChairSeat", (0.65, 0.65, 0.10), (0, 0, 0.48), wood_mat, 0.02, parent=chair_piv)
        make_box("RoomChairBack", (0.65, 0.10, 0.65), (0, 0.28, 0.82), wood_mat, 0.02, parent=chair_piv)
        refs["chair"] = chair_piv

        # Wall Clock on right back wall
        clock_face = make_material("WallClockFace", (0.98, 0.98, 1.0), emission_strength=0.4)
        clock_hand_mat = make_material("WallClockHand", (0.95, 0.14, 0.18), emission_strength=1.5)
        make_cylinder("WallClockRim", 0.55, 0.12, (2.6, 5.95, 3.5), dark_steel, rotation=(math.radians(90), 0, 0))
        make_cylinder("WallClockFace", 0.46, 0.14, (2.6, 5.93, 3.5), clock_face, rotation=(math.radians(90), 0, 0))
        refs["clock_hand"] = make_box("WallClockHand", (0.06, 0.06, 0.36), (2.6, 5.84, 3.62), clock_hand_mat, 0.0)

        # Practical Room Lamp
        lamp_bulb_mat = make_material("RoomLampMat", (1.0, 0.88, 0.54), emission_strength=3.5, force_unique=True)
        make_cylinder("LampPost", 0.08, 2.2, (-4.2, 4.8, 1.1), dark_steel)
        make_cylinder("LampShade", 0.38, 0.42, (-4.2, 4.8, 2.3), lamp_bulb_mat)
        pt = bpy.data.lights.new("RoomPracticalLight", type="POINT")
        pt.energy = 190.0 if is_night else 90.0
        pt.color = (1.0, 0.86, 0.58)
        pt_obj = bpy.data.objects.new("RoomPracticalLight", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (-4.2, 4.8, 2.15)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": lamp_bulb_mat, "base_energy": pt.energy}

        if env_id == "kitchen":
            counter_mat = make_material("CounterMat", (0.90, 0.94, 0.98), roughness=0.35)
            make_box("KitchenCounter", (5.5, 1.2, 1.1), (0, 5.1, 0.55), counter_mat, 0.02)
        elif "party_room" in actions:
            for bx, col in ((-2.8, (1.0, 0.24, 0.38)), (0.0, (0.16, 0.86, 1.0)), (2.8, (1.0, 0.84, 0.18))):
                b_mat = make_material(f"PartyLight_{bx}", col, emission_strength=3.2)
                make_box(f"PartyLantern_{bx}", (0.55, 0.55, 0.65), (bx, 3.6, 4.4), b_mat, 0.08)
        elif "bed_scene" in actions:
            bed_mat = make_material("BedBlanketMat", (0.20, 0.36, 0.68), roughness=0.65)
            make_box("BedFrame", (2.6, 3.2, 0.55), (0.0, 1.3, 0.28), wood_mat, 0.03)
            make_box("BedMattress", (2.35, 2.95, 0.35), (0.0, 1.3, 0.62), trim_white, 0.04)
            make_box("BedBlanket", (2.38, 2.0, 0.38), (0.0, 0.85, 0.65), bed_mat, 0.04)
            make_box("BedPillow", (1.6, 0.65, 0.24), (0.0, 2.35, 0.86), trim_white, 0.05)
        elif is_hosp:
            teal_mat = make_material("HospitalStripe", (0.12, 0.72, 0.78), roughness=0.45)
            red_mat = make_material("HospitalCross", (0.96, 0.16, 0.22), roughness=0.35)
            make_box("WallStripe", (13.8, 0.44, 0.35), (0, 5.98, 1.4), teal_mat, 0.01)
            make_box("CrossV", (0.35, 0.12, 1.1), (0, 5.75, 4.2), red_mat, 0.01)
            make_box("CrossH", (1.1, 0.12, 0.35), (0, 5.75, 4.2), red_mat, 0.01)

    elif env_id == "school":
        make_box("SchoolFloor", (22.0, 22.0, 0.3), (0, 0, -0.15), sidewalk_mat, 0.0)
        b = _make_building_block("SchoolMain", (0, 7.2, 0), (14.0, 5.5, 6.2), (0.94, 0.42, 0.26), (0.24, 0.32, 0.52), is_night, with_animated_door=True)
        refs["door_pivot"] = b["door_pivot"]
        board_mat = make_material("ChalkboardMat", (0.10, 0.44, 0.22), roughness=0.65)
        make_box("SchoolBoard", (4.4, 0.2, 2.0), (0, 4.2, 2.2), board_mat, 0.02)
        clock_face = make_material("SchoolClockFace", (0.98, 0.98, 1.0), emission_strength=0.5)
        clock_hand_mat = make_material("SchoolClockHand", (0.95, 0.14, 0.18), emission_strength=1.8)
        make_cylinder("SchoolClockRim", 0.52, 0.12, (3.1, 4.1, 3.1), dark_steel, rotation=(math.radians(90), 0, 0))
        make_cylinder("SchoolClockFace", 0.44, 0.14, (3.1, 4.08, 3.1), clock_face, rotation=(math.radians(90), 0, 0))
        refs["clock_hand"] = make_box("SchoolClockHand", (0.06, 0.06, 0.34), (3.1, 3.99, 3.22), clock_hand_mat, 0.0)
        refs["trees"].append(_make_tree("SchoolTree1", (-6.2, 3.2, 0)))
        refs["clouds"].append(_make_cloud("SchoolCloud1", (0.0, 15.0, 12.0), 1.2))

    elif env_id in ("town_hall", "mansion"):
        make_box("PlazaFloor", (32.0, 32.0, 0.3), (0, 0, -0.15), sidewalk_mat, 0.0)
        hall_col = (0.96, 0.94, 0.88) if env_id == "town_hall" else (0.94, 0.82, 0.56)
        b = _make_building_block("GrandHall", (0, 8.2, 0), (13.0, 6.5, 7.0), hall_col, (0.20, 0.38, 0.82), is_night, with_animated_door=True)
        refs["door_pivot"] = b["door_pivot"]
        for px in (-4.4, -2.2, 2.2, 4.4):
            make_cylinder(f"Pillar_{px}", 0.32, 5.2, (px, 4.5, 2.6), wall_cream)
        refs["trees"].append(_make_tree("PlazaTree1", (-7.0, 3.8, 0)))
        refs["trees"].append(_make_tree("PlazaTree2", (7.0, 3.8, 0)))

    elif env_id == "shop":
        make_box("ShopPlaza", (24.0, 24.0, 0.3), (0, 0, -0.15), sidewalk_mat, 0.0)
        b = _make_building_block("BakeryShop", (0, 6.5, 0), (9.0, 5.0, 4.8), (1.0, 0.66, 0.74), (0.94, 0.22, 0.34), is_night, with_animated_door=True)
        refs["door_pivot"] = b["door_pivot"]
        awning_mat = make_material("ShopAwning", (0.98, 0.24, 0.26), roughness=0.45)
        make_box("Awning", (8.8, 1.8, 0.25), (0, 3.3, 3.0), awning_mat, 0.02, rotation=(math.radians(15), 0, 0))

    elif env_id in ("library_plaza", "police_street"):
        is_police = env_id == "police_street"
        effective_night = is_night and not is_police
        cobble_mat = make_material("LibCobble", (0.44, 0.43, 0.46), roughness=0.78)
        make_box("LibGrassBase", (60.0, 60.0, 0.3), (0, 2.0, -0.22), grass_mat, 0.0)
        make_box("LibPlazaStone", (26.0, 28.0, 0.32), (0, -2.5, -0.14), cobble_mat, 0.02)
        # Distant mountains & trees enclosing horizon like Reference town square
        mtn_mat = make_material("MtnGreen", (0.22, 0.42, 0.28), roughness=0.82)
        snow_mat = make_material("MtnSnow", (0.95, 0.97, 1.0), roughness=0.65, vibrant_boost=1.0)
        make_box("MtnL", (24.0, 12.0, 16.0), (-14.0, 32.0, 7.5), mtn_mat, 0.2, rotation=(0, 0, 0.35))
        make_box("MtnR", (26.0, 12.0, 18.0), (14.0, 34.0, 8.5), mtn_mat, 0.2, rotation=(0, 0, -0.30))
        make_box("MtnPeak", (18.0, 10.0, 22.0), (0.0, 38.0, 10.5), mtn_mat, 0.25)
        make_box("MtnSnowCap", (9.5, 6.0, 4.5), (0.0, 37.5, 20.5), snow_mat, 0.2)

        # Grand 3-story Brick & Limestone TOWN LIBRARY
        lib_brick = make_material("LibraryBrick", (0.58, 0.24, 0.20), roughness=0.62)
        lib_stone = make_material("LibraryStone", (0.86, 0.84, 0.78), roughness=0.52)
        lib_roof = make_material("LibrarySlate", (0.16, 0.20, 0.28), roughness=0.48)
        make_box("LibMainHall", (14.0, 8.0, 7.2), (0, 11.5, 3.6), lib_brick, 0.04)
        make_box("LibRoofBase", (14.8, 8.6, 0.9), (0, 11.5, 7.6), lib_roof, 0.04)
        # Ghostly hidden 4th floor attic tier above!
        f4_glow = make_material("LibF4Glow", (0.55, 0.18, 0.92), emission_strength=2.6 if effective_night else 0.15)
        make_box("LibFourthTier", (9.2, 6.2, 2.4), (0, 11.8, 9.2), lib_stone, 0.04)
        make_box("LibFourthRoof", (10.0, 6.8, 0.8), (0, 11.8, 10.8), lib_roof, 0.05)
        make_box("LibFourthWindow", (3.6, 0.22, 1.15), (0, 8.65, 9.2), f4_glow, 0.02)
        # Classical entrance columns & TOWN LIBRARY marquee
        for px in (-4.4, -2.2, 2.2, 4.4):
            make_cylinder(f"LibCol_{px}", 0.34, 6.4, (px, 7.1, 3.2), lib_stone)
        make_box("LibHeader", (11.2, 1.4, 1.1), (0, 7.3, 6.6), lib_stone, 0.03)
        gold_sign_m = make_material("LibGoldTxt", (1.0, 0.84, 0.24), emission_strength=2.4)
        make_text_sign("LibTitleSign", "TOWN LIBRARY", (0.0, 6.55, 6.6), (math.radians(90), 0.0, 0.0), 0.36, gold_sign_m)
        # Animated oak double doorway
        door_piv = bpy.data.objects.new("LibDoorPivot", None)
        bpy.context.scene.collection.objects.link(door_piv)
        door_piv.location = (-1.1, 7.4, 0.0)
        make_box("LibOakDoor", (2.2, 0.24, 3.1), (1.1, 0.0, 1.55), wood_mat, 0.03, parent=door_piv)
        refs["door_pivot"] = door_piv
        # Illuminated tall library windows
        win_col_lib = (0.98, 0.82, 0.38) if effective_night else (0.62, 0.88, 1.0)
        win_m_lib = make_material("LibTallWin", win_col_lib, emission_strength=1.8 if effective_night else 0.35)
        for wx in (-5.4, -3.3, 3.3, 5.4):
            for wz in (2.2, 4.8):
                make_box(f"LibWin_{wx}_{wz}", (1.15, 0.16, 1.45), (wx, 7.45, wz), win_m_lib, 0.02)

        # Flanking Tudor town cottages & overhead string bunting flags (Reference bar!)
        _make_building_block("TudorL", (-11.2, 9.2, 0), (5.8, 5.4, 4.8), (0.96, 0.92, 0.82), (0.26, 0.42, 0.24), effective_night)
        _make_building_block("TudorR", (11.2, 9.2, 0), (5.8, 5.4, 4.8), (0.94, 0.86, 0.68), (0.86, 0.68, 0.22), effective_night)
        bunting_cols = ((0.96, 0.18, 0.22), (0.18, 0.62, 0.98), (1.0, 0.82, 0.16), (0.22, 0.84, 0.38), (0.72, 0.24, 0.96))
        make_cylinder("BuntingWire", 0.03, 19.0, (0, 5.2, 5.6), dark_steel, rotation=(0, math.radians(90), 0))
        for fi in range(11):
            fx = -8.0 + fi * 1.6
            fmat = make_material(f"BuntFlag_{fi % 5}", bunting_cols[fi % 5], roughness=0.4)
            make_box(f"BuntPennant_{fi}", (0.42, 0.06, 0.52), (fx, 5.2, 5.32), fmat, 0.01, rotation=(0, math.radians(45), 0))

        refs["practical_light"] = _make_streetlamp("LibLampL", (-5.5, 4.5, 0), effective_night)
        _make_streetlamp("LibLampR", (5.5, 4.5, 0), effective_night)
        refs["trees"].append(_make_tree("LibTreeL", (-8.5, 3.8, 0)))
        refs["trees"].append(_make_tree("LibTreeR", (8.5, 3.8, 0)))
        refs["clouds"].append(_make_cloud("LibCloud1", (-4.5, 22.0, 14.0), 1.35))
        refs["clouds"].append(_make_cloud("LibCloud2", (4.5, 24.0, 15.0), 1.25))

        if is_police:
            tape_y = make_material("PoliceTapeMat", (1.0, 0.84, 0.08), emission_strength=1.2)
            make_box("CrimeTape1", (10.5, 0.12, 0.16), (0.0, 4.8, 1.05), tape_y, 0.01, rotation=(0, math.radians(2), 0))
            make_box("CrimeTape2", (10.5, 0.12, 0.16), (0.0, 4.8, 0.65), tape_y, 0.01, rotation=(0, math.radians(-2), 0))
            make_text_sign("PoliceTapeTxt", "POLICE LINE - DO NOT CROSS", (0.0, 4.70, 1.05), (math.radians(90), 0.0, 0.0), 0.15, dark_steel)

    elif env_id == "library_foyer":
        mahogany = make_material("LibMahogany", (0.30, 0.14, 0.08), roughness=0.52)
        marble_floor = make_material("LibMarble", (0.22, 0.24, 0.28), roughness=0.35)
        make_box("FoyerFloor", (20.0, 20.0, 0.3), (0, 0, -0.15), marble_floor, 0.0)
        make_box("FoyerBackWall", (18.0, 0.5, 9.0), (0, 7.2, 4.5), mahogany, 0.02)
        make_box("FoyerLWall", (0.5, 18.0, 9.0), (-6.8, 0, 4.5), mahogany, 0.02)
        make_box("FoyerRWall", (0.5, 18.0, 9.0), (6.8, 0, 4.5), mahogany, 0.02)
        # Towering bookshelves stacked with colorful books
        book_mats = (
            make_material("BookRed", (0.86, 0.18, 0.20), roughness=0.45),
            make_material("BookBlue", (0.18, 0.44, 0.88), roughness=0.45),
            make_material("BookGold", (0.94, 0.72, 0.16), roughness=0.45),
            make_material("BookGreen", (0.18, 0.66, 0.34), roughness=0.45),
        )
        for sx in (-5.6, -3.4, 3.4, 5.6):
            make_box(f"Shelf_{sx}", (1.6, 0.75, 5.6), (sx, 6.5, 2.8), mahogany, 0.02)
            for b_tier in range(4):
                z_b = 1.0 + b_tier * 1.15
                for bi in range(4):
                    make_box(f"Bk_{sx}_{b_tier}_{bi}", (0.28, 0.45, 0.78), (sx - 0.52 + bi * 0.34, 6.18, z_b), book_mats[(bi + b_tier) % 4], 0.01)
        # Bottom steps hinting at central staircase
        for st_i in range(6):
            make_box(f"FoyerStep_{st_i}", (3.2, 0.55, 0.28), (0.0, 4.6 + st_i * 0.45, 0.14 + st_i * 0.28), mahogany, 0.01)
        bulb_m = make_material("FoyerBulb", (1.0, 0.84, 0.48), emission_strength=3.6, force_unique=True)
        make_box("ChandelierRod", (0.12, 0.12, 2.2), (0, 2.5, 7.6), dark_steel, 0.01)
        make_box("ChandelierBulb", (0.75, 0.75, 0.45), (0, 2.5, 6.4), bulb_m, 0.06)
        pt = bpy.data.lights.new("FoyerLamp", type="POINT")
        pt.energy = 240.0
        pt.color = (1.0, 0.80, 0.46)
        pt_obj = bpy.data.objects.new("FoyerLamp", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 2.0, 5.8)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": bulb_m, "base_energy": 240.0}

    elif env_id == "library_staircase":
        oak_dark = make_material("StairOak", (0.26, 0.14, 0.09), roughness=0.58)
        step_glow = make_material("StepEdgeGlow", (0.18, 0.82, 1.0), emission_strength=1.4)
        wall_st = make_material("StairWall", (0.12, 0.10, 0.16), roughness=0.65)
        make_box("StairBaseFloor", (14.0, 22.0, 0.3), (0, 0, -0.15), oak_dark, 0.0)
        make_box("StairWallL", (0.5, 22.0, 12.0), (-3.8, 2.0, 6.0), wall_st, 0.02)
        make_box("StairWallR", (0.5, 22.0, 12.0), (3.8, 2.0, 6.0), wall_st, 0.02)
        # 33 visible ascending steps with brass handrails receding upward
        for si in range(33):
            sy = 1.2 + si * 0.42
            sz = 0.16 + si * 0.24
            make_box(f"LibStep_{si + 1}", (3.8, 0.44, 0.26), (0.0, sy, sz), oak_dark, 0.01)
            if (si + 1) in (29, 30, 31, 32):
                make_box(f"StepStrip_{si + 1}", (3.82, 0.06, 0.06), (0.0, sy - 0.20, sz + 0.13), step_glow, 0.01)
        brass_rail = make_material("StairBrass", (0.88, 0.70, 0.22), roughness=0.25, metallic=0.75)
        make_box("RailL", (0.12, 14.5, 0.12), (-1.95, 7.8, 4.9), brass_rail, 0.02, rotation=(math.radians(30), 0, 0))
        make_box("RailR", (0.12, 14.5, 0.12), (1.95, 7.8, 4.9), brass_rail, 0.02, rotation=(math.radians(30), 0, 0))
        sconce_m = make_material("StairSconce", (1.0, 0.42, 0.18), emission_strength=3.8, force_unique=True)
        for sx in (-3.45, 3.45):
            make_box(f"Sconce_{sx}", (0.24, 0.24, 0.45), (sx, 3.5, 3.4), sconce_m, 0.02)
        pt = bpy.data.lights.new("StairLight", type="POINT")
        pt.energy = 190.0
        pt.color = (1.0, 0.56, 0.28)
        pt_obj = bpy.data.objects.new("StairLight", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 2.2, 4.6)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": sconce_m, "base_energy": 190.0}

    elif env_id == "library_fourth_floor":
        floor4_oak = make_material("F4Oak", (0.14, 0.09, 0.07), roughness=0.75)
        wall4 = make_material("F4Wall", (0.08, 0.07, 0.11), roughness=0.78)
        red_emerg = make_material("F4EmergRed", (1.0, 0.10, 0.14), emission_strength=4.5, force_unique=True)
        make_box("F4Floor", (20.0, 24.0, 0.3), (0, 0, -0.15), floor4_oak, 0.0)
        make_box("F4BackWall", (20.0, 0.5, 8.0), (0, 8.5, 4.0), wall4, 0.02)
        make_box("F4WallL", (0.5, 24.0, 8.0), (-6.2, 0, 4.0), wall4, 0.02)
        make_box("F4WallR", (0.5, 24.0, 8.0), (6.2, 0, 4.0), wall4, 0.02)
        # Crooked looming abandoned bookshelves closing in
        for idx, (sx, sy, tilt) in enumerate(((-4.2, 3.6, 0.06), (4.2, 3.6, -0.06), (-4.0, 6.6, -0.05), (4.0, 6.6, 0.05))):
            make_box(f"F4Shelf_{idx}", (1.8, 1.2, 5.8), (sx, sy, 2.9), floor4_oak, 0.03, rotation=(0, tilt, 0))
        make_box("F4EmergStrip", (0.75, 0.25, 0.22), (0, 8.2, 5.4), red_emerg, 0.02)
        make_text_sign("F4WallSign", "4TH FLOOR", (0.0, 8.15, 6.2), (math.radians(90), 0.0, 0.0), 0.34, red_emerg)
        pt = bpy.data.lights.new("F4HorrorLight", type="POINT")
        pt.energy = 115.0
        pt.color = (1.0, 0.26, 0.32)
        pt_obj = bpy.data.objects.new("F4HorrorLight", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 2.2, 4.5)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": red_emerg, "base_energy": 115.0}

    elif env_id in ("warehouse", "secret_room"):
        make_box("DarkFloor", (18.0, 18.0, 0.3), (0, 0, -0.15), concrete_mat, 0.0)
        make_box("WallBack", (18.0, 0.5, 6.0), (0, 6.5, 3.0), dark_steel, 0.02)
        make_box("WallL", (0.5, 18.0, 6.0), (-7.0, 0, 3.0), dark_steel, 0.02)
        make_box("WallR", (0.5, 18.0, 6.0), (7.0, 0, 3.0), dark_steel, 0.02)
        crate_mat = make_material("CrateMat", (0.72, 0.46, 0.20), roughness=0.6)
        make_box("CrateStack1", (1.6, 1.6, 1.6), (-4.2, 4.0, 0.8), crate_mat, 0.03)
        make_box("CrateStack2", (1.4, 1.4, 1.4), (4.2, 4.2, 0.7), crate_mat, 0.03)
        beacon_mat = make_material("WarehouseBeacon", (1.0, 0.42, 0.12), emission_strength=4.0, force_unique=True)
        make_box("HazardLight", (0.4, 0.4, 0.3), (0.0, 6.1, 4.8), beacon_mat, 0.02)
        pt = bpy.data.lights.new("WarehouseLamp", type="POINT")
        pt.energy = 210.0
        pt.color = (1.0, 0.65, 0.32)
        pt_obj = bpy.data.objects.new("WarehouseLamp", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 3.2, 4.4)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": beacon_mat, "base_energy": 210.0}

    elif env_id == "casino":
        carpet_mat = make_material("CasinoCarpet", (0.64, 0.08, 0.24), roughness=0.65)
        gold_trim = make_material("CasinoGold", (1.0, 0.80, 0.16), roughness=0.25, metallic=0.6, emission_strength=0.6)
        neon_mag = make_material("CasinoNeonMag", (1.0, 0.16, 0.74), emission_strength=3.5)
        neon_cyan = make_material("CasinoNeonCyan", (0.12, 0.92, 1.0), emission_strength=3.5)
        make_box("CasinoFloor", (20.0, 20.0, 0.3), (0, 0, -0.15), carpet_mat, 0.0)
        make_box("CasinoBackWall", (20.0, 0.4, 8.0), (0, 6.2, 4.0), dark_steel, 0.02)
        make_box("CasinoLeftWall", (0.4, 20.0, 8.0), (-7.5, 0, 4.0), dark_steel, 0.02)
        make_box("CasinoRightWall", (0.4, 20.0, 8.0), (7.5, 0, 4.0), dark_steel, 0.02)
        make_box("CasinoNeonBar1", (12.0, 0.16, 0.26), (0, 5.95, 4.8), neon_mag, 0.02)
        make_box("CasinoNeonBar2", (12.0, 0.16, 0.26), (0, 5.95, 3.8), neon_cyan, 0.02)
        make_box("CasinoSign", (5.2, 0.22, 1.1), (0, 5.85, 5.6), gold_trim, 0.03)
        pt = bpy.data.lights.new("CasinoSpot", type="POINT")
        pt.energy = 240.0
        pt.color = (1.0, 0.82, 0.42)
        pt_obj = bpy.data.objects.new("CasinoSpot", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 1.5, 4.8)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": neon_mag, "base_energy": 240.0}

    elif env_id == "electronics_store":
        make_box("StoreFloor", (20.0, 20.0, 0.3), (0, 0, -0.15), sidewalk_mat, 0.0)
        wall_store = make_material("StoreWall", (0.16, 0.22, 0.38), roughness=0.45)
        neon_blue = make_material("StoreNeonBlue", (0.14, 0.82, 1.0), emission_strength=3.2)
        neon_violet = make_material("StoreNeonViolet", (0.82, 0.20, 1.0), emission_strength=3.2)
        make_box("StoreBackWall", (20.0, 0.4, 8.0), (0, 6.2, 4.0), wall_store, 0.02)
        make_box("StoreLWall", (0.4, 20.0, 8.0), (-7.5, 0, 4.0), wall_store, 0.02)
        make_box("StoreRWall", (0.4, 20.0, 8.0), (7.5, 0, 4.0), wall_store, 0.02)
        make_box("StoreNeonTop", (12.0, 0.18, 0.24), (0, 5.95, 5.2), neon_blue, 0.02)
        make_box("StoreNeonMid", (12.0, 0.18, 0.24), (0, 5.95, 4.2), neon_violet, 0.02)
        # Display shelves + wall TVs
        for sx in (-3.6, 3.6):
            make_box(f"StoreShelf_{sx}", (2.4, 0.8, 2.2), (sx, 5.2, 1.1), wood_mat, 0.02)
            make_box(f"StoreWallTV_{sx}", (2.0, 0.15, 1.2), (sx, 5.92, 3.1), neon_blue, 0.02)
        door_piv = bpy.data.objects.new("StoreDoorPivot", None)
        bpy.context.scene.collection.objects.link(door_piv)
        door_piv.location = (-1.0, 5.95, 0.0)
        glass_door = make_material("StoreGlassDoor", (0.58, 0.90, 1.0), alpha=0.5, emission_strength=0.6)
        make_box("StoreDoorLeaf", (1.3, 0.12, 2.4), (0.65, 0, 1.2), glass_door, 0.02, parent=door_piv)
        refs["door_pivot"] = door_piv
        pt = bpy.data.lights.new("StoreLight", type="POINT")
        pt.energy = 230.0
        pt.color = (0.88, 0.94, 1.0)
        pt_obj = bpy.data.objects.new("StoreLight", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 1.5, 4.8)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": neon_blue, "base_energy": 230.0}

    elif env_id == "bank_cctv":
        make_box("BankFloor", (20.0, 20.0, 0.3), (0, 0, -0.15), sidewalk_mat, 0.0)
        bank_wall = make_material("BankWall", (0.20, 0.28, 0.36), roughness=0.45)
        rec_red = make_material("CCTVRecRed", (1.0, 0.12, 0.16), emission_strength=5.0)
        hud_green = make_material("CCTVHudGreen", (0.36, 1.0, 0.48), emission_strength=4.2, vibrant_boost=1.0)
        make_box("BankBackWall", (20.0, 0.4, 8.0), (0, 6.2, 4.0), bank_wall, 0.02)
        make_box("BankLWall", (0.4, 20.0, 8.0), (-7.5, 0, 4.0), bank_wall, 0.02)
        make_box("BankRWall", (0.4, 20.0, 8.0), (7.5, 0, 4.0), bank_wall, 0.02)
        for px in (-4.0, 4.0):
            make_cylinder(f"BankPillar_{px}", 0.34, 5.2, (px, 4.6, 2.6), trim_white)
        make_box("CCTVRecLight", (0.28, 0.28, 0.28), (2.4, 5.8, 4.6), rec_red, 0.02)
        make_text_sign("CCTVHudStamp", "REC  CAM-03  02:14:09", (0.0, 5.85, 5.2), (math.radians(90), 0, 0), 0.24, hud_green)
        # Heavy bank door that swings open by itself!
        door_piv = bpy.data.objects.new("BankDoorPivot", None)
        bpy.context.scene.collection.objects.link(door_piv)
        door_piv.location = (-1.1, 5.8, 0.0)
        vault_steel = make_material("BankDoorSteel", (0.48, 0.54, 0.62), roughness=0.3, metallic=0.75)
        make_box("BankDoorLeaf", (1.6, 0.18, 2.6), (0.8, 0, 1.3), vault_steel, 0.03, parent=door_piv)
        refs["door_pivot"] = door_piv
        pt = bpy.data.lights.new("BankSpot", type="POINT")
        pt.energy = 210.0
        pt.color = (0.72, 0.90, 1.0)
        pt_obj = bpy.data.objects.new("BankSpot", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, 1.5, 4.8)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": rec_red, "base_energy": 210.0}

    elif env_id == "news_studio":
        studio_wall = make_material("StudioWallMat", (0.08, 0.12, 0.26), roughness=0.38)
        red_banner = make_material("StudioRedBanner", (0.94, 0.10, 0.18), emission_strength=3.6)
        blue_trim = make_material("StudioBlueGlow", (0.14, 0.58, 1.0), emission_strength=3.0)
        desk_mat = make_material("StudioDeskMat", (0.16, 0.22, 0.42), roughness=0.25)
        make_box("StudioFloor", (20.0, 20.0, 0.3), (0, 0, -0.15), dark_steel, 0.0)
        make_box("StudioBackWall", (20.0, 0.4, 8.0), (0, 6.0, 4.0), studio_wall, 0.02)
        make_box("StudioScreenFrame", (6.4, 0.2, 2.8), (0, 5.75, 3.3), blue_trim, 0.03)
        make_box("StudioScreenRed", (5.9, 0.24, 2.3), (0, 5.70, 3.3), red_banner, 0.02)
        make_text_sign("StudioScreenTxt", "BREAKING\nNEWS", (0.0, 5.52, 3.3), (math.radians(90), 0, 0), 0.36, trim_white)
        # Anchor news desk in front of seated anchor
        make_box("NewsAnchorDesk", (3.2, 1.0, 0.92), (0.0, -0.65, 0.46), desk_mat, 0.04)
        make_box("NewsDeskStripe", (3.25, 0.12, 0.20), (0.0, -1.14, 0.72), red_banner, 0.01)
        make_box("NewsLowerThirdBar", (3.8, 0.12, 0.46), (0.0, -1.25, 0.34), red_banner, 0.02)
        lt_text = "THE INVISIBLE MAN" if "news_invisible" in actions else "PLANETARY CRISIS!"
        make_text_sign("NewsLowerThirdTxt", lt_text, (0.0, -1.34, 0.34), (math.radians(90), 0, 0), 0.16, trim_white)
        pt = bpy.data.lights.new("StudioKeySpot", type="POINT")
        pt.energy = 260.0
        pt.color = (0.92, 0.96, 1.0)
        pt_obj = bpy.data.objects.new("StudioKeySpot", pt)
        bpy.context.scene.collection.objects.link(pt_obj)
        pt_obj.location = (0.0, -2.5, 4.5)
        refs["practical_light"] = {"light_data": pt, "bulb_mat": red_banner, "base_energy": 260.0}

    elif env_id == "rooftop_pool":
        make_box("PoolGround", (34.0, 34.0, 0.3), (0, 0, -0.15), sidewalk_mat, 0.0)
        pool_rim = make_material("PoolRim", (0.98, 0.98, 0.99), roughness=0.35, vibrant_boost=1.0)
        water_mat = make_material("PoolWater", (0.10, 0.84, 1.0), roughness=0.12, emission_strength=0.75)
        make_box("PoolBorder", (6.8, 5.2, 0.55), (0, 0.2, 0.22), pool_rim, 0.04)
        make_box("PoolWaterSurface", (5.8, 4.2, 0.60), (0, 0.2, 0.26), water_mat, 0.02)
        # Tall building behind Alex's jump
        _make_building_block("JumpTower", (0, 5.8, 0), (5.5, 4.2, 5.6), (0.28, 0.62, 0.98), (1.0, 0.78, 0.18), False)
        refs["trees"].append(_make_tree("PoolTreeL", (-5.5, 3.5, 0)))
        refs["trees"].append(_make_tree("PoolTreeR", (5.5, 3.5, 0)))
        refs["clouds"].append(_make_cloud("PoolCloud1", (-3.2, 14.0, 12.0), 1.15))
        splashes: list[bpy.types.Object] = []
        splash_mat = make_material("SplashDropMat", (0.72, 0.96, 1.0), emission_strength=1.4)
        for s_idx in range(8):
            sp = make_box(f"PoolSplash_{s_idx}", (0.28, 0.28, 0.28), (0.0, 0.0, 0.65), splash_mat, 0.04)
            splashes.append(sp)
        refs["splashes"] = splashes

    else:  # park or fallback
        make_box("ParkGrass", (32.0, 32.0, 0.3), (0, 0, -0.15), grass_mat, 0.0)
        make_box("ParkPath", (28.0, 3.2, 0.34), (0, 0, -0.13), sidewalk_mat, 0.01)
        refs["trees"].append(_make_tree("ParkTree1", (-4.5, 4.2, 0)))
        refs["trees"].append(_make_tree("ParkTree2", (4.5, 4.2, 0)))
        refs["trees"].append(_make_tree("ParkTree3", (0.0, 6.5, 0)))
        refs["clouds"].append(_make_cloud("ParkCloud1", (-3.5, 14.0, 12.0), 1.15))

    # Optional golden sunlight shaft for dramatic twist reveals
    if "sunlight_beam" in actions:
        beam_mat = make_material("SunlightBeamMat", (1.0, 0.90, 0.48), emission_strength=1.4, alpha=0.22)
        make_cylinder("SunlightBeamCone", 1.55, 7.5, (1.15, 0.15, 3.7), beam_mat)
        spot = bpy.data.lights.new("SunlightTwistSpot", type="SPOT")
        spot.energy = 650.0
        spot.color = (1.0, 0.92, 0.62)
        spot.spot_size = math.radians(48)
        spot_obj = bpy.data.objects.new("SunlightTwistSpot", spot)
        bpy.context.scene.collection.objects.link(spot_obj)
        spot_obj.location = (1.15, -0.4, 6.2)

    animate_environment(refs, frame_start, frame_end, env_actions=env_actions)
    return refs
