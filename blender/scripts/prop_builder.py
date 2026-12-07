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
