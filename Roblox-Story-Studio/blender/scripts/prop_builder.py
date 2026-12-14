"""Vibrant, animated Roblox-style prop builders plus story-specific interactive props."""

from __future__ import annotations

import math
import textwrap

import bpy

from common_utils import make_box, make_cylinder, make_material, make_text_sign


def _animate_spin_z(obj: bpy.types.Object, frame_start: int, frame_end: int, deg_total: float) -> None:
    if frame_end <= frame_start:
        return
    total = max(1, frame_end - frame_start)
    for i, f in enumerate(range(frame_start, frame_end + 1)):
        u = i / total
        obj.rotation_euler = (0.0, math.radians(-deg_total * u), 0.0)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)


def _animate_rock(obj: bpy.types.Object, base_loc: tuple[float, float, float], frame_start: int, frame_end: int) -> None:
    if frame_end <= frame_start:
        return
    for i, f in enumerate(range(frame_start, frame_end + 1)):
        t = i / 12.0
        obj.location = (base_loc[0] + math.sin(t * 3.2) * 0.35, base_loc[1], base_loc[2])
        obj.rotation_euler = (0.0, math.sin(t * 3.2) * 0.25, 0.0)
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)


def _animate_hover_spin(obj: bpy.types.Object, base_loc: tuple[float, float, float], frame_start: int, frame_end: int, amp: float = 0.22) -> None:
    if frame_end <= frame_start:
        return
    total = max(1, frame_end - frame_start)
    for i, f in enumerate(range(frame_start, frame_end + 1)):
        u = i / total
        obj.location = (base_loc[0], base_loc[1], base_loc[2] + math.sin(u * math.pi * 4.0) * amp)
        obj.rotation_euler = (0.0, 0.0, math.radians(360.0 * u))
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)


def build_prop(
    prop_id: str,
    location: tuple[float, float, float],
    rule_banner: str = "TOWN RULE",
    frame_start: int = 1,
    frame_end: int = 1,
) -> None:
    """Build and animate a named prop in the current Blender scene."""
    wood_mat = make_material("PropWood", (0.64, 0.38, 0.16), roughness=0.52)
    metal_mat = make_material("PropMetal", (0.48, 0.52, 0.60), roughness=0.28, metallic=0.65)
    gold_mat = make_material("PropGold", (1.0, 0.80, 0.16), roughness=0.24, metallic=0.55)
    red_mat = make_material("PropRed", (0.96, 0.20, 0.22), roughness=0.35)
    blue_mat = make_material("PropBlue", (0.18, 0.52, 0.98), roughness=0.35)
    teal_mat = make_material("PropTeal", (0.14, 0.84, 0.72), roughness=0.35)
    white_mat = make_material("PropWhite", (0.98, 0.98, 0.99), roughness=0.40, vibrant_boost=1.0)
    dark_mat = make_material("PropDark", (0.10, 0.11, 0.16), roughness=0.42)

    lx, ly, lz = location
    if prop_id == "rule_sign":
        make_cylinder("RuleSignPostL", 0.08, 4.1, (lx - 1.15, ly, lz + 2.05), metal_mat)
        make_cylinder("RuleSignPostR", 0.08, 4.1, (lx + 1.15, ly, lz + 2.05), metal_mat)
        make_box("RuleSignBoard", (2.8, 0.18, 1.45), (lx, ly, lz + 3.65), gold_mat, 0.03)
        make_box("RuleSignInner", (2.52, 0.20, 1.20), (lx, ly, lz + 3.65), dark_mat, 0.02)
        wrapped = "\n".join(textwrap.wrap(rule_banner.upper(), width=17)[:3])
        make_text_sign(
            "RuleSignText",
            wrapped,
            (lx, ly - 0.12, lz + 3.65),
            (math.radians(90), 0.0, 0.0),
            0.12,
            white_mat,
        )
    elif prop_id == "mailbox":
        make_box("MailboxPost", (0.14, 0.14, 1.0), (lx, ly, lz + 0.5), wood_mat, 0.01)
        make_box("MailboxBody", (0.38, 0.54, 0.36), (lx, ly, lz + 1.1), blue_mat, 0.03)
        make_box("MailboxFlag", (0.04, 0.06, 0.28), (lx + 0.21, ly, lz + 1.20), red_mat, 0.0)
    elif prop_id == "table":
        make_box("TableTop", (1.8, 1.1, 0.12), (lx, ly, lz + 0.85), wood_mat, 0.02)
        for dx in (-0.75, 0.75):
            for dy in (-0.42, 0.42):
                make_box(f"TableLeg_{dx}_{dy}", (0.12, 0.12, 0.82), (lx + dx, ly + dy, lz + 0.41), wood_mat, 0.01)
    elif prop_id == "chair":
        make_box("ChairSeat", (0.62, 0.62, 0.10), (lx, ly, lz + 0.48), wood_mat, 0.02)
        make_box("ChairBack", (0.62, 0.10, 0.65), (lx, ly + 0.26, lz + 0.82), wood_mat, 0.02)
        for dx in (-0.24, 0.24):
            for dy in (-0.24, 0.24):
                make_box(f"ChairLeg_{dx}_{dy}", (0.09, 0.09, 0.45), (lx + dx, ly + dy, lz + 0.225), wood_mat, 0.01)
    elif prop_id == "bed":
        make_box("BedFrame", (1.6, 2.2, 0.45), (lx, ly, lz + 0.225), wood_mat, 0.02)
        make_box("BedMattress", (1.48, 2.05, 0.25), (lx, ly, lz + 0.52), white_mat, 0.03)
        make_box("BedBlanket", (1.50, 1.35, 0.27), (lx, ly - 0.30, lz + 0.53), teal_mat, 0.03)
    elif prop_id == "food_plate":
        make_cylinder("PlateDisk", 0.28, 0.05, (lx, ly, lz + 0.94), white_mat)
        make_box("PlateFood", (0.24, 0.24, 0.10), (lx, ly, lz + 1.00), gold_mat, 0.02)
    elif prop_id == "book":
        make_box("BookCover", (0.44, 0.56, 0.12), (lx, ly, lz + 0.96), red_mat, 0.01)
        make_box("BookPages", (0.38, 0.50, 0.09), (lx + 0.02, ly, lz + 0.96), white_mat, 0.0)
    elif prop_id == "car":
        make_box("CarBody", (1.8, 3.6, 0.8), (lx, ly, lz + 0.62), red_mat, 0.06)
        make_box("CarCabin", (1.55, 1.8, 0.7), (lx, ly + 0.1, lz + 1.32), white_mat, 0.05)
        for dx in (-0.90, 0.90):
            for dy in (-1.1, 1.1):
                make_cylinder(
                    f"Wheel_{dx}_{dy}", 0.36, 0.24, (lx + dx, ly + dy, lz + 0.36), dark_mat, rotation=(0, math.radians(90), 0)
                )
    elif prop_id == "vault_door":
        make_box("VaultFrame", (2.4, 0.4, 2.8), (lx, ly, lz + 1.4), metal_mat, 0.04)
        make_cylinder("VaultWheel", 0.55, 0.15, (lx, ly - 0.24, lz + 1.4), gold_mat, rotation=(math.radians(90), 0, 0))
    elif prop_id == "ledger":
        make_box("LedgerCover", (0.52, 0.64, 0.12), (lx, ly, lz + 0.97), gold_mat, 0.02)
        make_box("LedgerPages", (0.46, 0.58, 0.09), (lx, ly, lz + 0.98), white_mat, 0.0)
    elif prop_id == "pedestal":
        make_box("PedestalBase", (1.2, 1.2, 1.1), (lx, ly, lz + 0.55), white_mat, 0.03)
        make_box("PedestalTrim", (1.3, 1.3, 0.14), (lx, ly, lz + 1.14), gold_mat, 0.02)
    elif prop_id == "microphone":
        make_cylinder("MicStand", 0.04, 1.5, (lx, ly, lz + 0.75), metal_mat)
        make_box("MicHead", (0.14, 0.18, 0.14), (lx, ly - 0.05, lz + 1.52), dark_mat, 0.03)
    elif prop_id == "spotlight":
        make_cylinder("SpotPole", 0.08, 3.0, (lx, ly, lz + 1.5), metal_mat)
        make_box("SpotHead", (0.42, 0.48, 0.36), (lx, ly, lz + 3.05), dark_mat, 0.03)
        glow = make_material("SpotGlow", (1.0, 0.95, 0.72), emission_strength=3.8)
        make_box("SpotLens", (0.34, 0.08, 0.28), (lx, ly - 0.24, lz + 3.05), glow, 0.02)
    elif prop_id in ("shadow_clock", "clock_23h"):
        is_23 = prop_id == "clock_23h"
        rim_col = make_material("ShadowClockRim", (0.98, 0.16, 0.24) if is_23 else (0.58, 0.24, 0.98), emission_strength=2.4)
        make_cylinder("ClockStand", 0.09, 1.6, (lx, ly, lz + 0.8), metal_mat)
        make_box("ClockFrame", (1.45, 0.26, 1.20), (lx, ly, lz + 2.0), dark_mat, 0.03)
        make_box("ClockBorder", (1.32, 0.28, 1.06), (lx, ly - 0.02, lz + 2.0), rim_col, 0.02)
        make_box("ClockFace", (1.16, 0.30, 0.90), (lx, ly - 0.04, lz + 2.0), dark_mat, 0.01)
        txt = "23:59\nDANGER!" if is_23 else "24 HR\nLIMIT"
        make_text_sign(
            "ClockLabel",
            txt,
            (lx, ly - 0.22, lz + 2.08),
            (math.radians(90), 0.0, 0.0),
            0.16,
            white_mat,
        )
        hand = make_box("ClockSecondHand", (0.05, 0.05, 0.32), (lx, ly - 0.21, lz + 1.82), red_mat, 0.0)
        _animate_spin_z(hand, frame_start, frame_end, 360.0)
    elif prop_id == "broom":
        piv = bpy.data.objects.new("BroomPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.1)
        make_cylinder("BroomHandle", 0.04, 1.5, (0.0, 0.0, 0.0), wood_mat, parent=piv)
        make_box("BroomHead", (0.46, 0.16, 0.30), (0.0, 0.0, -0.82), gold_mat, 0.02, parent=piv)
        _animate_rock(piv, (lx, ly, lz + 1.1), frame_start, frame_end)
    elif prop_id == "homework_desk":
        make_box("HwDeskTop", (1.7, 1.0, 0.14), (lx, ly, lz + 0.86), blue_mat, 0.02)
        for dx in (-0.70, 0.70):
            for dy in (-0.38, 0.38):
                make_box(f"HwLeg_{dx}_{dy}", (0.11, 0.11, 0.82), (lx + dx, ly + dy, lz + 0.41), wood_mat, 0.01)
        make_box("HwBook1", (0.42, 0.52, 0.09), (lx - 0.32, ly, lz + 0.98), red_mat, 0.01)
        make_box("HwBook2", (0.38, 0.46, 0.08), (lx + 0.28, ly, lz + 0.97), gold_mat, 0.01)
    elif prop_id == "night_shift_crate":
        make_box("ShiftCrate1", (1.1, 1.1, 1.1), (lx, ly, lz + 0.55), wood_mat, 0.03)
        make_box("ShiftCrate2", (0.85, 0.85, 0.85), (lx + 0.1, ly, lz + 1.52), teal_mat, 0.03)
        amber_glow = make_material("ShiftBeacon", (1.0, 0.55, 0.12), emission_strength=3.5)
        make_cylinder("ShiftLamp", 0.16, 0.24, (lx + 0.1, ly, lz + 2.06), amber_glow)
    elif prop_id == "sunlight_spot":
        glow_gold = make_material("SunSpotGlow", (1.0, 0.90, 0.42), emission_strength=2.2)
        make_cylinder("SunSpotDisc", 1.35, 0.04, (lx, ly, lz + 0.02), glow_gold)
    elif prop_id == "golden_toffee":
        toffee_gold = make_material("ToffeeGoldGlow", (1.0, 0.80, 0.14), roughness=0.2, metallic=0.4, emission_strength=2.6)
        spark_mat = make_material("ToffeeSpark", (1.0, 0.94, 0.45), emission_strength=4.5)
        piv = bpy.data.objects.new("GoldenToffeePivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.45)
        make_cylinder("ToffeeCore", 0.22, 0.48, (0, 0, 0), toffee_gold, parent=piv, rotation=(0, math.radians(90), 0))
        make_box("ToffeeWrapL", (0.20, 0.28, 0.28), (-0.34, 0, 0), toffee_gold, 0.02, parent=piv, rotation=(math.radians(25), 0, math.radians(15)))
        make_box("ToffeeWrapR", (0.20, 0.28, 0.28), (0.34, 0, 0), toffee_gold, 0.02, parent=piv, rotation=(math.radians(-25), 0, math.radians(-15)))
        for idx, (dx, dy, dz) in enumerate(((-0.55, 0, 0.45), (0.55, 0, 0.45), (0, -0.45, 0.65), (0, 0.45, -0.35))):
            make_box(f"ToffeeSpark_{idx}", (0.11, 0.11, 0.11), (dx, dy, dz), spark_mat, 0.01, parent=piv)
        _animate_hover_spin(piv, (lx, ly, lz + 1.45), frame_start, frame_end, amp=0.18)
    elif prop_id == "mysterious_note":
        note_mat = make_material("MysteryNoteMat", (1.0, 0.96, 0.78), roughness=0.4, emission_strength=0.6)
        piv = bpy.data.objects.new("MysteryNotePivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.4)
        make_box("NoteCard", (1.35, 0.08, 0.85), (0, 0, 0), note_mat, 0.02, parent=piv)
        make_text_sign("NoteText", "60 MIN LUCK\nNO BAD LUCK!", (0, -0.06, 0), (math.radians(90), 0, 0), 0.13, dark_mat, parent=piv)
        _animate_hover_spin(piv, (lx, ly, lz + 1.4), frame_start, frame_end, amp=0.12)
    elif prop_id == "wallet_money":
        cash_mat = make_material("CashGreen", (0.16, 0.86, 0.34), roughness=0.4, emission_strength=0.8)
        make_box("WalletLeather", (0.65, 0.42, 0.16), (lx, ly, lz + 0.12), wood_mat, 0.03)
        make_box("CashBundle", (0.52, 0.28, 0.18), (lx, ly, lz + 0.28), cash_mat, 0.02)
        for idx in range(5):
            bill = make_box(f"FlyingBill_{idx}", (0.34, 0.18, 0.03), (lx + (idx - 2) * 0.38, ly - 0.1, lz + 0.9 + (idx % 2) * 0.4), cash_mat, 0.0)
            _animate_hover_spin(bill, (lx + (idx - 2) * 0.38, ly - 0.1, lz + 0.9 + (idx % 2) * 0.4), frame_start, frame_end, amp=0.32)
    elif prop_id == "lottery_ticket":
        ticket_mat = make_material("TicketGold", (1.0, 0.88, 0.22), emission_strength=1.4)
        piv = bpy.data.objects.new("LotteryPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.65)
        make_box("TicketCard", (1.55, 0.08, 0.85), (0, 0, 0), ticket_mat, 0.02, parent=piv)
        make_text_sign("TicketTxt", "JACKPOT!\n$1,000,000", (0, -0.06, 0), (math.radians(90), 0, 0), 0.14, dark_mat, parent=piv)
        _animate_hover_spin(piv, (lx, ly, lz + 1.65), frame_start, frame_end, amp=0.24)
    elif prop_id == "heart_prop":
        pink_mat = make_material("HeartPinkGlow", (1.0, 0.24, 0.56), emission_strength=2.8)
        for idx, (dx, dz) in enumerate(((-0.55, 2.2), (0.0, 2.75), (0.55, 2.3))):
            h = make_box(f"FloatingHeart_{idx}", (0.34, 0.14, 0.34), (lx + dx, ly, lz + dz), pink_mat, 0.05, rotation=(0, math.radians(45), 0))
            _animate_hover_spin(h, (lx + dx, ly, lz + dz), frame_start, frame_end, amp=0.22)
    elif prop_id == "slot_machine":
        neon_pink = make_material("SlotNeonPink", (1.0, 0.18, 0.65), emission_strength=3.2)
        make_box("SlotBase", (1.35, 0.90, 2.25), (lx, ly, lz + 1.12), red_mat, 0.04)
        make_box("SlotTrim", (1.42, 0.94, 0.24), (lx, ly, lz + 2.32), gold_mat, 0.03)
        make_box("SlotTopGlow", (1.10, 0.60, 0.42), (lx, ly, lz + 2.65), neon_pink, 0.04)
        make_text_sign("SlotJackpot", "777 WIN!", (lx, ly - 0.34, lz + 2.65), (math.radians(90), 0, 0), 0.14, white_mat)
        for r_idx, rx in enumerate((-0.34, 0.0, 0.34)):
            reel = make_cylinder(f"SlotReel_{r_idx}", 0.18, 0.22, (lx + rx, ly - 0.38, lz + 1.55), white_mat, rotation=(0, math.radians(90), 0))
            if frame_end > frame_start:
                total = max(1, frame_end - frame_start)
                for i, f in enumerate(range(frame_start, frame_end + 1)):
                    u = i / total
                    reel.rotation_euler = (math.radians(720.0 * u + r_idx * 90.0), math.radians(90), 0.0)
                    reel.keyframe_insert(data_path="rotation_euler", frame=f)
        lever = make_cylinder("SlotLever", 0.05, 0.75, (lx + 0.78, ly - 0.1, lz + 1.65), gold_mat)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                ang = 45.0 * math.sin(min(1.0, u * 2.0) * math.pi)
                lever.rotation_euler = (math.radians(ang), 0.0, 0.0)
                lever.keyframe_insert(data_path="rotation_euler", frame=f)
        for c_idx in range(6):
            coin = make_cylinder(f"JackpotCoin_{c_idx}", 0.12, 0.05, (lx + (c_idx - 2.5) * 0.35, ly - 0.55, lz + 2.8), gold_mat, rotation=(math.radians(90), 0, 0))
            if frame_end > frame_start:
                total = max(1, frame_end - frame_start)
                for i, f in enumerate(range(frame_start, frame_end + 1)):
                    u = ((i / total) + c_idx * 0.17) % 1.0
                    coin.location = (lx + (c_idx - 2.5) * 0.35, ly - 0.55, lz + 3.0 - u * 2.6)
                    coin.keyframe_insert(data_path="location", frame=f)
    elif prop_id in ("lucky_watch", "watch_zero"):
        is_zero = prop_id == "watch_zero"
        w_col = make_material(f"WatchGlow_{is_zero}", (0.98, 0.16, 0.22) if is_zero else (1.0, 0.72, 0.14), emission_strength=3.2)
        make_cylinder("WatchStand", 0.08, 1.4, (lx, ly, lz + 0.7), metal_mat)
        make_box("WatchBezel", (1.45, 0.24, 1.15), (lx, ly, lz + 1.9), dark_mat, 0.04)
        make_box("WatchScreen", (1.26, 0.28, 0.96), (lx, ly - 0.02, lz + 1.9), w_col, 0.02)
        txt = "00:00\nEXPIRED!" if is_zero else "02:00\nREMAINING"
        make_text_sign(f"WatchTxt_{is_zero}", txt, (lx, ly - 0.19, lz + 1.9), (math.radians(90), 0, 0), 0.14, white_mat)
    elif prop_id in ("falling_billboard", "billboard_crash"):
        is_crash = prop_id == "billboard_crash"
        make_cylinder("BBPostL", 0.12, 4.8, (lx - 1.35, ly + 0.8, lz + 2.4), metal_mat)
        make_cylinder("BBPostR", 0.12, 4.8, (lx + 1.35, ly + 0.8, lz + 2.4), metal_mat)
        piv = bpy.data.objects.new("BillboardFallPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly + 0.65, lz + 4.4)
        bb_mat = make_material("BillboardFace", (0.16, 0.58, 0.98), emission_strength=0.6)
        make_box("BBFrame", (3.6, 0.28, 1.9), (0, 0, 0), gold_mat, 0.04, parent=piv)
        make_box("BBPanel", (3.3, 0.32, 1.6), (0, -0.02, 0), bb_mat, 0.02, parent=piv)
        make_text_sign("BBText", "LUCKY\nTOWN!", (0, -0.22, 0), (math.radians(90), 0, 0), 0.22, white_mat, parent=piv)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                if is_crash:
                    # Drops swiftly onto ground behind Alex (crushing Bystander)
                    prog = min(1.0, u / 0.45)
                    ease = prog * prog
                    piv.location = (lx, ly - 0.35 * ease, lz + 4.4 - 3.3 * ease)
                    piv.rotation_euler = (math.radians(78.0 * ease), 0.0, 0.0)
                else:
                    # Tilts & plunges ominously downward
                    ease = u * u
                    piv.location = (lx, ly + 0.65 - 0.55 * ease, lz + 4.6 - 2.6 * ease)
                    piv.rotation_euler = (math.radians(48.0 * ease), math.radians(6.0 * ease), 0.0)
                piv.keyframe_insert(data_path="location", frame=f)
                piv.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "bad_luck_waves":
        wave_mat = make_material("BadLuckRed", (1.0, 0.14, 0.20), emission_strength=4.0)
        for idx in range(6):
            ang = idx * math.pi / 3.0
            cube = make_box(f"LuckWave_{idx}", (0.28, 0.28, 0.28), (lx + math.cos(ang), ly + math.sin(ang), lz + 1.2), wave_mat, 0.02)
            if frame_end > frame_start:
                total = max(1, frame_end - frame_start)
                for i, f in enumerate(range(frame_start, frame_end + 1)):
                    r = 0.6 + 2.4 * ((i / total + idx * 0.1) % 1.0)
                    cube.location = (lx + math.cos(ang) * r, ly + math.sin(ang) * r, lz + 1.1 + math.sin(r * 2) * 0.3)
                    cube.keyframe_insert(data_path="location", frame=f)
    elif prop_id in ("cursed_dvd", "dvd_disc"):
        dvd_rim = make_material("DVDRimMat", (0.72, 0.24, 1.0), roughness=0.15, metallic=0.8, emission_strength=1.4)
        dvd_ring = make_material("DVDSymbolRing", (0.14, 0.96, 1.0), emission_strength=3.6)
        piv = bpy.data.objects.new("CursedDVDPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.45)
        make_cylinder("DVDDiscBody", 0.56, 0.05, (0, 0, 0), dvd_rim, parent=piv, rotation=(math.radians(72), 0, 0))
        make_cylinder("DVDCoreHole", 0.14, 0.07, (0, 0, 0), dark_mat, parent=piv, rotation=(math.radians(72), 0, 0))
        make_box("DVDSymbolGlow", (0.42, 0.07, 0.42), (0, -0.02, 0), dvd_ring, 0.02, parent=piv, rotation=(math.radians(72), math.radians(45), 0))
        _animate_hover_spin(piv, (lx, ly, lz + 1.45), frame_start, frame_end, amp=0.16)
    elif prop_id in ("retro_tv", "hypno_tv", "tv_off"):
        is_off = prop_id == "tv_off"
        is_hypno = prop_id == "hypno_tv"
        make_box("TVStand", (2.0, 0.85, 0.75), (lx, ly, lz + 0.375), wood_mat, 0.03)
        make_box("TVBody", (1.85, 0.75, 1.25), (lx, ly, lz + 1.38), dark_mat, 0.04)
        scr_mat = make_material(
            f"TVScreen_{prop_id}",
            (0.06, 0.06, 0.10) if is_off else ((0.88, 0.14, 0.98) if is_hypno else (0.18, 0.72, 1.0)),
            emission_strength=0.1 if is_off else 2.8,
            force_unique=True,
        )
        make_box("TVScreen", (1.58, 0.08, 0.98), (lx, ly - 0.36, lz + 1.40), scr_mat, 0.02)
        if not is_off:
            sym_mat = make_material("TVHypnoSym", (0.16, 0.98, 1.0), emission_strength=4.2)
            sym2_mat = make_material("TVHypnoSym2", (1.0, 0.86, 0.18), emission_strength=3.8)
            sym = make_box("TVSymbol1", (0.46, 0.06, 0.46), (lx, ly - 0.41, lz + 1.40), sym_mat, 0.02, rotation=(0, math.radians(45), 0))
            sym2 = make_box("TVSymbol2", (0.24, 0.07, 0.24), (lx, ly - 0.43, lz + 1.40), sym2_mat, 0.01)
            if frame_end > frame_start:
                total = max(1, frame_end - frame_start)
                for i, f in enumerate(range(frame_start, frame_end + 1)):
                    u = i / total
                    pulse = 0.75 + 0.55 * abs(math.sin(u * math.pi * 6.0))
                    sym.rotation_euler = (0.0, math.radians(45.0 + 360.0 * u * 2.0), 0.0)
                    sym.scale = (pulse, 1.0, pulse)
                    sym2.rotation_euler = (0.0, math.radians(-360.0 * u * 3.0), 0.0)
                    sym.keyframe_insert(data_path="rotation_euler", frame=f)
                    sym.keyframe_insert(data_path="scale", frame=f)
                    sym2.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "dvd_throw":
        dvd_rim = make_material("DVDThrowMat", (0.76, 0.28, 1.0), metallic=0.7, emission_strength=2.2)
        disc = make_cylinder("ThrownDVD", 0.52, 0.05, (lx, ly, lz + 1.5), dvd_rim)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                # Falls hard to ground by 45% then bounces cleanly intact!
                if u < 0.45:
                    p = u / 0.45
                    z = 1.55 * (1.0 - p * p) + 0.06
                elif u < 0.70:
                    p = (u - 0.45) / 0.25
                    z = 0.06 + math.sin(p * math.pi) * 0.48
                else:
                    z = 0.06
                disc.location = (lx, ly - 0.35 * min(1.0, u * 1.6), lz + z)
                disc.rotation_euler = (math.radians(25.0 * (1.0 - min(1.0, u * 2.0))), 0.0, math.radians(540.0 * u))
                disc.keyframe_insert(data_path="location", frame=f)
                disc.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "dvd_smash":
        dvd_rim = make_material("DVDSmashShardMat", (0.76, 0.28, 1.0), metallic=0.6, emission_strength=3.2)
        cyn_shard = make_material("DVDShardCyan", (0.14, 0.96, 1.0), emission_strength=3.6)
        hammer_piv = bpy.data.objects.new("HammerPivot", None)
        bpy.context.scene.collection.objects.link(hammer_piv)
        hammer_piv.location = (lx - 0.75, ly - 0.2, lz + 1.35)
        make_cylinder("HammerHandle", 0.07, 1.2, (0.55, 0, 0), wood_mat, parent=hammer_piv, rotation=(0, math.radians(90), 0))
        make_box("HammerHead", (0.34, 0.55, 0.36), (1.12, 0, 0), metal_mat, 0.03, parent=hammer_piv)
        shards: list[bpy.types.Object] = []
        for s_idx in range(8):
            sh = make_box(f"DVDShard_{s_idx}", (0.20, 0.20, 0.04), (lx, ly, lz + 0.06), dvd_rim if s_idx % 2 == 0 else cyn_shard, 0.01)
            shards.append(sh)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                # Hammer lifts until 35%, slams onto floor at 52%!
                if u < 0.35:
                    ang = -55.0 * (u / 0.35)
                elif u < 0.52:
                    p = (u - 0.35) / 0.17
                    ang = -55.0 + 138.0 * (p * p)
                else:
                    ang = 83.0 - 15.0 * min(1.0, (u - 0.52) / 0.25)
                hammer_piv.rotation_euler = (0.0, math.radians(ang), 0.0)
                hammer_piv.keyframe_insert(data_path="rotation_euler", frame=f)

                burst = max(0.0, (u - 0.50) / 0.50)
                for s_idx, sh in enumerate(shards):
                    a = s_idx * (math.pi / 4.0)
                    r = burst * (1.4 + (s_idx % 3) * 0.4)
                    hz = 0.06 + math.sin(min(1.0, burst * 1.2) * math.pi) * (0.9 + (s_idx % 2) * 0.4)
                    sh.location = (lx + math.cos(a) * r, ly + math.sin(a) * r, lz + hz)
                    sh.rotation_euler = (burst * 4.0, burst * 3.0, a)
                    sh.keyframe_insert(data_path="location", frame=f)
                    sh.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "idea_spark":
        bulb_glow = make_material("IdeaBulbGlow", (1.0, 0.90, 0.14), emission_strength=5.0)
        piv = bpy.data.objects.new("IdeaSparkPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (0.0, 0.0, 2.85)
        make_box("IdeaBulb", (0.34, 0.34, 0.38), (0.0, 0.0, 0.0), bulb_glow, 0.08, parent=piv)
        for idx, (rx, rz) in enumerate(((-0.42, 0.25), (0.42, 0.25), (0.0, 0.48))):
            make_box(f"IdeaRay_{idx}", (0.10, 0.10, 0.22), (rx, 0.0, rz), bulb_glow, 0.02, parent=piv)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                active = 0.22 <= u <= 0.44
                sc = 1.0 + 0.25 * math.sin(u * 20.0) if active else 0.001
                piv.scale = (sc, sc, sc)
                piv.keyframe_insert(data_path="scale", frame=f)
    elif prop_id == "fridge_raid":
        fridge_mat = make_material("FridgeBody", (0.86, 0.90, 0.96), roughness=0.25, metallic=0.25)
        fridge_glow = make_material("FridgeInteriorGlow", (0.58, 0.95, 1.0), emission_strength=4.5)
        snack_mat = make_material("MidnightSnackMat", (1.0, 0.34, 0.14), roughness=0.4)
        fx, fy = -1.6, 4.35
        make_box("FridgeCabinet", (1.45, 1.15, 2.85), (fx, fy, 1.42), fridge_mat, 0.03)
        make_box("FridgeInnerGlow", (1.18, 0.12, 2.35), (fx, fy - 0.54, 1.42), fridge_glow, 0.01)
        fdoor = bpy.data.objects.new("FridgeDoorPivot", None)
        bpy.context.scene.collection.objects.link(fdoor)
        fdoor.location = (fx - 0.68, fy - 0.60, 0.0)
        make_box("FridgeDoorLeaf", (1.38, 0.14, 2.76), (0.68, 0.0, 1.42), fridge_mat, 0.03, parent=fdoor)
        make_box("FridgeHandle", (0.08, 0.14, 0.58), (1.22, -0.10, 1.55), metal_mat, 0.02, parent=fdoor)
        snack = make_box("FloatingMidnightSnack", (0.42, 0.22, 0.52), (fx, fy - 0.6, 1.55), snack_mat, 0.03)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                # Door opens 0.10..0.35, holds open, closes 0.72..0.92
                if u < 0.12:
                    ang = 0.0
                elif u < 0.35:
                    ang = -95.0 * ((u - 0.12) / 0.23)
                elif u < 0.72:
                    ang = -95.0
                elif u < 0.92:
                    ang = -95.0 * (1.0 - (u - 0.72) / 0.20)
                else:
                    ang = 0.0
                fdoor.rotation_euler = (0.0, 0.0, math.radians(ang))
                fdoor.keyframe_insert(data_path="rotation_euler", frame=f)
                # Snack floats out (0.25..0.55), darts toward door gap (0.55..0.95)
                if u < 0.55:
                    p = max(0.0, (u - 0.22) / 0.33)
                    snack.location = (fx + p * 0.85, fy - 0.55 - p * 1.65, 1.55 - p * 0.25)
                else:
                    p = (u - 0.55) / 0.45
                    snack.location = (fx + 0.85 - p * 1.45, fy - 2.20 + p * 3.1, max(0.16, 1.30 - p * 1.14))
                snack.keyframe_insert(data_path="location", frame=f)
    elif prop_id == "floating_snack":
        snack_bag = make_material("QueueSnackBag", (1.0, 0.80, 0.14), roughness=0.35)
        make_box("StoreCounter", (3.2, 1.1, 1.05), (3.6, 1.4, 0.52), wood_mat, 0.03)
        make_box("RegisterTop", (0.65, 0.55, 0.45), (3.8, 1.3, 1.25), dark_mat, 0.02)
        bag = make_box("CutQueueSnack", (0.42, 0.24, 0.56), (-2.4, 0.4, 1.35), snack_bag, 0.03)
        make_text_sign("SnackTxt", "CHIPS", (-2.4, 0.24, 1.35), (math.radians(90), 0, 0), 0.10, red_mat, parent=None)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                bag.location = (-2.6 + u * 5.8, 0.4 + u * 0.7, 1.35 + math.sin(u * math.pi * 4.0) * 0.14)
                bag.rotation_euler = (0.0, math.sin(u * 6.0) * 0.18, math.radians(u * 25.0))
                bag.keyframe_insert(data_path="location", frame=f)
                bag.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "cafe_scare":
        cup_mat = make_material("CafeCupMat", (0.18, 0.84, 0.96), roughness=0.25)
        make_box("CafeTable", (1.8, 1.2, 0.88), (0.0, 0.4, 0.44), wood_mat, 0.03)
        cup_l = make_cylinder("DrinkL", 0.12, 0.34, (-0.42, 0.35, 1.05), cup_mat)
        cup_r = make_cylinder("DrinkR", 0.12, 0.34, (0.42, 0.35, 1.05), red_mat)
        ch_piv = bpy.data.objects.new("ScareChairPivot", None)
        bpy.context.scene.collection.objects.link(ch_piv)
        ch_piv.location = (0.0, -0.55, 0.0)
        make_box("ScareChairSeat", (0.68, 0.68, 0.10), (0, 0, 0.48), wood_mat, 0.02, parent=ch_piv)
        make_box("ScareChairBack", (0.68, 0.10, 0.68), (0, 0.30, 0.82), wood_mat, 0.02, parent=ch_piv)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                slide = min(1.0, u / 0.55)
                cup_l.location = (-0.42 - slide * 0.48, 0.35 - slide * 0.28, 1.05)
                cup_r.location = (0.42 + slide * 0.48, 0.35 - slide * 0.28, 1.05)
                ch_piv.location = (0.0, -0.55 - max(0.0, (u - 0.30) / 0.50) * 0.85, 0.0)
                ch_piv.rotation_euler = (0.0, 0.0, math.radians(max(0.0, u - 0.30) * 35.0))
                cup_l.keyframe_insert(data_path="location", frame=f)
                cup_r.keyframe_insert(data_path="location", frame=f)
                ch_piv.keyframe_insert(data_path="location", frame=f)
                ch_piv.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "sofa_couch":
        sofa_mat = make_material("SofaCouchMat", (0.78, 0.18, 0.22), roughness=0.68)
        make_box("SofaBase", (3.1, 1.25, 0.58), (0.0, 0.15, 0.29), sofa_mat, 0.06)
        make_box("SofaBack", (3.1, 0.35, 0.85), (0.0, 0.62, 0.72), sofa_mat, 0.06)
        make_box("SofaArmL", (0.35, 1.25, 0.65), (-1.42, 0.15, 0.52), sofa_mat, 0.05)
        make_box("SofaArmR", (0.35, 1.25, 0.65), (1.42, 0.15, 0.52), sofa_mat, 0.05)
    elif prop_id == "floating_exam":
        for rx in (-2.4, 2.4):
            make_box(f"BgDesk_{rx}", (1.35, 0.85, 0.80), (rx, 2.3, 0.40), wood_mat, 0.02)
            make_box(f"BgPaper_{rx}", (0.48, 0.60, 0.03), (rx, 2.3, 0.83), white_mat, 0.0)
        make_box("ExamDesk", (1.6, 0.95, 0.85), (lx, ly, lz + 0.425), wood_mat, 0.02)
        make_box("ExamPaper", (0.58, 0.72, 0.03), (lx, ly, lz + 0.88), white_mat, 0.0)
        make_text_sign("ExamTitle", "EXAM\nA+", (lx, ly - 0.08, lz + 0.91), (0, 0, 0), 0.14, red_mat)
        pencil = make_cylinder("FloatingPencil", 0.04, 0.55, (lx, ly, lz + 1.25), gold_mat, rotation=(math.radians(32), math.radians(20), 0))
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                pencil.location = (lx + math.sin(u * math.pi * 6.0) * 0.18, ly + math.cos(u * math.pi * 3.0) * 0.14, lz + 1.18 + abs(math.sin(u * math.pi * 8.0)) * 0.08)
                pencil.keyframe_insert(data_path="location", frame=f)
    elif prop_id == "floating_pizza":
        crust_mat = make_material("PizzaCrust", (0.98, 0.76, 0.28), roughness=0.5)
        pep_mat = make_material("PizzaPep", (0.94, 0.22, 0.18), roughness=0.4)
        make_box("PartyTable", (1.8, 1.1, 0.85), (lx, ly, lz + 0.425), wood_mat, 0.02)
        make_box("PizzaBox", (0.95, 0.95, 0.08), (lx, ly, lz + 0.90), white_mat, 0.01)
        lid_piv = bpy.data.objects.new("PizzaLidPivot", None)
        bpy.context.scene.collection.objects.link(lid_piv)
        lid_piv.location = (lx, ly + 0.46, lz + 0.95)
        make_box("PizzaBoxLid", (0.95, 0.95, 0.04), (0, -0.46, 0), white_mat, 0.01, parent=lid_piv)
        piv = bpy.data.objects.new("FloatingPizzaPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.05)
        make_box("PizzaSlice", (0.42, 0.52, 0.07), (0, 0, 0), crust_mat, 0.01, parent=piv)
        make_cylinder("PizzaPep1", 0.07, 0.08, (-0.06, 0.05, 0.02), pep_mat, parent=piv)
        make_cylinder("PizzaPep2", 0.07, 0.08, (0.08, -0.06, 0.02), pep_mat, parent=piv)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                lid_ang = -95.0 * min(1.0, u / 0.28)
                lid_piv.rotation_euler = (math.radians(lid_ang), 0.0, 0.0)
                lid_piv.keyframe_insert(data_path="rotation_euler", frame=f)
                rise = max(0.0, (u - 0.22) / 0.78)
                piv.location = (lx - 0.45 * rise, ly - 0.25 * rise, lz + 1.02 + 0.92 * rise)
                piv.rotation_euler = (math.radians(15.0 * rise), math.radians(12.0 * math.sin(u * 6.0)), math.radians(45.0 * rise))
                sc = 1.0 if u < 0.84 else max(0.01, 1.0 - (u - 0.84) / 0.16)
                piv.scale = (sc, sc, sc)
                piv.keyframe_insert(data_path="location", frame=f)
                piv.keyframe_insert(data_path="rotation_euler", frame=f)
                piv.keyframe_insert(data_path="scale", frame=f)
    elif prop_id in ("news_tv", "news_tv_breaking"):
        make_box("NewsTVStand", (2.0, 0.85, 0.75), (lx, ly, lz + 0.375), wood_mat, 0.03)
        make_box("NewsTVBody", (1.95, 0.75, 1.32), (lx, ly, lz + 1.40), dark_mat, 0.04)
        news_scr = make_material("NewsScreenMat", (0.94, 0.14, 0.22), emission_strength=2.8, force_unique=True)
        siren_b = make_material("NewsSirenBlue", (0.14, 0.56, 1.0), emission_strength=3.6)
        make_box("NewsScreen", (1.68, 0.08, 1.02), (lx, ly - 0.36, lz + 1.40), news_scr, 0.02)
        make_box("NewsBannerBar", (1.68, 0.10, 0.26), (lx, ly - 0.38, lz + 1.78), siren_b, 0.01)
        news_txt = "BREAKING NEWS\nINVISIBLE MAN!" if "INVISIBLE" in rule_banner.upper() else "BREAKING NEWS\nPLANET AT RISK!"
        make_text_sign("NewsHeadline", news_txt, (lx, ly - 0.45, lz + 1.32), (math.radians(90), 0, 0), 0.13, white_mat)
        if prop_id == "news_tv_breaking" and frame_end > frame_start and news_scr.node_tree:
            bs = news_scr.node_tree.nodes.get("Principled BSDF")
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                if bs and "Base Color" in bs.inputs:
                    if u < 0.30 and i % 2 == 0:
                        bs.inputs["Base Color"].default_value = (0.92, 0.94, 0.96, 1.0)
                    elif u < 0.30:
                        bs.inputs["Base Color"].default_value = (0.20, 0.22, 0.26, 1.0)
                    else:
                        bs.inputs["Base Color"].default_value = (0.94, 0.14, 0.22, 1.0)
                    bs.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=f)
    elif prop_id == "floating_money_bag":
        bag_mat = make_material("MoneyBagGreen", (0.14, 0.84, 0.36), roughness=0.4, emission_strength=0.9)
        piv = bpy.data.objects.new("MoneyBagPivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx, ly, lz + 1.35)
        make_box("BagBody", (0.62, 0.52, 0.72), (0, 0, 0), bag_mat, 0.12, parent=piv)
        make_box("BagTie", (0.36, 0.34, 0.18), (0, 0, 0.40), gold_mat, 0.03, parent=piv)
        make_text_sign("BagDollar", "$", (0, -0.28, -0.02), (math.radians(90), 0, 0), 0.32, gold_mat, parent=piv)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                piv.location = (lx - 0.85 + 1.70 * u, ly - 0.35 * u, lz + 1.32 + math.sin(u * math.pi * 4.0) * 0.16)
                piv.rotation_euler = (0.0, math.radians(math.sin(u * math.pi * 3.0) * 10.0), math.radians(18.0 * u))
                piv.keyframe_insert(data_path="location", frame=f)
                piv.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "window_message":
        # Shot 18: frosted fog forms on window glass, then 5 words appear ONE BY ONE with no figure outside!
        fog_mat = make_material("WinFogMat", (0.76, 0.88, 0.98), roughness=0.65, alpha=0.45)
        fog_pane = make_box("WindowFogFrost", (2.95, 0.04, 1.85), (0.0, 5.95, 2.7), fog_mat, 0.02)
        msg_glow = make_material("WinMsgCrimson", (1.0, 0.16, 0.24), emission_strength=4.5)
        word_specs = (
            ("W_I", "I", (-0.82, 5.75, 3.05), 0.22),
            ("W_KNOW", "KNOW", (0.12, 5.75, 3.05), 0.38),
            ("W_YOU", "YOU", (-0.75, 5.75, 2.65), 0.52),
            ("W_CAN", "CAN", (0.25, 5.75, 2.65), 0.66),
            ("W_SEEME", "SEE ME.", (0.0, 5.75, 2.22), 0.78),
        )
        word_objs = []
        for wname, wtxt, wloc, wtrig in word_specs:
            wobj = make_text_sign(wname, wtxt, wloc, (math.radians(90), 0, 0), 0.23, msg_glow)
            word_objs.append((wobj, wtrig))
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                fog_s = max(0.05, min(1.0, u / 0.35))
                fog_pane.scale = (fog_s, 1.0, fog_s)
                fog_pane.keyframe_insert(data_path="scale", frame=f)
                for wobj, wtrig in word_objs:
                    if u < wtrig:
                        ws = 0.001
                    else:
                        pop = min(1.0, (u - wtrig) / 0.08)
                        ws = 0.23 * pop
                    wobj.scale = (ws, ws, ws)
                    wobj.keyframe_insert(data_path="scale", frame=f)
    elif prop_id == "black_tbc_card":
        black_bg = make_material("PureBlackCard", (0.0, 0.0, 0.0), roughness=1.0, vibrant_boost=1.0)
        if black_bg.node_tree and black_bg.node_tree.nodes.get("Principled BSDF"):
            bs = black_bg.node_tree.nodes["Principled BSDF"]
            if "Specular IOR Level" in bs.inputs:
                bs.inputs["Specular IOR Level"].default_value = 0.0
        tbc_glow = make_material("TBCGlowWhite", (1.0, 0.96, 0.96), emission_strength=4.2, vibrant_boost=1.0)
        make_box("BlackBackdrop", (24.0, 0.4, 30.0), (0.0, 0.2, 1.0), black_bg, 0.0)
        make_text_sign("TBCText", "TO BE\nCONTINUED...", (0.0, -0.4, 2.15), (math.radians(90), 0, 0), 0.155, tbc_glow)
    elif prop_id in ("heartbeat_monitor", "heartbeat_monitor_zero"):
        make_cylinder("MonStand", 0.06, 1.4, (lx, ly, lz + 0.7), metal_mat)
        make_box("MonBody", (1.25, 0.45, 0.95), (lx, ly, lz + 1.75), dark_mat, 0.03)
        is_zero = prop_id == "heartbeat_monitor_zero"
        scr_col = (0.98, 0.16, 0.22) if is_zero else (0.14, 0.92, 0.45)
        scr_mat = make_material(f"MonScreen_{is_zero}", scr_col, emission_strength=2.8)
        make_box("MonScreen", (1.05, 0.08, 0.72), (lx, ly - 0.21, lz + 1.78), scr_mat, 0.01)
        txt = "000,000\nCRITICAL" if is_zero else "1,000,000\nBEATS"
        make_text_sign(
            f"MonText_{is_zero}",
            txt,
            (lx, ly - 0.27, lz + 1.78),
            (math.radians(90), 0.0, 0.0),
            0.14,
            white_mat,
        )
    elif prop_id == "archive_book":
        make_box("ArchPedestal", (1.1, 1.1, 1.0), (lx, ly, lz + 0.5), wood_mat, 0.03)
        make_box("ArchBook", (0.72, 0.56, 0.16), (lx, ly, lz + 1.08), gold_mat, 0.02)
        make_text_sign(
            "ArchTitle",
            "TOWN LAW\nRECORDS",
            (lx, ly - 0.56, lz + 0.55),
            (math.radians(90), 0.0, 0.0),
            0.12,
            white_mat,
        )
    elif prop_id in ("charter_stone", "glitch_sparks"):
        if prop_id == "charter_stone":
            make_box("StoneBase", (1.6, 0.5, 2.4), (lx, ly, lz + 1.2), metal_mat, 0.05)
            make_text_sign(
                "StoneText",
                "TRUE = FREE\nFALSE = VANISH",
                (lx, ly - 0.28, lz + 1.45),
                (math.radians(90), 0.0, 0.0),
                0.15,
                gold_mat,
            )
        else:
            spark_b = make_material("SparkBlue", (0.20, 0.65, 1.0), emission_strength=3.8)
            spark_r = make_material("SparkRed", (1.0, 0.16, 0.22), emission_strength=3.8)
            for idx, (dx, dy, dz) in enumerate(((-0.7, 0.0, 1.4), (0.7, 0.2, 2.2), (0.0, -0.4, 2.9), (-0.4, 0.4, 0.9))):
                make_box(f"GlitchCube_{idx}", (0.26, 0.26, 0.26), (lx + dx, ly + dy, lz + dz), spark_b if idx % 2 == 0 else spark_r, 0.01)
    elif prop_id == "wrist_counter":
        glow_red = make_material("WristPropGlow", (0.98, 0.22, 0.26), emission_strength=2.8)
        make_box("CounterPillar", (0.7, 0.7, 0.9), (lx, ly, lz + 0.45), dark_mat, 0.02)
        make_box("CounterDisplay", (0.62, 0.12, 0.42), (lx, ly - 0.34, lz + 0.65), glow_red, 0.02)
        make_text_sign(
            "CounterNum",
            "1,000,000",
            (lx, ly - 0.42, lz + 0.65),
            (math.radians(90), 0.0, 0.0),
            0.11,
            white_mat,
        )
    elif prop_id == "earth_planet_boom":
        space_bg = make_material("SpaceBlack", (0.01, 0.01, 0.03), roughness=1.0, vibrant_boost=1.0)
        star_mat = make_material("SpaceStar", (1.0, 0.98, 0.88), emission_strength=3.6, vibrant_boost=1.0)
        ocean_mat = make_material("EarthOcean", (0.10, 0.48, 0.96), roughness=0.35, emission_strength=0.45)
        land_mat = make_material("EarthLand", (0.20, 0.82, 0.34), roughness=0.48)
        blast_mat = make_material("EarthBlast", (1.0, 0.42, 0.06), emission_strength=6.5, alpha=0.88, force_unique=True)
        ring_mat = make_material("EarthShock", (1.0, 0.86, 0.24), emission_strength=5.5, alpha=0.82, force_unique=True)

        make_box("SpaceBackdrop", (36.0, 0.4, 42.0), (0.0, 6.0, 2.0), space_bg, 0.0)
        for sx, sz in ((-3.4, 5.2), (2.8, 5.8), (-2.2, 0.2), (3.5, 1.0), (-4.0, 3.0), (4.2, 4.0)):
            make_box(f"Star_{sx}_{sz}", (0.12, 0.12, 0.12), (sx, 4.5, sz), star_mat, 0.0)

        globe_piv = bpy.data.objects.new("EarthGlobePivot", None)
        bpy.context.scene.collection.objects.link(globe_piv)
        globe_piv.location = (0.0, 1.4, 2.35)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.35, location=(0.0, 0.0, 0.0))
        earth_sphere = bpy.context.active_object
        earth_sphere.name = "EarthSphere"
        earth_sphere.data.materials.append(ocean_mat)
        earth_sphere.parent = globe_piv
        for dx, dy, dz, sz in ((0.45, -1.05, 0.40, 0.62), (-0.55, -0.95, -0.25, 0.72), (0.15, -1.12, -0.55, 0.48)):
            make_box(f"Continent_{dx}", (sz, sz * 0.45, sz * 0.8), (dx, dy, dz), land_mat, 0.08, globe_piv)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.2, location=(0.0, 1.4, 2.35))
        blast_orb = bpy.context.active_object
        blast_orb.name = "EarthBlastOrb"
        blast_orb.data.materials.append(blast_mat)
        blast_orb.scale = (0.001, 0.001, 0.001)
        shock_ring = make_box("EarthShockRing", (2.2, 2.2, 0.14), (0.0, 1.4, 2.35), ring_mat, 0.04)
        shock_ring.scale = (0.001, 0.001, 0.001)

        shards: list[tuple[bpy.types.Object, tuple[float, float, float]]] = []
        for idx, vec in enumerate(((-1.8, -0.6, 1.4), (1.9, -0.4, 1.2), (-1.4, -0.8, -1.5), (1.6, -0.5, -1.3), (0.2, -1.2, 1.9), (-0.3, -1.1, -1.9))):
            sh = make_box(f"EarthShard_{idx}", (0.45, 0.45, 0.45), (0.0, 1.4, 2.35), blast_mat if idx % 2 else land_mat, 0.04)
            sh.scale = (0.001, 0.001, 0.001)
            shards.append((sh, vec))

        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                if u < 0.44:
                    vib = 0.07 * math.sin(i * 2.8) if u > 0.16 else 0.0
                    globe_piv.location = (vib, 1.4, 2.35 + vib * 0.5)
                    globe_piv.rotation_euler = (0.0, 0.0, u * 1.4)
                    globe_piv.scale = (1.0 + u * 0.25, 1.0 + u * 0.25, 1.0 + u * 0.25)
                    blast_orb.scale = (0.001, 0.001, 0.001)
                    shock_ring.scale = (0.001, 0.001, 0.001)
                else:
                    bu = min(1.0, (u - 0.44) / 0.56)
                    globe_piv.scale = (max(0.001, 1.2 - bu * 3.0),) * 3
                    b_sc = 0.4 + bu * 5.8
                    blast_orb.scale = (b_sc, b_sc, b_sc)
                    r_sc = 0.6 + bu * 7.2
                    shock_ring.scale = (r_sc, r_sc, 1.0 + bu * 1.5)
                    for sh, vec in shards:
                        sh.location = (vec[0] * bu * 3.2, 1.4 + vec[1] * bu * 2.5, 2.35 + vec[2] * bu * 3.2)
                        sh.rotation_euler = (bu * 6.0, bu * 4.5, bu * 5.0)
                        sh.scale = (1.0 - bu * 0.3, 1.0 - bu * 0.3, 1.0 - bu * 0.3)
                        sh.keyframe_insert(data_path="location", frame=f)
                        sh.keyframe_insert(data_path="rotation_euler", frame=f)
                        sh.keyframe_insert(data_path="scale", frame=f)
                globe_piv.keyframe_insert(data_path="location", frame=f)
                globe_piv.keyframe_insert(data_path="rotation_euler", frame=f)
                globe_piv.keyframe_insert(data_path="scale", frame=f)
                blast_orb.keyframe_insert(data_path="scale", frame=f)
                shock_ring.keyframe_insert(data_path="scale", frame=f)
    elif prop_id == "mountain_trail":
        rock_mat = make_material("MtnRock", (0.42, 0.46, 0.52), roughness=0.72)
        snow_mat = make_material("MtnSnow", (0.96, 0.98, 1.0), roughness=0.45, vibrant_boost=1.0)
        make_box("MtnBase", (6.5, 4.2, 3.6), (lx + 1.4, ly + 4.5, lz + 1.8), rock_mat, 0.15)
        make_box("MtnMid", (4.2, 3.0, 2.6), (lx + 1.5, ly + 4.7, lz + 4.5), rock_mat, 0.12)
        make_box("MtnPeak", (2.1, 1.8, 1.4), (lx + 1.5, ly + 4.8, lz + 6.2), snow_mat, 0.10)
    elif prop_id == "emergency_alert_sign":
        warn_red = make_material("WarnRed", (1.0, 0.12, 0.14), emission_strength=3.6, force_unique=True)
        make_cylinder("EmergPostL", 0.09, 4.3, (lx - 1.35, ly, lz + 2.15), metal_mat)
        make_cylinder("EmergPostR", 0.09, 4.3, (lx + 1.35, ly, lz + 2.15), metal_mat)
        board = make_box("EmergBoard", (3.2, 0.24, 1.75), (lx, ly, lz + 3.45), warn_red, 0.05)
        make_text_sign("EmergTxt", "EMERGENCY!\nSTOP WALKING", (lx, ly - 0.15, lz + 3.45), (math.radians(90), 0.0, 0.0), 0.22, white_mat)
        if frame_end > frame_start:
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                bs = warn_red.node_tree.nodes.get("Principled BSDF") if warn_red.node_tree else None
                if bs and "Emission Strength" in bs.inputs:
                    bs.inputs["Emission Strength"].default_value = 4.6 if (i % 6) < 3 else 1.6
                    bs.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=f)
                board.rotation_euler = (0.0, 0.0, math.sin(i * 0.35) * 0.02)
                board.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "the_end_skull_card":
        black_bg = make_material("PureBlackEnd", (0.0, 0.0, 0.0), roughness=1.0, vibrant_boost=1.0)
        end_glow = make_material("EndGlowWhite", (1.0, 0.96, 0.96), emission_strength=4.5, vibrant_boost=1.0)
        skull_dark = make_material("SkullDark", (0.05, 0.05, 0.08), roughness=1.0, vibrant_boost=1.0)
        make_box("EndBlackBackdrop", (24.0, 0.4, 30.0), (0.0, 0.2, 1.0), black_bg, 0.0)
        make_text_sign("TheEndTxt", "THE END.", (0.0, -0.4, 2.48), (math.radians(90), 0, 0), 0.20, end_glow)
        # Cute blocky Roblox skull centered below THE END
        make_box("SkullHead", (0.64, 0.20, 0.52), (0.0, -0.42, 1.72), end_glow, 0.08)
        make_box("SkullJaw", (0.42, 0.18, 0.20), (0.0, -0.42, 1.38), end_glow, 0.04)
        make_box("SkullEyeL", (0.14, 0.06, 0.14), (-0.14, -0.53, 1.75), skull_dark, 0.01)
        make_box("SkullEyeR", (0.14, 0.06, 0.14), (0.14, -0.53, 1.75), skull_dark, 0.01)
    elif prop_id == "no_farting_sign":
        warn_red = make_material("NoFartRed", (1.0, 0.12, 0.16), emission_strength=3.6, force_unique=True)
        make_cylinder("NoFartPostL", 0.09, 4.3, (lx - 1.35, ly, lz + 2.15), metal_mat)
        make_cylinder("NoFartPostR", 0.09, 4.3, (lx + 1.35, ly, lz + 2.15), metal_mat)
        board = make_box("NoFartBoard", (3.2, 0.24, 1.75), (lx, ly, lz + 3.45), warn_red, 0.05)
        make_box("NoFartInner", (2.85, 0.26, 1.40), (lx, ly, lz + 3.45), dark_mat, 0.03)
        make_text_sign("NoFartTxt", "NO MORE\nFARTING!", (lx, ly - 0.16, lz + 3.45), (math.radians(90), 0.0, 0.0), 0.24, gold_mat)
        if frame_end > frame_start:
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                bs = warn_red.node_tree.nodes.get("Principled BSDF") if warn_red.node_tree else None
                if bs and "Emission Strength" in bs.inputs:
                    bs.inputs["Emission Strength"].default_value = 4.8 if (i % 6) < 3 else 1.4
                    bs.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=f)
                board.rotation_euler = (0.0, 0.0, math.sin(i * 0.4) * 0.03)
                board.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "prison_bars":
        cage_piv = bpy.data.objects.new("PrisonBarsPivot", None)
        bpy.context.scene.collection.objects.link(cage_piv)
        cage_piv.location = (lx, ly - 0.85, lz)
        make_box("CellTopBar", (2.8, 0.20, 0.18), (0.0, 0.0, 3.1), metal_mat, 0.02, cage_piv)
        make_box("CellBotBar", (2.8, 0.20, 0.18), (0.0, 0.0, 0.1), metal_mat, 0.02, cage_piv)
        for bx in (-1.2, -0.6, 0.0, 0.6, 1.2):
            make_cylinder(f"Bar_{bx}", 0.06, 3.0, (bx, 0.0, 1.6), metal_mat, parent=cage_piv)
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                slam = min(1.0, u / 0.35)
                cage_piv.location = (lx, ly - 0.85, lz + 3.8 * (1.0 - slam * slam))
                cage_piv.keyframe_insert(data_path="location", frame=f)
    elif prop_id == "mayor_podium_boom":
        make_box("MayorPodium", (1.2, 0.8, 1.15), (lx, ly - 0.75, lz + 0.575), wood_mat, 0.03)
        make_cylinder("MayorMicStand", 0.03, 0.45, (lx, ly - 0.85, lz + 1.35), metal_mat)
        # Exploding glass panes & airborne flying car!
        glass_m = make_material("GlassShard", (0.65, 0.90, 1.0), roughness=0.1, emission_strength=1.4, alpha=0.65)
        fly_car = make_box("FlyingCar", (1.4, 2.6, 0.7), (lx + 2.2, ly + 1.8, lz + 0.5), red_mat, 0.05)
        shards = [make_box(f"WinShard_{si}", (0.38, 0.06, 0.38), (lx - 1.6 + si * 0.8, ly + 2.0, lz + 2.2), glass_m, 0.01) for si in range(5)]
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                bu = max(0.0, (i / total) - 0.25) / 0.75
                fly_car.location = (lx + 2.2 - bu * 4.5, ly + 1.8, lz + 0.5 + bu * 5.2)
                fly_car.rotation_euler = (bu * 4.2, bu * 5.8, bu * 2.5)
                fly_car.keyframe_insert(data_path="location", frame=f)
                fly_car.keyframe_insert(data_path="rotation_euler", frame=f)
                for si, sh in enumerate(shards):
                    sh.location = (lx - 1.6 + si * 0.8 + (si - 2) * bu * 1.4, ly + 2.0 - bu * 4.0, lz + 2.2 + bu * (1.2 + si * 0.4))
                    sh.rotation_euler = (bu * 6.0, bu * 5.0, 0.0)
                    sh.keyframe_insert(data_path="location", frame=f)
                    sh.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "town_launch_space":
        space_bg = make_material("SpaceDark", (0.01, 0.015, 0.045), roughness=1.0, vibrant_boost=1.0)
        star_mat = make_material("SpaceStarL", (1.0, 0.98, 0.88), emission_strength=3.8, vibrant_boost=1.0)
        green_plume = make_material("FartRocketPlume", (0.36, 0.94, 0.14), emission_strength=3.0, alpha=0.78, force_unique=True)
        gold_core = make_material("FartGoldCore", (0.85, 0.98, 0.22), emission_strength=3.6, alpha=0.82, force_unique=True)
        earth_blue = make_material("EarthCurve", (0.12, 0.50, 0.95), roughness=0.4, emission_strength=0.35)
        earth_green = make_material("EarthLandS", (0.22, 0.80, 0.34), roughness=0.5)
        make_box("SpaceSkyBack", (48.0, 0.4, 52.0), (0.0, 8.2, 4.0), space_bg, 0.0)
        make_box("SpaceFloorCover", (48.0, 32.0, 0.4), (0.0, 0.0, 0.04), space_bg, 0.0)
        stars = [make_box(f"RocketStar_{si}", (0.14, 0.14, 0.28), (-4.2 + (si % 5) * 2.1, 6.8, 0.4 + (si // 5) * 3.0), star_mat, 0.0) for si in range(15)]
        earth_b = make_cylinder("EarthHorizon", 5.8, 1.2, (0.0, 5.2, -2.8), earth_blue, rotation=(math.radians(90), 0.0, 0.0))
        earth_c = make_box("EarthContinent", (2.6, 0.6, 1.5), (-0.8, 4.4, -0.8), earth_green, 0.1)

        town_piv = bpy.data.objects.new("TownRocketPivot", None)
        bpy.context.scene.collection.objects.link(town_piv)
        town_piv.location = (0.0, 3.6, 1.8)
        make_box("TownBasePlate", (3.2, 2.4, 0.28), (0.0, 0.0, 0.0), earth_green, 0.05, town_piv)
        make_box("MiniHouse1", (0.85, 0.85, 0.95), (-0.85, 0.2, 0.60), blue_mat, 0.03, town_piv)
        make_box("MiniHouse2", (0.95, 0.85, 1.15), (0.85, 0.1, 0.70), red_mat, 0.03, town_piv)
        make_box("MiniMayorHall", (0.75, 0.75, 1.45), (0.0, -0.35, 0.85), gold_mat, 0.03, town_piv)
        make_box("MiniCar", (0.45, 0.85, 0.35), (0.0, -0.95, 0.30), white_mat, 0.03, town_piv)
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=1.35, radius2=0.35, depth=2.6, location=(0.0, 0.0, -1.4))
        plume_1 = bpy.context.active_object
        plume_1.name = "FartPlumeOuter"
        plume_1.data.materials.append(green_plume)
        plume_1.parent = town_piv
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.68, radius2=0.18, depth=3.1, location=(0.0, 0.0, -1.65))
        plume_2 = bpy.context.active_object
        plume_2.name = "FartPlumeCore"
        plume_2.data.materials.append(gold_core)
        plume_2.parent = town_piv
        if frame_end > frame_start:
            total = max(1, frame_end - frame_start)
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                u = i / total
                vib = math.sin(i * 3.1) * 0.06
                town_piv.location = (vib, 3.6, 1.6 + u * 3.2)
                town_piv.rotation_euler = (math.radians(-6.0), math.radians(vib * 35.0), u * 0.4)
                plume_1.scale = (1.0 + 0.18 * math.sin(i * 1.9), 1.0, 0.85 + u * 0.45)
                plume_2.scale = (1.0, 1.0, 0.90 + u * 0.55)
                town_piv.keyframe_insert(data_path="location", frame=f)
                town_piv.keyframe_insert(data_path="rotation_euler", frame=f)
                plume_1.keyframe_insert(data_path="scale", frame=f)
                plume_2.keyframe_insert(data_path="scale", frame=f)
                earth_b.location = (0.0, 5.2, -2.8 - u * 3.4)
                earth_c.location = (-0.8, 4.4, -0.8 - u * 3.4)
                earth_b.keyframe_insert(data_path="location", frame=f)
                earth_c.keyframe_insert(data_path="location", frame=f)
                for si, st in enumerate(stars):
                    sz = ((0.4 + (si // 5) * 3.0 - u * 6.5) % 9.0) + 0.2
                    st.location = (-4.2 + (si % 5) * 2.1, 6.8, sz)
                    st.keyframe_insert(data_path="location", frame=f)
    elif prop_id == "aliens_smelled_card":
        black_bg = make_material("PureBlackAlien", (0.0, 0.0, 0.02), roughness=1.0, vibrant_boost=1.0)
        alien_green = make_material("AlienLime", (0.38, 1.0, 0.24), emission_strength=3.8, vibrant_boost=1.0)
        end_glow = make_material("EndGlowAlien", (0.94, 1.0, 0.88), emission_strength=4.5, vibrant_boost=1.0)
        eye_dark = make_material("AlienEye", (0.02, 0.04, 0.02), roughness=1.0, vibrant_boost=1.0)
        make_box("AlienBackdrop", (36.0, 0.4, 42.0), (0.0, 0.4, 2.0), black_bg, 0.0)
        make_box("AlienFloorBlack", (36.0, 24.0, 0.4), (0.0, -4.0, 0.04), black_bg, 0.0)
        make_text_sign("Part2AlienTxt", "PART 2:\nTHE ALIENS SMELLED\nUS COMING", (0.0, -0.45, 2.85), (math.radians(90), 0, 0), 0.14, end_glow)
        # Cute blocky green Alien head below text
        make_box("AlienHead", (0.76, 0.22, 0.58), (0.0, -0.45, 1.56), alien_green, 0.08)
        make_box("AlienEyeL", (0.18, 0.06, 0.16), (-0.17, -0.57, 1.62), eye_dark, 0.02)
        make_box("AlienEyeR", (0.18, 0.06, 0.16), (0.17, -0.57, 1.62), eye_dark, 0.02)
        make_cylinder("AlienAntL", 0.03, 0.35, (-0.18, -0.45, 2.00), alien_green, rotation=(0, math.radians(-16), 0))
        make_cylinder("AlienAntR", 0.03, 0.35, (0.18, -0.45, 2.00), alien_green, rotation=(0, math.radians(16), 0))
    elif prop_id == "height_rule_sign":
        make_cylinder("HSignPostL", 0.08, 4.2, (lx - 1.2, ly, lz + 2.1), metal_mat)
        make_cylinder("HSignPostR", 0.08, 4.2, (lx + 1.2, ly, lz + 2.1), metal_mat)
        make_box("HSignBoard", (2.9, 0.20, 1.55), (lx, ly, lz + 3.55), gold_mat, 0.04)
        make_box("HSignInner", (2.6, 0.22, 1.28), (lx, ly, lz + 3.55), dark_mat, 0.02)
        make_text_sign("HSignTxt", "PAY WITH HEIGHT\nBURGER = 2 IN\nCAR = 2 FT", (lx, ly - 0.14, lz + 3.55), (math.radians(90), 0.0, 0.0), 0.14, white_mat)
        # Tall vertical stadiometer ruler next to sign
        make_box("HeightRulerCol", (0.28, 0.12, 3.6), (lx + 1.9, ly - 0.1, lz + 1.8), gold_mat, 0.02)
        for ti in range(7):
            make_box(f"RulerTick_{ti}", (0.22, 0.14, 0.05), (lx + 1.84, ly - 0.12, lz + 0.4 + ti * 0.50), red_mat, 0.0)
    elif prop_id == "height_burger_counter":
        bun_m = make_material("BurgerBun", (0.94, 0.68, 0.28), roughness=0.55)
        patty_m = make_material("BurgerPatty", (0.36, 0.18, 0.10), roughness=0.68)
        tag_red = make_material("TagRedGlow", (1.0, 0.14, 0.18), emission_strength=3.4, force_unique=True)
        make_box("DinerCounter", (2.2, 1.1, 0.95), (lx, ly, lz + 0.475), teal_mat, 0.03)
        burg = bpy.data.objects.new("JumboBurgerPivot", None)
        bpy.context.scene.collection.objects.link(burg)
        burg.location = (lx, ly - 0.1, lz + 1.25)
        make_cylinder("BurgBotBun", 0.44, 0.16, (0.0, 0.0, -0.14), bun_m, parent=burg)
        make_cylinder("BurgPatty", 0.46, 0.14, (0.0, 0.0, 0.0), patty_m, parent=burg)
        make_box("BurgCheese", (0.68, 0.68, 0.06), (0.0, 0.0, 0.10), gold_mat, 0.01, parent=burg, rotation=(0, 0, 0.4))
        make_cylinder("BurgTopBun", 0.44, 0.20, (0.0, 0.0, 0.22), bun_m, parent=burg)
        make_box("PriceTagBg", (1.35, 0.10, 0.56), (lx, ly - 0.1, lz + 2.15), tag_red, 0.02)
        make_text_sign("PriceTagTxt", "-2 INCHES", (lx, ly - 0.18, lz + 2.15), (math.radians(90), 0.0, 0.0), 0.16, white_mat)
        _animate_hover_spin(burg, (lx, ly - 0.1, lz + 1.25), frame_start, frame_end, amp=0.10)
    elif prop_id == "luxury_mansion_bags":
        vip_gold = make_material("VipGold", (1.0, 0.80, 0.22), roughness=0.25, metallic=0.7)
        pink_m = make_material("BagPink", (1.0, 0.22, 0.64), roughness=0.35)
        make_box("MansionWall", (4.8, 0.8, 4.2), (lx, ly + 2.8, lz + 2.1), white_mat, 0.04)
        make_box("MansionDoor", (1.2, 0.9, 2.4), (lx, ly + 2.75, lz + 1.2), vip_gold, 0.03)
        make_box("PriceTagCar", (1.6, 0.12, 0.64), (lx, ly + 2.2, lz + 3.6), red_mat, 0.02)
        make_text_sign("PriceCarTxt", "-2 FEET", (lx, ly + 2.12, lz + 3.6), (math.radians(90), 0.0, 0.0), 0.20, white_mat)
        for bi, (bx, mat_b) in enumerate(((-0.9, pink_m), (0.9, blue_mat), (1.4, gold_mat))):
            make_box(f"ShopBag_{bi}", (0.48, 0.34, 0.58), (lx + bx, ly + 0.4, lz + 0.29), mat_b, 0.03)
    elif prop_id == "floorboard_wall_hideout":
        plank_m = make_material("FloorPlank", (0.54, 0.34, 0.18), roughness=0.68)
        wall_m = make_material("InnerWall", (0.86, 0.82, 0.72), roughness=0.62)
        gap_dark = make_material("GapDark", (0.04, 0.04, 0.06), roughness=0.9)
        make_box("MacroWallL", (3.2, 0.5, 4.5), (-2.1, 1.8, 2.25), wall_m, 0.02)
        make_box("MacroWallR", (3.2, 0.5, 4.5), (2.1, 1.8, 2.25), wall_m, 0.02)
        make_box("CrackHollow", (1.2, 0.8, 2.2), (0.0, 2.2, 1.1), gap_dark, 0.0)
        make_box("PlankBase", (7.5, 4.0, 0.22), (0.0, 0.6, 0.11), plank_m, 0.02)
        # 3 ultra-tiny people peeking out from inside the wall gap!
        tiny_skin = make_material("TinySkin", (0.98, 0.80, 0.64), roughness=0.4)
        for ti, (tx, col_s) in enumerate(((-0.34, blue_mat), (0.0, red_mat), (0.34, gold_mat))):
            tp = bpy.data.objects.new(f"TinyWallDweller_{ti}", None)
            bpy.context.scene.collection.objects.link(tp)
            tp.location = (tx, 1.85, 0.22)
            make_box(f"TDLeg_{ti}", (0.14, 0.10, 0.24), (0.0, 0.0, 0.12), dark_mat, 0.01, tp)
            make_box(f"TDTorso_{ti}", (0.18, 0.10, 0.22), (0.0, 0.0, 0.35), col_s, 0.01, tp)
            make_box(f"TDHead_{ti}", (0.16, 0.16, 0.16), (0.0, 0.0, 0.55), tiny_skin, 0.02, tp)
            if frame_end > frame_start:
                for i, f in enumerate(range(frame_start, frame_end + 1)):
                    tp.location = (tx, 1.85 - 0.35 * min(1.0, (i / max(1, frame_end - frame_start)) * 1.8), 0.22 + abs(math.sin(i * 0.4 + ti)) * 0.04)
                    tp.keyframe_insert(data_path="location", frame=f)
    elif prop_id == "shoe_closeup_stage":
        shoe_blue = make_material("ShoeBlue", (0.14, 0.46, 0.94), roughness=0.38)
        make_box("GiantSole", (1.65, 3.2, 0.28), (0.0, 0.4, 0.14), white_mat, 0.05)
        make_box("GiantToeCap", (1.56, 1.65, 0.58), (0.0, -0.35, 0.56), shoe_blue, 0.08)
        make_box("GiantHeel", (1.56, 1.55, 1.15), (0.0, 1.15, 0.84), shoe_blue, 0.08)
        for li in range(3):
            make_box(f"ShoeLace_{li}", (1.1, 0.14, 0.08), (0.0, 0.25 + li * 0.26, 0.90 + li * 0.14), white_mat, 0.02)
    elif prop_id == "burger_one_inch_tag":
        black_bg = make_material("OneInchBg", (0.02, 0.02, 0.04), roughness=1.0, vibrant_boost=1.0)
        bun_m = make_material("BurgerBunBig", (0.94, 0.68, 0.28), roughness=0.52)
        patty_m = make_material("BurgerPattyBig", (0.36, 0.18, 0.10), roughness=0.68)
        tag_red = make_material("OneInchRed", (1.0, 0.10, 0.14), emission_strength=4.2, force_unique=True)
        end_w = make_material("OneInchWhite", (1.0, 0.98, 0.98), emission_strength=4.0, vibrant_boost=1.0)
        make_box("OneInchBackdrop", (36.0, 0.4, 42.0), (0.0, 2.2, 2.0), black_bg, 0.0)
        make_cylinder("BigBurgBot", 0.72, 0.24, (0.0, 0.0, 1.15), bun_m)
        make_cylinder("BigBurgPat", 0.75, 0.22, (0.0, 0.0, 1.36), patty_m)
        make_box("BigBurgChz", (1.10, 1.10, 0.08), (0.0, 0.0, 1.50), gold_mat, 0.02, rotation=(0, 0, 0.4))
        make_cylinder("BigBurgTop", 0.72, 0.30, (0.0, 0.0, 1.70), bun_m)
        tag_box = make_box("RedPriceTag", (2.15, 0.14, 0.92), (0.0, -0.55, 2.65), tag_red, 0.03)
        make_text_sign("RedTagText", "ONE MORE\nINCH.", (0.0, -0.66, 2.65), (math.radians(90), 0.0, 0.0), 0.22, end_w)
        if frame_end > frame_start:
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                s = 1.0 + 0.08 * math.sin(i * 0.6)
                tag_box.scale = (s, 1.0, s)
                tag_box.keyframe_insert(data_path="scale", frame=f)
    elif prop_id == "library_clock_217":
        brass_m = make_material("ClockBrass", (0.86, 0.68, 0.24), roughness=0.28, metallic=0.7)
        dial_m = make_material("ClockDialGlow", (0.94, 0.98, 1.0), emission_strength=1.6, vibrant_boost=1.0)
        hand_red = make_material("ClockRedGlow", (1.0, 0.14, 0.20), emission_strength=3.6)
        make_box("ClockCase", (1.35, 0.65, 3.1), (lx, ly, lz + 1.55), wood_mat, 0.04)
        make_box("ClockCrown", (1.55, 0.78, 0.35), (lx, ly, lz + 3.15), brass_m, 0.03)
        make_cylinder("ClockRim", 0.56, 0.14, (lx, ly - 0.32, lz + 2.45), brass_m, rotation=(math.radians(90), 0, 0))
        make_cylinder("ClockFace", 0.48, 0.16, (lx, ly - 0.34, lz + 2.45), dial_m, rotation=(math.radians(90), 0, 0))
        # Hour hand ~2 o'clock, minute hand ~17 min
        make_box("ClockHourHand", (0.06, 0.05, 0.24), (lx + 0.09, ly - 0.43, lz + 2.52), dark_mat, 0.0, rotation=(0.0, math.radians(-58), 0.0))
        make_box("ClockMinHand", (0.045, 0.05, 0.36), (lx + 0.16, ly - 0.44, lz + 2.42), hand_red, 0.0, rotation=(0.0, math.radians(-102), 0.0))
        make_text_sign("Clock217Txt", "2:17 AM", (lx, ly - 0.36, lz + 1.62), (math.radians(90), 0.0, 0.0), 0.18, hand_red)
        pend = make_cylinder("ClockPendulum", 0.16, 0.08, (lx, ly - 0.18, lz + 0.85), brass_m, rotation=(math.radians(90), 0, 0))
        _animate_rock(pend, (lx, ly - 0.18, lz + 0.85), frame_start, frame_end)
    elif prop_id == "step_counter_sign":
        panel_dark = make_material("StepPanelDark", (0.06, 0.08, 0.14), roughness=0.35)
        neon_cyan = make_material("StepCyan", (0.14, 0.90, 1.0), emission_strength=3.6)
        neon_red = make_material("StepRed", (1.0, 0.14, 0.22), emission_strength=4.2)
        make_cylinder("StepPost", 0.07, 1.4, (lx, ly, lz + 0.7), metal_mat)
        board = make_box("StepBoard", (2.15, 0.14, 0.92), (lx, ly, lz + 1.85), panel_dark, 0.03)
        make_box("StepRim", (2.28, 0.10, 1.04), (lx, ly + 0.03, lz + 1.85), neon_red, 0.03)
        banner_up = (rule_banner or "32 STEPS").upper()
        label_str = "29.. 30.. 31.." if "29" in banner_up or "31" in banner_up else ("COUNT EVERY STEP" if "COUNT" in banner_up else "32 STEPS = LEAVE")
        make_text_sign("StepSignTxt", label_str, (lx, ly - 0.09, lz + 1.85), (math.radians(90), 0.0, 0.0), 0.16, neon_cyan)
        if frame_end > frame_start:
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                s = 1.0 + 0.045 * math.sin(i * 0.45)
                board.scale = (s, 1.0, s)
                board.keyframe_insert(data_path="scale", frame=f)
    elif prop_id == "flashlight":
        beam_mat = make_material("FlashBeamMat", (1.0, 0.95, 0.76), emission_strength=2.2, alpha=0.20)
        make_cylinder("FlashBody", 0.07, 0.38, (lx, ly, lz + 0.95), dark_mat, rotation=(math.radians(82), 0, 0))
        make_cylinder("FlashRim", 0.09, 0.10, (lx, ly - 0.18, lz + 0.98), gold_mat, rotation=(math.radians(82), 0, 0))
        cone = make_cylinder("FlashCone", 0.55, 2.8, (lx, ly - 1.55, lz + 1.15), beam_mat, rotation=(math.radians(84), 0, 0))
        spot = bpy.data.lights.new("FlashlightSpot", type="SPOT")
        spot.energy = 380.0
        spot.color = (1.0, 0.95, 0.82)
        spot.spot_size = math.radians(44)
        spot_obj = bpy.data.objects.new("FlashlightSpot", spot)
        bpy.context.scene.collection.objects.link(spot_obj)
        spot_obj.location = (lx, ly - 0.25, lz + 1.05)
        spot_obj.rotation_euler = (math.radians(86), 0.0, 0.0)
        if frame_end > frame_start:
            for i, f in enumerate(range(frame_start, frame_end + 1)):
                sway = math.sin(i * 0.28) * 0.14
                cone.rotation_euler = (math.radians(84), 0.0, sway)
                spot_obj.rotation_euler = (math.radians(86), 0.0, sway)
                cone.keyframe_insert(data_path="rotation_euler", frame=f)
                spot_obj.keyframe_insert(data_path="rotation_euler", frame=f)
    elif prop_id == "thought_32":
        cloud_m = make_material("ThoughtBubbleWhite", (0.98, 0.98, 1.0), emission_strength=0.9, vibrant_boost=1.0)
        ink_red = make_material("ThoughtInkRed", (0.96, 0.14, 0.22), emission_strength=2.8)
        piv = bpy.data.objects.new("ThoughtCloud32", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx + 0.95, ly - 0.15, lz + 2.95)
        make_box("ThoughtDot1", (0.18, 0.14, 0.18), (-0.42, 0.0, -0.52), cloud_m, 0.06, parent=piv)
        make_box("ThoughtDot2", (0.28, 0.14, 0.26), (-0.24, 0.0, -0.32), cloud_m, 0.08, parent=piv)
        make_box("ThoughtMain", (1.65, 0.18, 0.95), (0.0, 0.0, 0.12), cloud_m, 0.22, parent=piv)
        make_text_sign("Thought32Txt", "32 STEPS!", (0.0, -0.12, 0.12), (math.radians(90), 0.0, 0.0), 0.22, ink_red, parent=piv)
        _animate_hover_spin(piv, (lx + 0.95, ly - 0.15, lz + 2.95), frame_start, frame_end, amp=0.10)
    elif prop_id == "fourth_floor_door":
        door_frame_m = make_material("F4DoorFrame", (0.24, 0.16, 0.12), roughness=0.55)
        crack_glow = make_material("F4CrackRed", (1.0, 0.12, 0.28), emission_strength=4.5)
        sign_gold = make_material("F4SignGold", (1.0, 0.78, 0.18), emission_strength=2.2)
        make_box("F4ArchOuter", (2.8, 0.5, 3.6), (lx, ly + 2.4, lz + 1.8), door_frame_m, 0.04)
        make_box("F4DoorCrack", (1.5, 0.2, 2.8), (lx, ly + 2.38, lz + 1.4), crack_glow, 0.02)
        make_box("F4Plaque", (2.1, 0.24, 0.56), (lx, ly + 2.15, lz + 3.15), dark_mat, 0.02)
        make_text_sign("F4PlaqueTxt", "FLOOR 4", (lx, ly + 2.00, lz + 3.15), (math.radians(90), 0.0, 0.0), 0.22, sign_gold)
    elif prop_id == "exit_door_locked":
        steel_m = make_material("ExitSteel", (0.34, 0.38, 0.45), roughness=0.35, metallic=0.7)
        chain_m = make_material("ExitChain", (0.72, 0.76, 0.82), roughness=0.25, metallic=0.85)
        no_exit_red = make_material("NoExitRed", (1.0, 0.12, 0.16), emission_strength=4.2)
        make_box("LockedExitFrame", (2.4, 0.35, 3.1), (lx, ly + 2.6, lz + 1.55), dark_mat, 0.02)
        make_box("LockedExitLeaf", (1.95, 0.22, 2.7), (lx, ly + 2.52, lz + 1.35), steel_m, 0.02)
        make_box("ExitChainBar1", (2.1, 0.28, 0.16), (lx, ly + 2.42, lz + 1.25), chain_m, 0.02, rotation=(0, math.radians(12), 0))
        make_box("ExitChainBar2", (2.1, 0.28, 0.16), (lx, ly + 2.42, lz + 1.65), chain_m, 0.02, rotation=(0, math.radians(-12), 0))
        make_box("NoExitSignBox", (1.55, 0.18, 0.52), (lx, ly + 2.40, lz + 2.95), dark_mat, 0.02)
        make_text_sign("NoExitSignTxt", "NO EXIT", (lx, ly + 2.28, lz + 2.95), (math.radians(90), 0.0, 0.0), 0.20, no_exit_red)
    elif prop_id == "police_cruiser":
        cop_white = make_material("CopWhite", (0.96, 0.97, 0.99), roughness=0.25, vibrant_boost=1.0)
        cop_black = make_material("CopBlack", (0.08, 0.10, 0.14), roughness=0.32)
        bar_red = make_material("CopBarRed", (1.0, 0.10, 0.16), emission_strength=4.8, force_unique=True)
        bar_blue = make_material("CopBarBlue", (0.12, 0.45, 1.0), emission_strength=4.8, force_unique=True)
        piv = bpy.data.objects.new("PoliceCruiserProp", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = (lx + 1.6, ly + 2.4, lz)
        piv.rotation_euler = (0.0, 0.0, math.radians(-28))
        make_box("CopBody", (3.6, 1.75, 0.78), (0.0, 0.0, 0.58), cop_black, 0.06, parent=piv)
        make_box("CopDoorW", (1.6, 1.78, 0.72), (0.0, 0.0, 0.58), cop_white, 0.04, parent=piv)
        make_box("CopCab", (1.85, 1.52, 0.65), (-0.1, 0.0, 1.24), cop_white, 0.05, parent=piv)
        make_box("CopBarR", (0.28, 0.62, 0.18), (-0.1, -0.34, 1.66), bar_red, 0.02, parent=piv)
        make_box("CopBarB", (0.28, 0.62, 0.18), (-0.1, 0.34, 1.66), bar_blue, 0.02, parent=piv)
        for wx in (-1.05, 1.05):
            for wy in (-0.86, 0.86):
                make_cylinder(f"CopWheel_{wx}_{wy}", 0.36, 0.24, (wx, wy, 0.36), cop_black, rotation=(math.radians(90), 0, 0), parent=piv)
    else:
        make_box(f"{prop_id}_Crate", (0.85, 0.85, 0.85), (lx, ly, lz + 0.425), blue_mat, 0.04)
        make_text_sign(
            f"{prop_id}_Label",
            prop_id.replace("_", " ").upper()[:12],
            (lx, ly - 0.44, lz + 0.45),
            (math.radians(90), 0.0, 0.0),
            0.12,
            white_mat,
        )
