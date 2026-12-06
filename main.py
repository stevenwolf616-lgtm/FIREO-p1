import pygame
import sys
import math
import json
import os

pygame.init()
pygame.font.init()

info = pygame.display.Info()
SCR_W = info.current_w if info.current_w > 0 else 412
SCR_H = info.current_h if info.current_h > 0 else 915
screen = pygame.display.set_mode((SCR_W, SCR_H), pygame.FULLSCREEN)
pygame.display.set_caption("FIREO")
clock = pygame.time.Clock()

GAME_W, GAME_H = 840, 460
canvas = pygame.Surface((GAME_W, GAME_H)).convert()

rot_raw_w, rot_raw_h = GAME_H, GAME_W
scale = min(SCR_W / rot_raw_w, SCR_H / rot_raw_h)
DRAW_W = int(rot_raw_w * scale)
DRAW_H = int(rot_raw_h * scale)
OFFSET_X = (SCR_W - DRAW_W) // 2
OFFSET_Y = (SCR_H - DRAW_H) // 2

font = pygame.font.SysFont(None, 25)
hud_small = pygame.font.SysFont(None, 22)
btn_font = pygame.font.SysFont(None, 24)
ctrl_font = pygame.font.SysFont(None, 26)
lvl_font = pygame.font.SysFont(None, 21)
big_font = pygame.font.SysFont(None, 64)
title_font = pygame.font.SysFont(None, 84)
sub_font = pygame.font.SysFont(None, 32)

WHITE = (255, 255, 255)
BLACK = (15, 15, 15)
RED = (220, 30, 30)
YELLOW = (250, 210, 20)
GOLD = (245, 195, 25)
GOLD_LOCKED = (185, 175, 130)
AMBER = (235, 165, 20)
BOOST_COLOR = (30, 195, 165)
LOCK_BG = (195, 195, 195)
LOCK_TXT = (115, 115, 115)
BLUE_SKIN = (35, 110, 235)
PINK_SKIN = (235, 95, 165)
BAR_BG = (210, 210, 210)
SAFE_TINT = (238, 246, 238)
BTN_IDLE = (255, 255, 255)
BTN_ACTIVE = (40, 40, 40)

CTRL_DARK = (62, 62, 62)
CTRL_DARK_ACTIVE = (28, 28, 28)
CTRL_DARK_DISABLED = (125, 125, 125)
CTRL_TXT = (205, 205, 205)

GRAVITY = 0.9
JUMP_FORCE = -16.5
BOOST_JUMP_FORCE = -21.5
PLAYER_SPEED = 7.5
PLAYER_W, PLAYER_H = 40, 50
ENEMY_W, ENEMY_H = 38, 45

MAX_HP = 6.0
START_LIVES = 3
MAG_SIZE = 6
EXTRA_BULLETS = 6
PICKUP_AMMO = 6
PLAYER_BULLET_RADIUS = 3
ENEMY_BULLET_RADIUS = 3
ENEMY_BULLET_DMG = 0.5

ground_y = GAME_H - 22
PLAY_VIEW_H = GAME_H
control_top = GAME_H - 104

NUM_CHUNKS = 5
CHUNK_W = GAME_W
LEVEL_W = CHUNK_W * NUM_CHUNKS

SAFE_ZONE_LEFT = 20
SAFE_ZONE_RIGHT = 230
RESPAWN_X = 95.0
RESPAWN_Y = float(ground_y - PLAYER_H)

LEVEL_NAMES = [
    "1. CLASSIC",
    "2. SKY ISLANDS",
    "3. PRECISION",
    "4. TOWER CLIMB",
    "5. RUSH",
]

try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE_DIR = os.getcwd()
SAVE_FILE_PATH = os.path.join(BASE_DIR, "fireo_save.json")

SPRITE_DIRS = [
    os.path.join(BASE_DIR, "assets"),
    BASE_DIR,
    os.path.join(os.getcwd(), "assets"),
    os.getcwd(),
]


def _find_sprite_file(base_name):
    target_lower = base_name.lower()
    valid_exts = (".png", ".jpg", ".jpeg", ".bmp", ".webp")
    seen = set()
    for folder in SPRITE_DIRS:
        norm_folder = os.path.abspath(folder)
        if norm_folder in seen or not os.path.isdir(norm_folder):
            continue
        seen.add(norm_folder)
        for root, _, files in os.walk(norm_folder):
            for fname in files:
                low = fname.lower()
                stem = low
                while any(stem.endswith(ext) for ext in valid_exts):
                    stem = os.path.splitext(stem)[0]
                if stem == target_lower and any(low.endswith(ext) for ext in valid_exts):
                    return os.path.join(root, fname)
    return None


def _load_raw_image(base_name, use_alpha=True):
    path = _find_sprite_file(base_name)
    if path is None:
        return None
    try:
        loaded = pygame.image.load(path)
        return loaded.convert_alpha() if use_alpha else loaded.convert()
    except Exception:
        return None


def _load_directional_frame(base_name, target_w, target_h):
    img = _load_raw_image(base_name, use_alpha=True)
    if img is None:
        return None
    if img.get_size() != (target_w, target_h):
        img = pygame.transform.smoothscale(img, (target_w, target_h)).convert_alpha()
    return {1: img, -1: pygame.transform.flip(img, True, False).convert_alpha()}


def load_player_skin_sprites(skin_prefix):
    return {
        "idle": _load_directional_frame(skin_prefix, PLAYER_W, PLAYER_H),
        "right": _load_directional_frame(f"{skin_prefix}_right", PLAYER_W, PLAYER_H),
        "left": _load_directional_frame(f"{skin_prefix}_left", PLAYER_W, PLAYER_H),
        "shoot": _load_directional_frame(f"{skin_prefix}_shoot", PLAYER_W, PLAYER_H),
    }


def load_ground_enemy_sprites():
    return {
        "idle": _load_directional_frame("enimy_ground", ENEMY_W, ENEMY_H),
        "right": _load_directional_frame("enimy_ground_right", ENEMY_W, ENEMY_H),
        "left": _load_directional_frame("enimy_ground_left", ENEMY_W, ENEMY_H),
        "shoot": _load_directional_frame("enimy_ground_shoot", ENEMY_W, ENEMY_H),
    }


def load_sky_enemy_sprites():
    return {"idle": _load_directional_frame("enimy_sky", ENEMY_W, ENEMY_H)}


def load_chunk_background():
    raw_bg = _load_raw_image("background", use_alpha=False)
    if raw_bg is None:
        return None
    if raw_bg.get_size() != (CHUNK_W, PLAY_VIEW_H):
        return pygame.transform.scale(raw_bg, (CHUNK_W, PLAY_VIEW_H)).convert()
    return raw_bg


def load_cached_tile(base_name, target_h):
    raw = _load_raw_image(base_name, use_alpha=True)
    if raw is None:
        return None
    w, h = raw.get_size()
    if w <= 0 or h <= 0:
        return None
    if h != target_h:
        scaled_w = max(8, int(round(w * (target_h / float(h)))))
        return pygame.transform.scale(raw, (scaled_w, target_h)).convert_alpha()
    return raw


def make_flash_overlay(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((255, 60, 60, 110))
    return surf.convert_alpha()


SKIN_SPRITES = {
    "blue": load_player_skin_sprites("player_blue"),
    "pink": load_player_skin_sprites("player_pink"),
}
GROUND_ENEMY_SPRITES = load_ground_enemy_sprites()
SKY_ENEMY_SPRITES = load_sky_enemy_sprites()
CHUNK_BG_SPRITE = load_chunk_background()
GROUND_TILE_CACHED = load_cached_tile("ground", 22)
FLOATING_TILE_CACHED = load_cached_tile("floating", 16)
ENEMY_FLASH_OVERLAY = make_flash_overlay(ENEMY_W, ENEMY_H)
DIM_OVERLAY = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
DIM_OVERLAY.fill((255, 255, 255, 215))
DIM_OVERLAY = DIM_OVERLAY.convert_alpha()

CTRL_JUMP_TXT = ctrl_font.render("JUMP", True, CTRL_TXT).convert_alpha()
CTRL_FIRE_TXT = ctrl_font.render("FIRE", True, CTRL_TXT).convert_alpha()
SAFE_LBL_TXT = btn_font.render("SAFE", True, (90, 130, 90)).convert_alpha()
PICKUP_A_TXT = hud_small.render("A", True, BLACK).convert_alpha()

_hud_cache = {
    "key": None,
    "hud_surf": None,
    "hp_label": None,
    "lives_label": None,
    "mag_label": None,
    "mags_count_label": None,
}


def get_cached_hud_surfaces(lvl, kills, req, chunk, hp, lives, mag, res):
    key = (lvl, kills, req, chunk, hp, lives, mag, res)
    if _hud_cache["key"] != key:
        _hud_cache["key"] = key
        _hud_cache["hud_surf"] = font.render(
            f"Lvl {lvl}/5  |  Kills: {kills}/{req}  |  Chunk: {chunk}/{NUM_CHUNKS}",
            True, BLACK,
        ).convert_alpha()
        hp_disp = f"{hp:.1f}".rstrip("0").rstrip(".")
        _hud_cache["hp_label"] = hud_small.render(f"HP {hp_disp}/{int(MAX_HP)}", True, BLACK).convert_alpha()
        _hud_cache["lives_label"] = hud_small.render(f"LIVES: {lives}/{START_LIVES}", True, BLACK).convert_alpha()
        total_bullets_left = mag + res
        mags_left = math.ceil(total_bullets_left / MAG_SIZE) if total_bullets_left > 0 else 0
        _hud_cache["mag_label"] = hud_small.render(f"MAG {mag}/{MAG_SIZE}", True, BLACK).convert_alpha()
        _hud_cache["mags_count_label"] = hud_small.render(f"MAGS: {mags_left}", True, BLACK).convert_alpha()
    return _hud_cache


def load_progress():
    defaults = {"unlocked_level": 1, "selected_level": 1, "difficulty": "easy", "skin": "blue"}
    try:
        if not os.path.exists(SAVE_FILE_PATH):
            return defaults
        with open(SAVE_FILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return defaults
        ul = data.get("unlocked_level", 1)
        ul = max(1, min(5, ul)) if isinstance(ul, int) and not isinstance(ul, bool) else 1
        sl = data.get("selected_level", ul)
        sl = max(1, min(ul, sl)) if isinstance(sl, int) and not isinstance(sl, bool) else ul
        diff = data.get("difficulty", "easy")
        if diff not in ("easy", "hard"):
            diff = "easy"
        sk = data.get("skin", "blue")
        if sk not in ("blue", "pink"):
            sk = "blue"
        return {"unlocked_level": ul, "selected_level": sl, "difficulty": diff, "skin": sk}
    except Exception:
        return defaults


def save_progress(ul, sl, diff, sk):
    payload = {
        "unlocked_level": max(1, min(5, int(ul))),
        "selected_level": max(1, min(5, int(sl))),
        "difficulty": diff if diff in ("easy", "hard") else "easy",
        "skin": sk if sk in ("blue", "pink") else "blue",
    }
    try:
        with open(SAVE_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        pass


MODE_HOME = "home"
MODE_LEVELS = "levels"
MODE_SETTINGS = "settings"
MODE_PLAYING = "playing"

saved = load_progress()
game_mode = MODE_HOME
unlocked_level = saved["unlocked_level"]
selected_level = saved["selected_level"]
difficulty = saved["difficulty"]
skin = saved["skin"]
quick_menu_open = False
settings_return_mode = MODE_HOME


def get_difficulty_stats(diff):
    return {"enemy_hp": 3, "touch_dmg": 2} if diff == "hard" else {"enemy_hp": 2, "touch_dmg": 1}


def get_skin_color(skin_name):
    return PINK_SKIN if skin_name == "pink" else BLUE_SKIN


def get_player_sprite_frame(skin_name, dir_facing, is_shooting, is_walking, stride_toggle):
    pack = SKIN_SPRITES.get(skin_name)
    if not pack:
        return None
    if is_shooting and pack.get("shoot"):
        chosen = pack["shoot"]
    elif is_walking:
        chosen = pack.get("right" if stride_toggle else "left") or pack.get("idle")
    else:
        chosen = pack.get("idle")
    if not chosen:
        for k in ("idle", "right", "left", "shoot"):
            if pack.get(k):
                chosen = pack[k]
                break
    return chosen.get(dir_facing, chosen.get(1)) if chosen else None


def get_enemy_sprite_frame(enemy):
    if enemy["floating"]:
        chosen = SKY_ENEMY_SPRITES.get("idle")
        if not chosen:
            return None
        return chosen.get(1 if enemy["vx"] >= 0 else -1, chosen.get(1))
    dir_facing = enemy.get("facing", 1 if enemy["vx"] >= 0 else -1)
    is_shooting = enemy.get("shoot_pose_timer", 0.0) > 0.0
    is_walking = abs(enemy["vx"]) > 0.05
    stride_right = enemy.get("stride_right", True)
    if is_shooting and GROUND_ENEMY_SPRITES.get("shoot"):
        chosen = GROUND_ENEMY_SPRITES["shoot"]
    elif is_walking:
        chosen = GROUND_ENEMY_SPRITES.get("right" if stride_right else "left") or GROUND_ENEMY_SPRITES.get("idle")
    else:
        chosen = GROUND_ENEMY_SPRITES.get("idle")
    if not chosen:
        for k in ("idle", "right", "left", "shoot"):
            if GROUND_ENEMY_SPRITES.get(k):
                chosen = GROUND_ENEMY_SPRITES[k]
                break
    return chosen.get(dir_facing, chosen.get(1)) if chosen else None

def build_level(diff, level_id):
    plats = []
    enemy_list = []
    boost_pads = []
    pickup_list = []
    ehp = get_difficulty_stats(diff)["enemy_hp"]

    def add_plat(rect, is_ground):
        plats.append({"rect": rect, "is_ground": is_ground})

    if level_id == 1:
        enemy_counts = [2, 2, 3, 3, 4]
        speeds = [1.5, 1.65, 1.8, 1.9]
        for c in range(NUM_CHUNKS):
            cx = c * CHUNK_W
            if c == 0:
                add_plat(pygame.Rect(cx, ground_y, CHUNK_W - 55, 22), True)
            elif c == NUM_CHUNKS - 1:
                add_plat(pygame.Rect(cx + 55, ground_y, CHUNK_W - 55, 22), True)
            else:
                add_plat(pygame.Rect(cx + 55, ground_y, CHUNK_W - 110, 22), True)
            left_ledge_x = cx + max(SAFE_ZONE_RIGHT + 35, int(CHUNK_W * 0.30)) if c == 0 else cx + int(CHUNK_W * 0.16)
            add_plat(pygame.Rect(left_ledge_x, ground_y - 80, 175, 16), False)
            add_plat(pygame.Rect(cx + int(CHUNK_W * 0.52), ground_y - 145, 195, 16), False)
            add_plat(pygame.Rect(cx + int(CHUNK_W * 0.75), ground_y - 80, 165, 16), False)

    elif level_id == 2:
        enemy_counts = [2, 2, 2, 3, 3]
        speeds = [1.3, 1.45, 1.6, 1.7]
        for c in range(NUM_CHUNKS):
            cx = c * CHUNK_W
            if c == 0:
                base_deck = pygame.Rect(cx, ground_y, 330, 22)
                low_isl = pygame.Rect(cx + 385, ground_y - 80, 170, 16)
                high_isl = pygame.Rect(cx + 600, ground_y - 195, 185, 16)
                add_plat(base_deck, True)
                add_plat(low_isl, False)
                add_plat(high_isl, False)
                boost_pads.append(pygame.Rect(low_isl.x + 65, low_isl.y - 10, 40, 10))
            else:
                entry_isl = pygame.Rect(cx + 60, ground_y - 75, 175, 16)
                sky_isl = pygame.Rect(cx + 285, ground_y - 195, 185, 16)
                mid_isl = pygame.Rect(cx + 515, ground_y - 85, 160, 16)
                upper_exit = pygame.Rect(cx + 705, ground_y - 190, 120, 16)
                add_plat(entry_isl, False)
                add_plat(sky_isl, False)
                add_plat(mid_isl, False)
                add_plat(upper_exit, False)
                boost_pads.append(pygame.Rect(entry_isl.x + 65, entry_isl.y - 10, 40, 10))
                boost_pads.append(pygame.Rect(mid_isl.x + 60, mid_isl.y - 10, 40, 10))

    elif level_id == 3:
        enemy_counts = [2, 2, 2, 3, 3]
        speeds = [1.6, 1.75, 1.9, 2.0]
        for c in range(NUM_CHUNKS):
            cx = c * CHUNK_W
            if c == 0:
                add_plat(pygame.Rect(cx, ground_y, 390, 22), True)
            elif c == NUM_CHUNKS - 1:
                add_plat(pygame.Rect(cx + 85, ground_y, CHUNK_W - 85, 22), True)
            else:
                add_plat(pygame.Rect(cx + 85, ground_y, CHUNK_W - 170, 22), True)
            p1_x = cx + (310 if c == 0 else 155)
            add_plat(pygame.Rect(p1_x, ground_y - 90, 125, 16), False)
            add_plat(pygame.Rect(cx + 465, ground_y - 155, 130, 16), False)
            add_plat(pygame.Rect(cx + 635, ground_y - 85, 125, 16), False)

    elif level_id == 4:
        enemy_counts = [2, 2, 3, 3, 3]
        speeds = [1.45, 1.6, 1.75, 1.85]
        for c in range(NUM_CHUNKS):
            cx = c * CHUNK_W
            if c == 0:
                add_plat(pygame.Rect(cx, ground_y, CHUNK_W - 60, 22), True)
            elif c == NUM_CHUNKS - 1:
                add_plat(pygame.Rect(cx + 60, ground_y, CHUNK_W - 60, 22), True)
            else:
                add_plat(pygame.Rect(cx + 60, ground_y, CHUNK_W - 120, 22), True)
            step_x = cx + (270 if c == 0 else 110)
            add_plat(pygame.Rect(step_x, ground_y - 65, 160, 16), False)
            add_plat(pygame.Rect(step_x + 150, ground_y - 130, 165, 16), False)
            add_plat(pygame.Rect(step_x + 305, ground_y - 195, 175, 16), False)

    else:
        enemy_counts = [3, 3, 4, 4, 5]
        speeds = [1.75, 1.9, 2.05, 2.2]
        for c in range(NUM_CHUNKS):
            cx = c * CHUNK_W
            if c == 0:
                add_plat(pygame.Rect(cx, ground_y, CHUNK_W - 45, 22), True)
            elif c == NUM_CHUNKS - 1:
                add_plat(pygame.Rect(cx + 45, ground_y, CHUNK_W - 45, 22), True)
            else:
                add_plat(pygame.Rect(cx + 45, ground_y, CHUNK_W - 90, 22), True)
            l1_x = cx + (280 if c == 0 else 120)
            add_plat(pygame.Rect(l1_x, ground_y - 80, 165, 16), False)
            add_plat(pygame.Rect(cx + 410, ground_y - 150, 185, 16), False)
            add_plat(pygame.Rect(cx + 630, ground_y - 85, 160, 16), False)

    for c in range(NUM_CHUNKS):
        cx = c * CHUNK_W
        count = enemy_counts[c]
        raw_left = max(cx + 75, SAFE_ZONE_RIGHT) if c == 0 else cx + 75
        patrol_left = raw_left
        patrol_right = cx + CHUNK_W - 75
        chunk_plat_rects = [p["rect"] for p in plats if cx <= p["rect"].x < cx + CHUNK_W]

        for i in range(count):
            span = max(120, patrol_right - patrol_left - ENEMY_W)
            ex = max(patrol_left, min(patrol_right - ENEMY_W, patrol_left + 15 + int((span / max(1, count)) * i)))
            ey = ground_y - ENEMY_H
            if i % 2 == 1 and len(chunk_plat_rects) > 1:
                chosen_plat = chunk_plat_rects[min(len(chunk_plat_rects) - 1, 1 + (i % (len(chunk_plat_rects) - 1)))]
                ey = chosen_plat.top - ENEMY_H
                min_p = max(patrol_left, float(chosen_plat.left + 6))
                max_p = min(patrol_right - ENEMY_W, float(chosen_plat.right - ENEMY_W - 6))
            else:
                min_p = float(patrol_left)
                max_p = float(patrol_right - ENEMY_W)
            if max_p <= min_p:
                min_p = float(patrol_left)
                max_p = float(patrol_right - ENEMY_W)
            ex = max(int(min_p), min(int(max_p), ex))
            spd = speeds[(c + i) % len(speeds)]
            vx = spd if (i % 2 == 0) else -spd

            enemy_list.append({
                "x": float(ex), "y": float(ey),
                "rect": pygame.Rect(ex, ey, ENEMY_W, ENEMY_H),
                "vx": vx, "facing": 1 if vx >= 0 else -1,
                "walk_timer": 0.0, "stride_right": True,
                "shoot_cooldown": 35.0 + (i * 18.0), "shoot_pose_timer": 0.0,
                "floating": False, "zig_top": float(ey), "zig_bot": float(ey), "zig_vy": 0.0,
                "min_x": min_p, "max_x": max_p, "chunk": c,
                "hp": ehp, "max_hp": ehp, "hit_flash": 0.0, "alive": True,
            })

        float_min_x = float(max(patrol_left + 40, cx + 290)) if c == 0 else float(cx + 180)
        float_max_x = float(min(patrol_right - 40, cx + CHUNK_W - 140))
        if float_max_x <= float_min_x + 50:
            float_min_x = float(patrol_left)
            float_max_x = float(max(patrol_left + 80, patrol_right - ENEMY_W))
        fx = int((float_min_x + float_max_x) * 0.5)
        zig_top_y = float(ground_y - 135)
        zig_bot_y = float(ground_y - 52)
        fy = int((zig_top_y + zig_bot_y) * 0.5)
        f_spd = speeds[c % len(speeds)] * 0.95
        zig_dir = 1.0 if (c % 2 == 0) else -1.0

        enemy_list.append({
            "x": float(fx), "y": float(fy),
            "rect": pygame.Rect(fx, fy, ENEMY_W, ENEMY_H),
            "vx": f_spd if (c % 2 == 0) else -f_spd, "facing": 1 if (c % 2 == 0) else -1,
            "walk_timer": 0.0, "stride_right": True,
            "shoot_cooldown": 9999.0, "shoot_pose_timer": 0.0,
            "floating": True, "zig_top": zig_top_y, "zig_bot": zig_bot_y, "zig_vy": 1.35 * zig_dir,
            "min_x": float_min_x, "max_x": float_max_x, "chunk": c,
            "hp": ehp, "max_hp": ehp, "hit_flash": 0.0, "alive": True,
        })

        elevated_plats = [p for p in chunk_plat_rects if p.bottom < ground_y - 10]
        if elevated_plats:
            target_p = elevated_plats[(c + 1) % len(elevated_plats)]
            pickup_list.append({
                "rect": pygame.Rect(target_p.centerx - 11, target_p.top - 24, 22, 22),
                "ammo": PICKUP_AMMO, "collected": False,
            })

    goal_info = (float(LEVEL_W - 85), float(ground_y - 36), 18)
    kills_needed = max(1, math.ceil(len(enemy_list) * 0.60))
    total_bullets = len(enemy_list) * ehp + EXTRA_BULLETS
    initial_mag = min(MAG_SIZE, total_bullets)
    initial_reserve = max(0, total_bullets - initial_mag)
    return plats, enemy_list, boost_pads, pickup_list, initial_mag, initial_reserve, goal_info, kills_needed


def make_game_state(diff, level_id):
    plats, enemy_list, boosts, pickups, init_mag, init_reserve, goal_info, kills_req = build_level(diff, level_id)
    return {
        "player": pygame.Rect(int(RESPAWN_X), int(RESPAWN_Y), PLAYER_W, PLAYER_H),
        "px": RESPAWN_X, "py": RESPAWN_Y, "vel_y": 0.0, "on_ground": False, "facing": 1,
        "shoot_cooldown": 0.0, "boost_cooldown": 0.0, "walk_anim_timer": 0.0, "stride_right": True,
        "score": 0, "kills_count": 0, "camera_x": 0.0,
        "hp": MAX_HP, "lives": START_LIVES, "invuln_timer": 0.0,
        "mag_ammo": init_mag, "reserve_ammo": init_reserve,
        "platforms": plats, "enemies": enemy_list, "boost_pads": boosts, "pickups": pickups,
        "bullets": [], "enemy_bullets": [],
        "goal_circle": goal_info, "kills_required": kills_req,
        "level_complete": False, "game_over": False,
    }


state = make_game_state(difficulty, selected_level)

tri_w, tri_h, tri_gap = 62, 68, 54
tri_y = GAME_H - 134
btn_left = pygame.Rect(36, tri_y, tri_w, tri_h)
btn_right = pygame.Rect(36 + tri_w + tri_gap, tri_y, tri_w, tri_h)

JUMP_CENTER = (GAME_W - 188, GAME_H - 92)
JUMP_RADIUS = 38
FIRE_CENTER = (GAME_W - 88, GAME_H - 168)
FIRE_RADIUS = 44

btn_top_menu = pygame.Rect(GAME_W // 2 - 47, 10, 94, 34)
qm_w, qm_h, qm_gap, qm_start_y = 220, 44, 12, 112
btn_qm_resume = pygame.Rect(GAME_W // 2 - qm_w // 2, qm_start_y, qm_w, qm_h)
btn_qm_settings = pygame.Rect(GAME_W // 2 - qm_w // 2, qm_start_y + (qm_h + qm_gap), qm_w, qm_h)
btn_qm_levels = pygame.Rect(GAME_W // 2 - qm_w // 2, qm_start_y + 2 * (qm_h + qm_gap), qm_w, qm_h)
btn_qm_main = pygame.Rect(GAME_W // 2 - qm_w // 2, qm_start_y + 3 * (qm_h + qm_gap), qm_w, qm_h)

end_btn_w, end_btn_h, end_gap = 180, 54, 28
end_btn_y = GAME_H - 86
btn_end_left = pygame.Rect(GAME_W // 2 - end_btn_w - end_gap // 2, end_btn_y, end_btn_w, end_btn_h)
btn_end_right = pygame.Rect(GAME_W // 2 + end_gap // 2, end_btn_y, end_btn_w, end_btn_h)

home_btn_w, home_btn_h = 240, 50
btn_new_game = pygame.Rect(GAME_W // 2 - home_btn_w // 2, 168, home_btn_w, home_btn_h)
btn_continue_game = pygame.Rect(GAME_W // 2 - home_btn_w // 2, 228, home_btn_w, home_btn_h)
btn_settings = pygame.Rect(GAME_W // 2 - home_btn_w // 2, 288, home_btn_w, home_btn_h)

level_boxes = []
box_w, box_h = 235, 64
col_xs = [GAME_W // 2 - box_w - 18, GAME_W // 2 + 18]
row_ys = [125, 205, 285]
for idx in range(5):
    bx = GAME_W // 2 - box_w // 2 if idx == 4 else col_xs[idx % 2]
    level_boxes.append(pygame.Rect(bx, row_ys[idx // 2], box_w, box_h))
btn_levels_back = pygame.Rect(GAME_W // 2 - 90, 375, 180, 48)

opt_btn_w, opt_btn_h = 175, 46
btn_diff_easy = pygame.Rect(GAME_W // 2 - opt_btn_w - 14, 155, opt_btn_w, opt_btn_h)
btn_diff_hard = pygame.Rect(GAME_W // 2 + 14, 155, opt_btn_w, opt_btn_h)
btn_skin_blue = pygame.Rect(GAME_W // 2 - opt_btn_w - 14, 265, opt_btn_w, opt_btn_h)
btn_skin_pink = pygame.Rect(GAME_W // 2 + 14, 265, opt_btn_w, opt_btn_h)
btn_back_home = pygame.Rect(GAME_W // 2 - 90, 355, 180, 48)


def screen_to_game(sx, sy):
    if DRAW_W <= 0 or DRAW_H <= 0:
        return None
    nx = (sx - OFFSET_X) / DRAW_W
    ny = (sy - OFFSET_Y) / DRAW_H
    if not (0.0 <= nx <= 1.0 and 0.0 <= ny <= 1.0):
        return None
    return (ny * GAME_W, (1.0 - nx) * GAME_H)


def point_in_circle(pt, center, radius):
    dx = pt[0] - center[0]
    dy = pt[1] - center[1]
    return (dx * dx + dy * dy) <= (radius * radius)


def is_in_safe_zone(rect):
    return (rect.right > SAFE_ZONE_LEFT) and (rect.left < SAFE_ZONE_RIGHT)


def circle_rect_collide(cx, cy, radius, rect):
    closest_x = max(float(rect.left), min(cx, float(rect.right)))
    closest_y = max(float(rect.top), min(cy, float(rect.bottom)))
    dx = cx - closest_x
    dy = cy - closest_y
    return (dx * dx + dy * dy) <= (radius * radius)


def add_ammo_pickup(amount):
    space = max(0, MAG_SIZE - state["mag_ammo"])
    to_mag = min(space, amount)
    state["mag_ammo"] += to_mag
    state["reserve_ammo"] += amount - to_mag


def spawn_bullet():
    if state["mag_ammo"] <= 0:
        return
    p_rect = state["player"]
    f_dir = state["facing"]
    gun_x = float(p_rect.right if f_dir == 1 else p_rect.left)
    state["bullets"].append({
        "x": gun_x,
        "y": float(p_rect.centery),
        "vx": 15.5 * f_dir,
        "radius": PLAYER_BULLET_RADIUS,
        "chunk": min(NUM_CHUNKS - 1, max(0, int(gun_x // CHUNK_W))),
    })
    state["mag_ammo"] -= 1
    if state["mag_ammo"] == 0 and state["reserve_ammo"] > 0:
        load_count = min(MAG_SIZE, state["reserve_ammo"])
        state["mag_ammo"] = load_count
        state["reserve_ammo"] -= load_count


def spawn_ground_enemy_bullet(enemy):
    er = enemy["rect"]
    dir_sign = 1 if enemy["facing"] >= 0 else -1
    bx = float(er.right + 2 if dir_sign == 1 else er.left - 2)
    state["enemy_bullets"].append({
        "x": bx,
        "y": float(er.centery - 2),
        "vx": 7.2 * dir_sign,
        "radius": ENEMY_BULLET_RADIUS,
        "chunk": enemy["chunk"],
        "damage": ENEMY_BULLET_DMG,
    })


def lose_life_and_respawn():
    new_lives = state["lives"] - 1
    state["bullets"].clear()
    state["enemy_bullets"].clear()
    if new_lives <= 0:
        state["lives"] = 0
        state["hp"] = 0.0
        state["vel_y"] = 0.0
        state["game_over"] = True
        return
    state["lives"] = new_lives
    state["hp"] = MAX_HP
    state["px"] = RESPAWN_X
    state["py"] = RESPAWN_Y
    state["player"] = pygame.Rect(int(RESPAWN_X), int(RESPAWN_Y), PLAYER_W, PLAYER_H)
    state["vel_y"] = 0.0
    state["on_ground"] = False
    state["invuln_timer"] = 50.0
    state["camera_x"] = 0.0


def start_level(level_id):
    global selected_level, game_mode, quick_menu_open, state
    quick_menu_open = False
    selected_level = max(1, min(unlocked_level, level_id))
    save_progress(unlocked_level, selected_level, difficulty, skin)
    state = make_game_state(difficulty, selected_level)
    game_mode = MODE_PLAYING


def start_new_game():
    global unlocked_level, selected_level
    unlocked_level, selected_level = 1, 1
    save_progress(unlocked_level, selected_level, difficulty, skin)
    start_level(1)


def continue_saved_game():
    start_level(max(1, min(unlocked_level, selected_level)))


def return_to_main_menu():
    global game_mode, quick_menu_open
    quick_menu_open = False
    state["level_complete"] = False
    state["game_over"] = False
    game_mode = MODE_HOME


def handle_end_screen_tap(mapped):
    if mapped is None:
        return False
    if state["game_over"]:
        if btn_end_left.collidepoint(mapped):
            start_level(selected_level)
            return True
        if btn_end_right.collidepoint(mapped):
            return_to_main_menu()
            return True
    elif state["level_complete"]:
        if btn_end_left.collidepoint(mapped):
            start_level(selected_level)
            return True
        if btn_end_right.collidepoint(mapped):
            start_level(selected_level + 1) if selected_level < 5 else return_to_main_menu()
            return True
    return False


def handle_quick_menu_tap(mapped):
    global quick_menu_open, game_mode, settings_return_mode
    if mapped is None:
        return False
    if btn_qm_resume.collidepoint(mapped):
        quick_menu_open = False
        return True
    if btn_qm_settings.collidepoint(mapped):
        quick_menu_open = False
        settings_return_mode = MODE_PLAYING
        game_mode = MODE_SETTINGS
        return True
    if btn_qm_levels.collidepoint(mapped):
        quick_menu_open = False
        state["level_complete"] = False
        state["game_over"] = False
        game_mode = MODE_LEVELS
        return True
    if btn_qm_main.collidepoint(mapped):
        return_to_main_menu()
        return True
    return False


def handle_ui_tap(mapped):
    global game_mode, difficulty, skin, settings_return_mode
    if mapped is None:
        return False
    if game_mode == MODE_HOME:
        if btn_new_game.collidepoint(mapped):
            start_new_game()
            return True
        if btn_continue_game.collidepoint(mapped):
            continue_saved_game()
            return True
        if btn_settings.collidepoint(mapped):
            settings_return_mode = MODE_HOME
            game_mode = MODE_SETTINGS
            return True
    elif game_mode == MODE_LEVELS:
        for idx, box in enumerate(level_boxes):
            if box.collidepoint(mapped) and (idx + 1) <= unlocked_level:
                start_level(idx + 1)
                return True
        if btn_levels_back.collidepoint(mapped):
            game_mode = MODE_HOME
            return True
    elif game_mode == MODE_SETTINGS:
        for btn, d_val in [(btn_diff_easy, "easy"), (btn_diff_hard, "hard")]:
            if btn.collidepoint(mapped):
                difficulty = d_val
                save_progress(unlocked_level, selected_level, difficulty, skin)
                return True
        for btn, s_val in [(btn_skin_blue, "blue"), (btn_skin_pink, "pink")]:
            if btn.collidepoint(mapped):
                skin = s_val
                save_progress(unlocked_level, selected_level, difficulty, skin)
                return True
        if btn_back_home.collidepoint(mapped):
            game_mode = settings_return_mode
            return True
    return False


def draw_styled_button(target_surf, rect, label, active=False, accent_color=None, disabled=False, custom_font=None):
    use_font = custom_font if custom_font else btn_font
    if disabled:
        fill_col, text_col = LOCK_BG, LOCK_TXT
    else:
        fill_col = BTN_ACTIVE if active else (accent_color if accent_color else BTN_IDLE)
        text_col = WHITE if (active or accent_color) else BLACK
    pygame.draw.rect(target_surf, fill_col, rect, border_radius=12)
    pygame.draw.rect(target_surf, BLACK, rect, width=2, border_radius=12)
    txt = use_font.render(label, True, text_col)
    target_surf.blit(txt, txt.get_rect(center=rect.center))

active_fingers = {}
mouse_down = False
jump_queued = False

while True:
    clock.tick(60)
    dt = 1.0

    for k in ("shoot_cooldown", "boost_cooldown", "invuln_timer"):
        if state[k] > 0:
            state[k] = max(0.0, state[k] - dt)

    ended_state = (game_mode == MODE_PLAYING) and (state["level_complete"] or state["game_over"])
    in_quick_menu = (game_mode == MODE_PLAYING) and (not ended_state) and quick_menu_open

    def dispatch_tap(pt):
        global quick_menu_open, jump_queued, mouse_down
        if game_mode in (MODE_HOME, MODE_LEVELS, MODE_SETTINGS):
            if handle_ui_tap(pt):
                active_fingers.clear()
                mouse_down = False
        elif ended_state:
            if handle_end_screen_tap(pt):
                active_fingers.clear()
                mouse_down = False
        elif in_quick_menu:
            if handle_quick_menu_tap(pt):
                active_fingers.clear()
                mouse_down = False
        else:
            if btn_top_menu.collidepoint(pt):
                quick_menu_open = True
                active_fingers.clear()
                mouse_down = False
            elif point_in_circle(pt, JUMP_CENTER, JUMP_RADIUS):
                jump_queued = True

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == pygame.FINGERDOWN:
            mapped = screen_to_game(event.x * SCR_W, event.y * SCR_H)
            if mapped is not None:
                active_fingers[event.finger_id] = mapped
                dispatch_tap(mapped)
        elif event.type == pygame.FINGERMOTION:
            if event.finger_id in active_fingers:
                mapped = screen_to_game(event.x * SCR_W, event.y * SCR_H)
                if mapped is not None:
                    active_fingers[event.finger_id] = mapped
                else:
                    active_fingers.pop(event.finger_id, None)
        elif event.type == pygame.FINGERUP:
            active_fingers.pop(event.finger_id, None)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_down = True
            mapped = screen_to_game(*event.pos)
            if mapped is not None:
                dispatch_tap(mapped)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            mouse_down = False

    pointers = list(active_fingers.values())
    if mouse_down:
        mapped_mouse = screen_to_game(*pygame.mouse.get_pos())
        if mapped_mouse is not None:
            pointers.append(mapped_mouse)

    can_play = (game_mode == MODE_PLAYING) and (not ended_state) and (not quick_menu_open)
    in_safe = can_play and is_in_safe_zone(state["player"])
    move_left = can_play and any(btn_left.collidepoint(p) for p in pointers)
    move_right = can_play and any(btn_right.collidepoint(p) for p in pointers)
    jump_held = can_play and any(point_in_circle(p, JUMP_CENTER, JUMP_RADIUS) for p in pointers)
    holding_shoot = can_play and (not in_safe) and any(point_in_circle(p, FIRE_CENTER, FIRE_RADIUS) for p in pointers)

    if can_play:
        touch_damage = get_difficulty_stats(difficulty)["touch_dmg"]
        p_rect = state["player"]

        vel_x = 0.0
        if move_left:
            vel_x -= PLAYER_SPEED
            state["facing"] = -1
        if move_right:
            vel_x += PLAYER_SPEED
            state["facing"] = 1

        state["px"] = max(0.0, min(float(LEVEL_W - p_rect.width), state["px"] + vel_x * dt))
        p_rect.x = int(state["px"])

        if jump_queued and state["on_ground"]:
            state["vel_y"] = JUMP_FORCE
            state["on_ground"] = False
        jump_queued = False

        prev_bottom = p_rect.bottom
        state["vel_y"] = min(22.0, state["vel_y"] + GRAVITY * dt)
        state["py"] += state["vel_y"] * dt
        p_rect.y = int(state["py"])
        state["on_ground"] = False

        for plat in state["platforms"]:
            prect = plat["rect"]
            if state["vel_y"] >= 0 and p_rect.colliderect(prect) and prev_bottom <= prect.top + 16:
                p_rect.bottom = prect.top
                state["py"] = float(p_rect.y)
                state["vel_y"] = 0.0
                state["on_ground"] = True

        # Show each foot stride sprite for 120 frames before alternating
        if state["on_ground"] and abs(vel_x) > 0.05:
            state["walk_anim_timer"] += dt
            if state["walk_anim_timer"] >= 120.0:
                state["walk_anim_timer"] = 0.0
                state["stride_right"] = not state["stride_right"]
        else:
            state["walk_anim_timer"] = 0.0
            state["stride_right"] = True

        if state["boost_cooldown"] <= 0:
            for pad in state["boost_pads"]:
                if p_rect.colliderect(pad):
                    state["vel_y"] = BOOST_JUMP_FORCE
                    state["on_ground"] = False
                    state["boost_cooldown"] = 16.0
                    break

        for item in state["pickups"]:
            if not item["collected"] and p_rect.colliderect(item["rect"]):
                item["collected"] = True
                add_ammo_pickup(item["ammo"])

        if p_rect.top > ground_y + 24:
            lose_life_and_respawn()

        if not state["game_over"]:
            target_cam = max(0.0, min(float(LEVEL_W - GAME_W), state["px"] - GAME_W * 0.35))
            state["camera_x"] += (target_cam - state["camera_x"]) * min(1.0, 0.14 * dt)

        if not state["game_over"] and holding_shoot and state["shoot_cooldown"] <= 0 and state["mag_ammo"] > 0:
            spawn_bullet()
            state["shoot_cooldown"] = 10.0

        remaining_bullets = []
        for b in state["bullets"]:
            b["x"] += b["vx"] * dt
            b_chunk = b["chunk"]
            if b["x"] - b["radius"] < b_chunk * CHUNK_W or b["x"] + b["radius"] > (b_chunk + 1) * CHUNK_W:
                continue
            if state["camera_x"] - 40 <= b["x"] <= state["camera_x"] + GAME_W + 40:
                hit = False
                b_rect = pygame.Rect(int(b["x"] - b["radius"]), int(b["y"] - b["radius"]), b["radius"] * 2, b["radius"] * 2)
                for enemy in state["enemies"]:
                    if enemy["alive"] and enemy["chunk"] == b_chunk and b_rect.colliderect(enemy["rect"]):
                        enemy["hp"] -= 1
                        enemy["hit_flash"] = 6.0
                        hit = True
                        if enemy["hp"] <= 0:
                            enemy["alive"] = False
                            state["kills_count"] += 1
                            state["score"] += 1
                        break
                if not hit:
                    remaining_bullets.append(b)
        state["bullets"] = remaining_bullets

        player_chunk = min(NUM_CHUNKS - 1, max(0, int(p_rect.centerx // CHUNK_W)))
        if not state["game_over"]:
            for enemy in state["enemies"]:
                if not enemy["alive"]:
                    continue
                for timer_k in ("hit_flash", "shoot_cooldown", "shoot_pose_timer"):
                    if enemy[timer_k] > 0:
                        enemy[timer_k] = max(0.0, enemy[timer_k] - dt)

                er = enemy["rect"]
                enemy["x"] += enemy["vx"] * dt
                if enemy["x"] <= enemy["min_x"]:
                    enemy["x"], enemy["vx"] = enemy["min_x"], abs(enemy["vx"])
                elif enemy["x"] >= enemy["max_x"]:
                    enemy["x"], enemy["vx"] = enemy["max_x"], -abs(enemy["vx"])
                er.x = int(enemy["x"])

                if enemy["floating"]:
                    enemy["y"] += enemy["zig_vy"] * dt
                    if enemy["y"] >= enemy["zig_bot"]:
                        enemy["y"], enemy["zig_vy"] = enemy["zig_bot"], -abs(enemy["zig_vy"])
                    elif enemy["y"] <= enemy["zig_top"]:
                        enemy["y"], enemy["zig_vy"] = enemy["zig_top"], abs(enemy["zig_vy"])
                    er.y = int(enemy["y"])
                else:
                    enemy["facing"] = 1 if enemy["vx"] >= 0 else -1
                    if abs(enemy["vx"]) > 0.05:
                        enemy["walk_timer"] += dt
                        if enemy["walk_timer"] >= 9.0:
                            enemy["walk_timer"] = 0.0
                            enemy["stride_right"] = not enemy["stride_right"]

                    if (not in_safe) and (enemy["chunk"] == player_chunk):
                        dx_p = p_rect.centerx - er.centerx
                        dy_p = abs(p_rect.centery - er.centery)
                        in_front = (enemy["facing"] == 1 and dx_p > 12) or (enemy["facing"] == -1 and dx_p < -12)
                        if in_front and abs(dx_p) <= 440 and dy_p <= 70 and enemy["shoot_cooldown"] <= 0.0:
                            spawn_ground_enemy_bullet(enemy)
                            enemy["shoot_cooldown"] = 68.0
                            enemy["shoot_pose_timer"] = 12.0

                if state["invuln_timer"] <= 0 and p_rect.colliderect(er):
                    state["hp"] -= touch_damage
                    state["invuln_timer"] = 36.0
                    state["vel_y"] = -7.0
                    if state["hp"] <= 0.0:
                        lose_life_and_respawn()
                        break

        if not state["game_over"]:
            kept_eb = []
            for eb in state["enemy_bullets"]:
                eb["x"] += eb["vx"] * dt
                eb_chunk = eb["chunk"]
                if eb["x"] - eb["radius"] < eb_chunk * CHUNK_W or eb["x"] + eb["radius"] > (eb_chunk + 1) * CHUNK_W:
                    continue
                eb_rect = pygame.Rect(int(eb["x"] - eb["radius"]), int(eb["y"] - eb["radius"]), eb["radius"] * 2, eb["radius"] * 2)
                if state["invuln_timer"] <= 0 and (not in_safe) and eb_rect.colliderect(p_rect):
                    state["hp"] = max(0.0, state["hp"] - eb["damage"])
                    state["invuln_timer"] = 24.0
                    if state["hp"] <= 0.0:
                        lose_life_and_respawn()
                        break
                    continue
                if state["camera_x"] - 50 <= eb["x"] <= state["camera_x"] + GAME_W + 50:
                    kept_eb.append(eb)
            state["enemy_bullets"] = kept_eb

        if not state["game_over"]:
            goal_unlocked = state["kills_count"] >= state["kills_required"]
            gx, gy, gr = state["goal_circle"]
            if goal_unlocked and circle_rect_collide(gx, gy, gr, p_rect):
                state["level_complete"] = True
                if selected_level < 5 and unlocked_level < selected_level + 1:
                    unlocked_level = selected_level + 1
                save_progress(unlocked_level, selected_level, difficulty, skin)


    def draw_tiled_platform(target_surf, draw_rect, cached_tile, fallback_col):
        if cached_tile is None:
            pygame.draw.rect(target_surf, fallback_col, draw_rect)
            return
        step_w = max(1, cached_tile.get_width())
        clip_prev = target_surf.get_clip()
        target_surf.set_clip(draw_rect.clip(pygame.Rect(0, 0, GAME_W, PLAY_VIEW_H)))
        x_cursor = draw_rect.left
        while x_cursor < draw_rect.right:
            target_surf.blit(cached_tile, (x_cursor, draw_rect.top))
            x_cursor += step_w
        target_surf.set_clip(clip_prev)

    def draw_triangle_btn(target_surf, rect, direction, active, disabled):
        col = CTRL_DARK_DISABLED if disabled else (CTRL_DARK_ACTIVE if active else CTRL_DARK)
        if direction == -1:
            pts = [(rect.right, rect.top), (rect.right, rect.bottom), (rect.left, rect.centery)]
        else:
            pts = [(rect.left, rect.top), (rect.left, rect.bottom), (rect.right, rect.centery)]
        pygame.draw.polygon(target_surf, col, pts)

    def draw_circle_btn(target_surf, center, radius, cached_txt, active, disabled):
        col = CTRL_DARK_DISABLED if disabled else (CTRL_DARK_ACTIVE if active else CTRL_DARK)
        pygame.draw.circle(target_surf, col, center, radius)
        target_surf.blit(cached_txt, cached_txt.get_rect(center=center))

    canvas.fill(WHITE)

    if game_mode == MODE_HOME:
        title_surf = title_font.render("FIREO", True, BLACK)
        canvas.blit(title_surf, title_surf.get_rect(center=(GAME_W // 2, 95)))
        info_surf = font.render(
            f"Saved Lvl: {selected_level}/5 (Max {unlocked_level})  |  {difficulty.upper()}  |  Skin: {skin.upper()}",
            True, (95, 95, 95),
        )
        canvas.blit(info_surf, info_surf.get_rect(center=(GAME_W // 2, 140)))
        draw_styled_button(canvas, btn_new_game, "NEW GAME", active=any(btn_new_game.collidepoint(p) for p in pointers))
        draw_styled_button(
            canvas, btn_continue_game, f"CONTINUE GAME (LVL {selected_level})",
            active=any(btn_continue_game.collidepoint(p) for p in pointers), accent_color=(55, 130, 210),
        )
        draw_styled_button(canvas, btn_settings, "SETTINGS", active=any(btn_settings.collidepoint(p) for p in pointers))

    elif game_mode == MODE_LEVELS:
        heading_surf = big_font.render("SELECT LEVEL", True, BLACK)
        canvas.blit(heading_surf, heading_surf.get_rect(center=(GAME_W // 2, 62)))
        for idx, box in enumerate(level_boxes):
            lvl_num = idx + 1
            is_locked = lvl_num > unlocked_level
            label = f"{LEVEL_NAMES[idx]} [LOCKED]" if is_locked else LEVEL_NAMES[idx]
            accent = (55, 130, 210) if lvl_num == selected_level and not is_locked else None
            draw_styled_button(
                canvas, box, label,
                active=(not is_locked) and any(box.collidepoint(p) for p in pointers),
                accent_color=accent, disabled=is_locked, custom_font=lvl_font,
            )
        draw_styled_button(canvas, btn_levels_back, "BACK", active=any(btn_levels_back.collidepoint(p) for p in pointers))

    elif game_mode == MODE_SETTINGS:
        heading_surf = big_font.render("SETTINGS", True, BLACK)
        canvas.blit(heading_surf, heading_surf.get_rect(center=(GAME_W // 2, 62)))
        diff_label = sub_font.render("1. DIFFICULTY", True, BLACK)
        canvas.blit(diff_label, diff_label.get_rect(center=(GAME_W // 2, 125)))
        draw_styled_button(
            canvas, btn_diff_easy, "EASY (2 HIT / 1 HP)",
            active=any(btn_diff_easy.collidepoint(p) for p in pointers),
            accent_color=(45, 155, 75) if difficulty == "easy" else None,
        )
        draw_styled_button(
            canvas, btn_diff_hard, "HARD (3 HIT / 2 HP)",
            active=any(btn_diff_hard.collidepoint(p) for p in pointers),
            accent_color=(205, 55, 55) if difficulty == "hard" else None,
        )
        skin_label = sub_font.render("2. SKINS", True, BLACK)
        canvas.blit(skin_label, skin_label.get_rect(center=(GAME_W // 2, 235)))
        draw_styled_button(
            canvas, btn_skin_blue, "BLUE",
            active=any(btn_skin_blue.collidepoint(p) for p in pointers),
            accent_color=BLUE_SKIN if skin == "blue" else None,
        )
        draw_styled_button(
            canvas, btn_skin_pink, "PINK",
            active=any(btn_skin_pink.collidepoint(p) for p in pointers),
            accent_color=PINK_SKIN if skin == "pink" else None,
        )
        back_label = "BACK TO GAME" if settings_return_mode == MODE_PLAYING else "BACK"
        draw_styled_button(canvas, btn_back_home, back_label, active=any(btn_back_home.collidepoint(p) for p in pointers))

    else:
        cam_int = int(state["camera_x"])
        cull_margin = 100
        player_color = get_skin_color(skin)
        p_rect = state["player"]
        now_in_safe = is_in_safe_zone(p_rect)
        goal_unlocked = state["kills_count"] >= state["kills_required"]

        if CHUNK_BG_SPRITE is not None:
            for c in range(NUM_CHUNKS):
                chunk_screen_x = c * CHUNK_W - cam_int
                if chunk_screen_x + CHUNK_W > 0 and chunk_screen_x < GAME_W:
                    canvas.blit(CHUNK_BG_SPRITE, (chunk_screen_x, 0))

        safe_draw_x = SAFE_ZONE_LEFT - cam_int
        safe_draw_w = SAFE_ZONE_RIGHT - SAFE_ZONE_LEFT
        if safe_draw_x + safe_draw_w > 0 and safe_draw_x < GAME_W:
            pygame.draw.rect(canvas, SAFE_TINT, (safe_draw_x, 52, safe_draw_w, ground_y - 52))
            pygame.draw.line(canvas, (150, 185, 150), (safe_draw_x + safe_draw_w, 52), (safe_draw_x + safe_draw_w, ground_y), 2)
            canvas.blit(SAFE_LBL_TXT, (safe_draw_x + 8, 58))

        for c in range(1, NUM_CHUNKS):
            div_x = c * CHUNK_W - cam_int
            if -50 <= div_x <= GAME_W + 50:
                pygame.draw.line(canvas, (215, 215, 215), (div_x, 0), (div_x, ground_y), 2)

        for plat in state["platforms"]:
            prect = plat["rect"]
            if prect.right < cam_int - cull_margin or prect.left > cam_int + GAME_W + cull_margin:
                continue
            draw_p = prect.move(-cam_int, 0)
            draw_tiled_platform(canvas, draw_p, GROUND_TILE_CACHED if plat["is_ground"] else FLOATING_TILE_CACHED, BLACK)

        for pad in state["boost_pads"]:
            if pad.right < cam_int - cull_margin or pad.left > cam_int + GAME_W + cull_margin:
                continue
            draw_pad = pad.move(-cam_int, 0)
            pygame.draw.rect(canvas, BOOST_COLOR, draw_pad, border_radius=4)
            pygame.draw.rect(canvas, BLACK, draw_pad, width=1, border_radius=4)

        for item in state["pickups"]:
            if item["collected"]:
                continue
            pr = item["rect"]
            if pr.right < cam_int - cull_margin or pr.left > cam_int + GAME_W + cull_margin:
                continue
            draw_pr = pr.move(-cam_int, 0)
            pygame.draw.rect(canvas, AMBER, draw_pr, border_radius=5)
            pygame.draw.rect(canvas, BLACK, draw_pr, width=2, border_radius=5)
            canvas.blit(PICKUP_A_TXT, PICKUP_A_TXT.get_rect(center=draw_pr.center))

        gx, gy, gr = state["goal_circle"]
        draw_gx, draw_gy = int(gx) - cam_int, int(gy)
        if -40 <= draw_gx <= GAME_W + 40:
            pygame.draw.circle(canvas, GOLD if goal_unlocked else GOLD_LOCKED, (draw_gx, draw_gy), gr)
            pygame.draw.circle(canvas, BLACK, (draw_gx, draw_gy), gr, 2)
            req_txt = hud_small.render(
                f"{state['kills_count']}/{state['kills_required']}",
                True, BLACK if goal_unlocked else (110, 105, 80),
            )
            canvas.blit(req_txt, req_txt.get_rect(center=(draw_gx, draw_gy - gr - 12)))

        for enemy in state["enemies"]:
            if not enemy["alive"]:
                continue
            er = enemy["rect"]
            if er.right + 40 < cam_int - cull_margin or er.left - 40 > cam_int + GAME_W + cull_margin:
                continue
            draw_er = er.move(-cam_int, 0)
            esprite = get_enemy_sprite_frame(enemy)
            if esprite is not None:
                canvas.blit(esprite, draw_er.topleft)
                if enemy["hit_flash"] > 0:
                    canvas.blit(ENEMY_FLASH_OVERLAY, draw_er.topleft)
            else:
                pygame.draw.rect(canvas, RED if enemy["hit_flash"] > 0 else BLACK, draw_er)

        draw_player = p_rect.move(-cam_int, 0)
        inv_t = state["invuln_timer"]
        if (inv_t <= 0) or (int(inv_t) % 6 < 3):
            sprite_frame = get_player_sprite_frame(
                skin, state["facing"],
                holding_shoot or (state["shoot_cooldown"] > 4.0),
                state["on_ground"] and (move_left or move_right),
                state["stride_right"],
            )
            if sprite_frame is not None:
                canvas.blit(sprite_frame, draw_player.topleft)
            else:
                pygame.draw.rect(canvas, player_color, draw_player)

        for b in state["bullets"]:
            bx, by = int(b["x"]) - cam_int, int(b["y"])
            if -20 <= bx <= GAME_W + 20:
                pygame.draw.circle(canvas, YELLOW, (bx, by), b["radius"])

        for eb in state["enemy_bullets"]:
            ebx, eby = int(eb["x"]) - cam_int, int(eb["y"])
            if -20 <= ebx <= GAME_W + 20:
                pygame.draw.circle(canvas, RED, (ebx, eby), eb["radius"])

        if state["game_over"] or state["level_complete"]:
            overlay_y = (GAME_H - 96) // 2
            if state["level_complete"]:
                title_surf = big_font.render("LEVEL COMPLETE", True, BLACK)
                next_msg = "Next Level Unlocked!" if selected_level < 5 else "All 5 Levels Mastered!"
                sub_surf = sub_font.render(f"{next_msg} Score: {state['score']}", True, BLACK)
            else:
                title_surf = big_font.render("GAME OVER", True, BLACK)
                sub_surf = sub_font.render(f"Out of Lives! Score: {state['score']}", True, BLACK)
            canvas.blit(title_surf, title_surf.get_rect(center=(GAME_W // 2, overlay_y)))
            canvas.blit(sub_surf, sub_surf.get_rect(center=(GAME_W // 2, overlay_y + 46)))

            draw_styled_button(canvas, btn_end_left, "RESTART", active=any(btn_end_left.collidepoint(p) for p in pointers))
            right_label = "NEXT LEVEL" if (state["level_complete"] and selected_level < 5) else "MAIN MENU"
            draw_styled_button(canvas, btn_end_right, right_label, active=any(btn_end_right.collidepoint(p) for p in pointers))
        else:
            fire_disabled = now_in_safe or (state["mag_ammo"] <= 0) or quick_menu_open
            draw_triangle_btn(canvas, btn_left, -1, move_left, quick_menu_open)
            draw_triangle_btn(canvas, btn_right, 1, move_right, quick_menu_open)
            draw_circle_btn(canvas, JUMP_CENTER, JUMP_RADIUS, CTRL_JUMP_TXT, jump_held, quick_menu_open)
            draw_circle_btn(canvas, FIRE_CENTER, FIRE_RADIUS, CTRL_FIRE_TXT, holding_shoot, fire_disabled)

        if quick_menu_open and not ended_state:
            canvas.blit(DIM_OVERLAY, (0, 0))
            qm_title = sub_font.render("GAME MENU", True, BLACK)
            canvas.blit(qm_title, qm_title.get_rect(center=(GAME_W // 2, 76)))
            for rect, lbl in [
                (btn_qm_resume, "RESUME"), (btn_qm_settings, "SETTINGS"),
                (btn_qm_levels, "LEVEL MENU"), (btn_qm_main, "MAIN MENU"),
            ]:
                draw_styled_button(canvas, rect, lbl, active=any(rect.collidepoint(p) for p in pointers))

        if not ended_state:
            draw_styled_button(
                canvas, btn_top_menu, "MENU",
                active=quick_menu_open or any(btn_top_menu.collidepoint(p) for p in pointers),
                custom_font=hud_small,
            )

        current_chunk = min(NUM_CHUNKS, max(1, int(p_rect.centerx // CHUNK_W) + 1))
        cur_hp, cur_mag, cur_res = state["hp"], state["mag_ammo"], state["reserve_ammo"]
        hud_pack = get_cached_hud_surfaces(
            selected_level, state["kills_count"], state["kills_required"],
            current_chunk, cur_hp, state["lives"], cur_mag, cur_res,
        )
        canvas.blit(hud_pack["hud_surf"], (18, 14))

        bar_w, bar_h = 132, 16
        bar_x = GAME_W - bar_w - 22
        hp_bar_y, mag_bar_y = 10, 32

        pygame.draw.rect(canvas, BAR_BG, (bar_x, hp_bar_y, bar_w, bar_h), border_radius=4)
        if cur_hp > 0:
            pygame.draw.rect(canvas, RED, (bar_x, hp_bar_y, int((cur_hp / MAX_HP) * bar_w), bar_h), border_radius=4)
        for s in range(1, int(MAX_HP)):
            sx = int(bar_x + s * (bar_w / int(MAX_HP)))
            pygame.draw.line(canvas, BLACK, (sx, hp_bar_y), (sx, hp_bar_y + bar_h), 1)
        pygame.draw.rect(canvas, BLACK, (bar_x, hp_bar_y, bar_w, bar_h), width=2, border_radius=4)

        hp_label = hud_pack["hp_label"]
        lives_label = hud_pack["lives_label"]
        canvas.blit(hp_label, (bar_x - hp_label.get_width() - 8, hp_bar_y))
        canvas.blit(lives_label, (bar_x - hp_label.get_width() - lives_label.get_width() - 22, hp_bar_y))

        pygame.draw.rect(canvas, BAR_BG, (bar_x, mag_bar_y, bar_w, bar_h), border_radius=4)
        if cur_mag > 0:
            pygame.draw.rect(canvas, AMBER, (bar_x, mag_bar_y, int((cur_mag / MAG_SIZE) * bar_w), bar_h), border_radius=4)
        for s in range(1, MAG_SIZE):
            sx = int(bar_x + s * (bar_w / MAG_SIZE))
            pygame.draw.line(canvas, BLACK, (sx, mag_bar_y), (sx, mag_bar_y + bar_h), 1)
        pygame.draw.rect(canvas, BLACK, (bar_x, mag_bar_y, bar_w, bar_h), width=2, border_radius=4)

        mag_label = hud_pack["mag_label"]
        mags_count_label = hud_pack["mags_count_label"]
        canvas.blit(mag_label, (bar_x - mag_label.get_width() - 8, mag_bar_y))
        canvas.blit(mags_count_label, (bar_x - mag_label.get_width() - mags_count_label.get_width() - 22, mag_bar_y))

    screen.fill(BLACK)
    rotated = pygame.transform.rotate(canvas, -90)
    scaled = pygame.transform.scale(rotated, (DRAW_W, DRAW_H))
    screen.blit(scaled, (OFFSET_X, OFFSET_Y))
    pygame.display.flip()
          

