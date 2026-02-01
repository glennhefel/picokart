
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLUT import GLUT_BITMAP_HELVETICA_18, GLUT_BITMAP_TIMES_ROMAN_24
from OpenGL.GLU import *

import json
import math
import os
import random
import time


# WINDOW & DISPLAY CONSTANTS
WIN_W = 1000
WIN_H = 800
fovY = 80  # Field of view
GRID_LENGTH = 600  # Length of grid lines
STROKE_FONT = None

# CAMERA CONSTANTS
camera_pos = (0, 500, 500)

# Free camera
FREE_CAM_SPEED = 850.0  # world-units per second
FREE_CAM_VERTICAL_SPEED = 1400.0  # world-units per second
FREE_CAM_FAST_MULT = 4.0

# Bird's-eye camera
BIRD_CAM_HEIGHTS = (450.0, 900.0, 1400.0, 2200.0, 3200.0, 4200.0)
BIRD_PAN_SPEED = 900.0  # world-units per second

# WORLD & GAMEPLAY CONSTANTS
WORLD_HALF = 3000
KART_MODEL_YAW_OFFSET_DEG = -90.0  # Model geometry offset

# WEATHER CONSTANTS
WEATHER_SUNNY = "Sunny"
WEATHER_RAIN = "Rain"
WEATHER_SNOW = "Snow"
WEATHER_NIGHT = "Night"

# APPEARANCE CONSTANTS
CAT_FUR_DEFAULT = (0.98, 0.84, 0.70)

# COLLECTIBLE CONSTANTS
COLLECTIBLE_SHIELD = "shield"
COLLECTIBLE_BOOST = "boost"
COLLECTIBLE_CANDY = "candy"

# UI LAYOUT CONSTANTS
MENU_LABEL_X = 590
MENU_LTW_DY = 12

# GAME STATE CONSTANTS
STATE_START = "start"
STATE_RACE = "race"
STATE_PAUSED = "paused"
STATE_FINISH = "finish"
STATE_BOSS = "boss"
STATE_GAME_WON = "game_won"
STATE_OPEN_WORLD = "open_world"


# UTILITY FUNCTIONS

def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def length2(x, y):
    return math.sqrt(x * x + y * y)


def now_s():
    return time.perf_counter()


def rectangle_contains(point_x, point_y, rectangle):
    x, y, width, height = rectangle
    return (x <= point_x <= x + width) and (y <= point_y <= y + height)


def _text_enabled_now():
    # Keep the start menu text
    try:
        if getattr(game, "hide_text", False) and getattr(game, "state", None) in (
            STATE_RACE,
            STATE_PAUSED,
            STATE_FINISH,
            STATE_BOSS,
        ):
            return False
    except Exception:
        pass
    return True


# TEXT & UI DRAWING FUNCTIONS

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0)):
    if not _text_enabled_now():
        return
    try:
        r, g, b = rgb
    except Exception:
        r, g, b = (1.0, 1.0, 1.0)
    glColor3f(r, g, b)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()

    # Set up an orthographic projection that matches window coordinates
    gluOrtho2D(0, WIN_W, 0, WIN_H)  # left, right, bottom, top

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def text_pixel_width(text, font=GLUT_BITMAP_HELVETICA_18):
    # Approximate character width based on font (no glutBitmapWidth)
    # GLUT_BITMAP_HELVETICA_18 has ~10px average width
    # GLUT_BITMAP_TIMES_ROMAN_24 has ~12px average width
    if font == GLUT_BITMAP_TIMES_ROMAN_24:
        return len(str(text)) * 12
    return len(str(text)) * 10


def draw_text_centered(
    x_center, y, text, font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True
):
    w = text_pixel_width(text, font=font)
    x = x_center - (w * 0.5)
    if shadow:
        draw_text(x + 2, y - 2, text, font=font, rgb=(0.05, 0.05, 0.08))
    draw_text(x, y, text, font=font, rgb=rgb)


def format_time_mmss(t_s):
    if t_s is None:
        return "--:--.--"
    t_s = max(0.0, float(t_s))
    mm = int(t_s // 60.0)
    ss = t_s - mm * 60.0
    return f"{mm:02d}:{ss:05.2f}"


def draw_stroke_text(
    x, y, text, scale=0.22, rgb=(1, 1, 1), center=True, font=STROKE_FONT
):

    if not _text_enabled_now():
        return
    if center:
        x = x - (len(str(text)) * 5)
    draw_text(x, y, str(text), font=GLUT_BITMAP_HELVETICA_18, rgb=rgb)


def draw_rectangle(x, y, width, height, rgb, filled=True, alpha=1.0):
    red, green, blue = rgb
    glColor3f(red, green, blue)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    if filled:
        glBegin(GL_QUADS)
        glVertex3f(x, y, 0.0)
        glVertex3f(x + width, y, 0.0)
        glVertex3f(x + width, y + height, 0.0)
        glVertex3f(x, y + height, 0.0)
        glEnd()
    else:
        # Outline 
        glBegin(GL_LINES)
        glVertex3f(x, y, 0.0)
        glVertex3f(x + width, y, 0.0)
        glVertex3f(x + width, y, 0.0)
        glVertex3f(x + width, y + height, 0.0)
        glVertex3f(x + width, y + height, 0.0)
        glVertex3f(x, y + height, 0.0)
        glVertex3f(x, y + height, 0.0)
        glVertex3f(x, y, 0.0)
        glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_menu_background():
    # sky + sun + mountains
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # sky gradient
    glBegin(GL_QUADS)
    glColor3f(0.22, 0.55, 0.95)
    glVertex3f(0, WIN_H, 0.0)
    glVertex3f(WIN_W, WIN_H, 0.0)
    glColor3f(0.78, 0.93, 1.00)
    glVertex3f(WIN_W, 0, 0.0)
    glVertex3f(0, 0, 0.0)
    glEnd()

    # sun
    glColor3f(1.0, 0.92, 0.35)
    cx, cy, r = WIN_W - 140, WIN_H - 130, 54
    glBegin(GL_TRIANGLES)
    seg = 33
    for i in range(seg):
        a0 = (i / seg) * math.tau
        a1 = ((i + 1) / seg) * math.tau
        glVertex3f(cx, cy, 0.0)
        glVertex3f(cx + math.cos(a0) * r, cy + math.sin(a0) * r, 0.0)
        glVertex3f(cx + math.cos(a1) * r, cy + math.sin(a1) * r, 0.0)
    glEnd()

    base_y = 180
    if getattr(game, "show_mountains", True):
        # mountains
        glColor3f(0.32, 0.45, 0.62)
        glBegin(GL_TRIANGLES)
        for i in range(8):
            x0 = i * 170 - 60
            x1 = x0 + 520
            xm = x0 + 210
            h = 220 + 60 * math.sin(i * 0.8)
            glVertex3f(x0, base_y, 0.0)
            glVertex3f(x1, base_y, 0.0)
            glVertex3f(xm, base_y + h, 0.0)
        glEnd()

    # distant ground
    glColor3f(0.16, 0.62, 0.30)
    glBegin(GL_QUADS)
    glVertex3f(0, 0, 0.0)
    glVertex3f(WIN_W, 0, 0.0)
    glVertex3f(WIN_W, base_y, 0.0)
    glVertex3f(0, base_y, 0.0)
    glEnd()

    # forest

    for i in range(48):
        x = 40 + (i * 42) % (WIN_W - 80)
        y = 90 + (i * 17) % 70
        h = 70 + (i % 7) * 10
        # trunk
        glColor3f(0.42, 0.24, 0.14)
        glBegin(GL_QUADS)
        glVertex3f(x - 5, y, 0.0)
        glVertex3f(x + 5, y, 0.0)
        glVertex3f(x + 4, y + h * 0.55, 0.0)
        glVertex3f(x - 4, y + h * 0.55, 0.0)
        glEnd()
        # (3 stacked triangles)
        glColor3f(0.10, 0.50, 0.20)
        top = y + h * 0.55
        for k in range(3):
            w = 34 - k * 7
            th = 38 - k * 6
            glBegin(GL_TRIANGLES)
            glVertex3f(x, top + th, 0.0)
            glVertex3f(x - w, top, 0.0)
            glVertex3f(x + w, top, 0.0)
            glEnd()
            top += 16

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_track_minimap(rect, points, rgb=(0.95, 0.95, 1.0)):
    x, y, w, h = rect
    if not points or len(points) < 2:
        return

    minx = min(p[0] for p in points)
    maxx = max(p[0] for p in points)
    miny = min(p[1] for p in points)
    maxy = max(p[1] for p in points)
    dx = max(1e-6, maxx - minx)
    dy = max(1e-6, maxy - miny)

    pad = 10.0
    sx = (w - 2 * pad) / dx
    sy = (h - 2 * pad) / dy
    s = sx if sx < sy else sy
    cx = (minx + maxx) * 0.5
    cy = (miny + maxy) * 0.5

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # track polyline
    glColor3f(rgb[0], rgb[1], rgb[2])
    tpts = []
    for px, py in points:
        tx = x + w * 0.5 + (px - cx) * s
        ty = y + h * 0.5 + (py - cy) * s
        tpts.append((tx, ty))

    glBegin(GL_LINES)
    for i in range(len(tpts)):
        x0, y0 = tpts[i]
        x1, y1 = tpts[(i + 1) % len(tpts)]
        glVertex3f(x0, y0, 0.0)
        glVertex3f(x1, y1, 0.0)
    glEnd()

    # start marker
    sx0 = x + w * 0.5 + (points[0][0] - cx) * s
    sy0 = y + h * 0.5 + (points[0][1] - cy) * s
    glColor3f(1.0, 0.55, 0.35)
    rr = 4.5
    glBegin(GL_TRIANGLES)
    seg = 13
    for i in range(seg):
        a0 = (i / seg) * math.tau
        a1 = ((i + 1) / seg) * math.tau
        glVertex3f(sx0, sy0, 0.0)
        glVertex3f(sx0 + math.cos(a0) * rr, sy0 + math.sin(a0) * rr, 0.0)
        glVertex3f(sx0 + math.cos(a1) * rr, sy0 + math.sin(a1) * rr, 0.0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_ui_button(rectangle, label, enabled=True):
    x, y, width, height = rectangle
    background = (0.20, 0.20, 0.25) if enabled else (0.12, 0.12, 0.12)
    draw_rectangle(x, y, width, height, background, filled=True, alpha=0.92)
    draw_rectangle(x, y, width, height, (1, 1, 1), filled=False, alpha=0.85)
    draw_text(x + 12, y + height / 2 - 6, label)


def draw_world_disk(x, y, z, radius, rgb, segments=18):
    r, g, b = rgb
    glColor3f(r, g, b)
    glBegin(GL_TRIANGLES)
    seg = max(3, int(segments))
    for i in range(seg):
        a0 = (i / seg) * math.tau
        a1 = ((i + 1) / seg) * math.tau
        glVertex3f(x, y, z)
        glVertex3f(x + math.cos(a0) * radius, y + math.sin(a0) * radius, z)
        glVertex3f(x + math.cos(a1) * radius, y + math.sin(a1) * radius, z)
    glEnd()


def draw_world_rectangle(x, y, z, width, height, rgb):
    red, green, blue = rgb
    glColor3f(red, green, blue)
    glBegin(GL_QUADS)
    glVertex3f(x, y, z)
    glVertex3f(x + width, y, z)
    glVertex3f(x + width, y + height, z)
    glVertex3f(x, y + height, z)
    glEnd()


# SKY & ENVIRONMENT DRAWING

def draw_sky_gradient():

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # Check if night mode
    is_night = (game.weather == WEATHER_NIGHT)
    
    glBegin(GL_QUADS)
    if is_night:
        # top - night sky (darker but still visible)
        glColor3f(0.15, 0.15, 0.35)
        glVertex3f(0, WIN_H, 0.0)
        glVertex3f(WIN_W, WIN_H, 0.0)
        # bottom (lighter for visibility)
        glColor3f(0.25, 0.25, 0.45)
        glVertex3f(WIN_W, 0, 0.0)
        glVertex3f(0, 0, 0.0)
    else:
        # top - day sky
        glColor3f(0.25, 0.55, 0.95)
        glVertex3f(0, WIN_H, 0.0)
        glVertex3f(WIN_W, WIN_H, 0.0)
        # bottom
        glColor3f(0.70, 0.90, 1.00)
        glVertex3f(WIN_W, 0, 0.0)
        glVertex3f(0, 0, 0.0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def _draw_sky_extras(weather_name, t):
    # Draw sun, clouds, moon, stars
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    def circle(cx, cy, r, rgba, seg=24):
        glColor3f(rgba[0], rgba[1], rgba[2])
        glBegin(GL_TRIANGLES)
        seg = max(3, int(seg))
        for i in range(seg):
            a0 = (i / seg) * math.tau
            a1 = ((i + 1) / seg) * math.tau
            glVertex3f(cx, cy, 0.0)
            glVertex3f(cx + math.cos(a0) * r, cy + math.sin(a0) * r, 0.0)
            glVertex3f(cx + math.cos(a1) * r, cy + math.sin(a1) * r, 0.0)
        glEnd()

    # Night mode - draw moon and stars, but still unwind matrix stack below
    if weather_name == WEATHER_NIGHT:
        # Draw moon
        circle(WIN_W - 120, WIN_H - 120, 50, (0.9, 0.9, 1.0, 1.0), seg=28)
        circle(WIN_W - 105, WIN_H - 115, 45, (0.05, 0.05, 0.2, 1.0), seg=28)  # Moon crescent shadow

        # Draw stars
        glColor3f(1.0, 1.0, 1.0)
        glPointSize(2)
        glBegin(GL_POINTS)
        random.seed(42)  # Fixed seed for consistent stars
        for _ in range(100):
            star_x = random.uniform(0, WIN_W)
            star_y = random.uniform(WIN_H * 0.3, WIN_H)
            glVertex3f(star_x, star_y, 0.0)
        glEnd()
        glPointSize(1)
        random.seed()  # Reset seed
    else:
        # Sun (only when sunny)
        if weather_name == WEATHER_SUNNY:
            circle(WIN_W - 120, WIN_H - 120, 48, (1.0, 0.92, 0.35, 0.90), seg=28)
            circle(WIN_W - 120, WIN_H - 120, 62, (1.0, 0.92, 0.35, 0.25), seg=28)

        # Clouds
        cloud_col = (0.98, 0.98, 1.0, 1.0)
        y_base = WIN_H - (150 if weather_name == WEATHER_SUNNY else 170)
        for k in range(5):
            x = (t * (18 if weather_name == WEATHER_SUNNY else 26) + k * 240) % (
                WIN_W + 260
            ) - 180
            y = y_base + (k % 2) * 24
            circle(x + 40, y, 34, cloud_col)
            circle(x + 80, y + 10, 44, cloud_col)
            circle(x + 120, y, 34, cloud_col)
            circle(x + 76, y - 10, 40, cloud_col)

        # Birds (simple V shapes flying across the sky)
        bird_col = (0.10, 0.10, 0.12)
        glColor3f(bird_col[0], bird_col[1], bird_col[2])
        glLineWidth(2)
        glBegin(GL_LINES)
        bird_count = 11
        for i in range(bird_count):
            spd = 22.0 + (i % 4) * 7.0
            x0 = ((t * spd) + i * 160.0) % (WIN_W + 220.0) - 110.0
            y0 = WIN_H - 115.0 - (i % 5) * 32.0 + math.sin(t * 0.7 + i) * 6.0
            size = 10.0 + (i % 3) * 3.0
            # V shape: two line segments
            glVertex3f(x0 - size, y0, 0.0)
            glVertex3f(x0, y0 + size * 0.55, 0.0)
            glVertex3f(x0, y0 + size * 0.55, 0.0)
            glVertex3f(x0 + size, y0, 0.0)
        glEnd()
        glLineWidth(1)

    # Particles: rain or snow
    if weather_name in (WEATHER_RAIN, WEATHER_SNOW):
        try:
            parts = game.weather_particles
        except Exception:
            parts = []

        if weather_name == WEATHER_RAIN:
            glColor3f(0.70, 0.85, 0.95)
            glBegin(GL_LINES)
            spd = 520.0
            dx = 90.0
            for px, py in parts:
                y = py - (t * spd) % (WIN_H + 60)
                x = px + (t * dx) % (WIN_W + 60)
                # wrap
                x = x % (WIN_W + 60) - 30
                y = y % (WIN_H + 60) - 30
                glVertex3f(x, y, 0.0)
                glVertex3f(x + 8, y - 18, 0.0)
            glEnd()
        else:
            glColor3f(1.0, 1.0, 1.0)
            glPointSize(2)
            glBegin(GL_POINTS)
            spd = 160.0
            sway = 60.0
            for px, py in parts:
                y = py - (t * spd) % (WIN_H + 40)
                x = px + math.sin((t * 1.4) + (px * 0.03)) * sway
                x = x % (WIN_W + 60) - 30
                y = y % (WIN_H + 60) - 30
                glVertex3f(x, y, 0.0)
            glEnd()
            glPointSize(1)

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_sky(weather_name):
    draw_sky_gradient()
    _draw_sky_extras(weather_name, now_s())


def with_viewport(x, y, w, h, fn):

    glViewport(int(x), int(y), int(w), int(h))
    try:
        fn()
    finally:
        glViewport(0, 0, WIN_W, WIN_H)


# HIGH SCORE SYSTEM

def _high_score_path():
    return os.path.join(os.path.dirname(__file__), "peko_highscore.json")


def load_high_score():
    try:
        with open(_high_score_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        best = float(data.get("best_time_s", 0.0))
        if best <= 0:
            return None
        return best
    except Exception:
        return None


def save_high_score(best_time_s):
    try:
        with open(_high_score_path(), "w", encoding="utf-8") as f:
            json.dump({"best_time_s": float(best_time_s)}, f)
    except Exception:
        pass


def stars_for_time(t):
    if t <= 20.0:
        return 3
    if t <= 30.0:
        return 2
    if t <= 40.0:
        return 1
    return 0


# GAME CLASS - Main Game State & Logic

class Game:
    def __init__(self):
        self.state = STATE_START
        self.last_t = now_s()

        # Start screen settings
        self.player_name = "Player"
        self.editing_name = False
        self.difficulty = "Easy"

        # Menu options
        self.laps_setting = 1
        self.track_options = [
            {
                "name": "Oval",
                "difficulty": "Easy",
                "n": 96,
                "a": 1900.0,
                "b": 900.0,
                "seed": 0,
                "wobble": 0.0,
            },
            {
                "name": "Circuit A",
                "difficulty": "Normal",
                "n": 80,
                "a": 1500.0,
                "b": 1050.0,
                "seed": 1,
                "wobble": 1.0,
            },
            {
                "name": "Ragged",
                "kind": "custom",
                "key": "ragged_v1",
                "difficulty": "Hard",
                "n": 190,
                "a": 2300.0,
                "b": 1500.0,
                "width": 115.0,
                "points": [
                    (-1.00, 0.05),
                    (-0.98, 0.38),
                    (-0.82, 0.70),
                    (-0.52, 0.88),
                    (-0.18, 0.92),
                    (0.18, 0.87),
                    (0.40, 0.78),
                    (0.32, 0.60),
                    (0.48, 0.55),
                    (0.72, 0.58),
                    (0.92, 0.72),
                    (1.08, 0.56),
                    (1.12, 0.28),
                    (1.05, 0.03),
                    (0.92, -0.12),
                    (0.78, -0.22),
                    (0.58, -0.24),
                    (0.42, -0.30),
                    (0.30, -0.48),
                    (0.22, -0.82),
                    (0.05, -0.95),
                    (-0.12, -0.86),
                    (-0.12, -0.52),
                    (-0.28, -0.34),
                    (-0.52, -0.28),
                    (-0.78, -0.25),
                    (-0.96, -0.10),
                ],
            },
        ]
        self.track_index = 0

        try:
            self.difficulty = str(
                self.track_options[self.track_index].get("difficulty", "Easy")
            )
        except Exception:
            self.difficulty = "Easy"

        # Menu track-map preview cache
        self._menu_track_cache = {}

        self.weather_options = [WEATHER_SUNNY, WEATHER_RAIN, WEATHER_SNOW, WEATHER_NIGHT]
        self.weather_index = 0
        self.weather = self.weather_options[self.weather_index]

        rng = random.Random(123)
        self.weather_particles = [
            (rng.uniform(0, WIN_W), rng.uniform(0, WIN_H)) for _ in range(220)
        ]
        self.palette = [
            (0.95, 0.40, 0.55),
            (0.40, 0.80, 0.55),
            (0.40, 0.60, 0.95),
            (0.95, 0.85, 0.35),
        ]
        self.kart_color = self.palette[0]

        self.cat_fur_palette = [
            (0.98, 0.84, 0.70),
            (0.92, 0.78, 0.62),
            (0.70, 0.70, 0.72),
            (0.35, 0.28, 0.22),
        ]
        self.cat_fur_color = self.cat_fur_palette[0]

        # Input state - Timestamp-based key tracking (compatible without GLUT_UP)
        self.key_press_time = {}  # Maps key -> last press timestamp
        self.special_last_press = {}  # Maps special key -> last press timestamp
        self.key_hold_threshold = 0.15  # seconds (for smooth key holding)
        self.shift_down = False

        # Real held-key state (used when KeyboardUp/SpecialUp are available)
        self.keys_down = set()
        self.special_keys_down = set()

        # UI toggle
        self.hide_text = False

        # Race state
        self.reset_race()

        # Race countdown
        self.race_countdown_start = None
        self.race_countdown_duration = 3.0

        # Camera smoothing state
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.cam_z = 0.0
        self.show_mountains = True

        # Camera mode
        self.free_camera = False

        # Bird's-eye camera mode
        self.bird_eye = False
        self.bird_cam_i = 2
        self.bird_pan_x = 0.0
        self.bird_pan_y = 0.0

        # Lap settings
        self.laps_target = 1
        self._left_start_zone = False

        # Boss battle state
        self.boss_level = 1

        # Collectibles system
        self.collectibles = []  # List of collectibles on track
        self.player_inventory = []  # Player's collected items
        self.max_inventory = 3  # Max items player can hold
        self.shield_active = False
        self.shield_start_time = None
        self.shield_duration = 5.0  # seconds
        self.boost_multiplier = 1.0
        self.candy_projectiles = []  # Thrown candy items

        # UI rectangles (screen coords)
        self.ui = {}
        self._rebuild_ui_rects()
        
        # Open world system
        self.open_world_x = 0
        self.open_world_y = 0
        self.open_world_angle = 90
        self.open_world_speed = 0
        self.open_world_terrain = []
        self.open_world_cities = []
        self.open_world_terrain_size = 100
        self.open_world_chunk_size = 500
        self._init_open_world()

    def _init_open_world(self):
        """Initialize the open world with Minecraft-style voxel terrain."""
        # Generate voxel terrain with Minecraft-style generation
        self.open_world_terrain = {}  # Dict for faster lookups: (chunk_x, chunk_y) -> blocks
        self.open_world_block_size = 50
        
        # Create cities at key locations
        self.open_world_cities = [
            {'name': 'Racing Town', 'x': 0, 'y': 0, 'radius': 300, 'color': (1.0, 0.8, 0.2)},
            {'name': 'Speed City', 'x': 3000, 'y': 2000, 'radius': 250, 'color': (0.3, 0.7, 1.0)},
            {'name': 'Drift Village', 'x': -2500, 'y': 3000, 'radius': 200, 'color': (0.8, 0.3, 0.8)},
            {'name': 'Turbo Bay', 'x': 4000, 'y': -2000, 'radius': 280, 'color': (0.2, 0.9, 0.4)},
            {'name': 'Nitro Heights', 'x': -3500, 'y': -3000, 'radius': 220, 'color': (1.0, 0.5, 0.2)}
        ]
        
        # Start in Racing Town
        self.open_world_x = 0
        self.open_world_y = 0
    
    def _generate_minecraft_chunk(self, chunk_x, chunk_y):
        """Generate a Minecraft-style chunk with blocks."""
        blocks = []
        chunk_size = 16  # 16x16 blocks per chunk
        
        for bx in range(chunk_size):
            for by in range(chunk_size):
                world_x = chunk_x * chunk_size + bx
                world_y = chunk_y * chunk_size + by
                
                # Perlin-like noise using sine waves
                height = (
                    math.sin(world_x * 0.1) * 5 +
                    math.sin(world_y * 0.1) * 5 +
                    math.sin((world_x + world_y) * 0.05) * 10 +
                    math.sin(world_x * 0.02) * math.sin(world_y * 0.02) * 15
                )
                
                base_height = int(height) + 5
                
                # Stack blocks vertically to create terrain
                for h in range(max(0, base_height)):
                    block_type = 'stone'
                    if h == base_height - 1:
                        if base_height < 3:
                            block_type = 'sand'  # Beach/underwater
                        elif base_height < 6:
                            block_type = 'grass'
                        else:
                            block_type = 'snow'  # Mountain peaks
                    elif h >= base_height - 3:
                        block_type = 'dirt'
                    
                    blocks.append({
                        'x': world_x * self.open_world_block_size,
                        'y': world_y * self.open_world_block_size,
                        'z': h * self.open_world_block_size,
                        'type': block_type
                    })
                
                # Water level at z=2
                if base_height < 3:
                    for h in range(base_height, 3):
                        blocks.append({
                            'x': world_x * self.open_world_block_size,
                            'y': world_y * self.open_world_block_size,
                            'z': h * self.open_world_block_size,
                            'type': 'water'
                        })
        
        return blocks

    def _rebuild_ui_rects(self):
        self.ui["start_play"] = (WIN_W - 220, 120, 180, 48)
        self.ui["start_exit"] = (WIN_W - 220, 60, 180, 48)
        self.ui["start_open_world"] = (WIN_W - 220, 180, 180, 48)
        self.ui["name_box"] = (70, WIN_H - 160, 280, 44)

        self.ui["laps_left"] = (WIN_W - 310, WIN_H - (230 + MENU_LTW_DY), 44, 44)
        self.ui["laps_right"] = (WIN_W - 70, WIN_H - (230 + MENU_LTW_DY), 44, 44)
        self.ui["track_left"] = (WIN_W - 310, WIN_H - (290 + MENU_LTW_DY), 44, 44)
        self.ui["track_right"] = (WIN_W - 70, WIN_H - (290 + MENU_LTW_DY), 44, 44)

        self.ui["weather_left"] = (WIN_W - 310, WIN_H - (350 + MENU_LTW_DY), 44, 44)
        self.ui["weather_right"] = (WIN_W - 70, WIN_H - (350 + MENU_LTW_DY), 44, 44)
        self.ui["color_boxes"] = [
            (WIN_W - 320 + i * 56, WIN_H - 420, 40, 40) for i in range(4)
        ]

        self.ui["cat_color_boxes"] = [
            (WIN_W - 320 + i * 56, WIN_H - 480, 40, 40) for i in range(4)
        ]

        # Racing screen
        self.ui["race_pause"] = (30, WIN_H - 70, 90, 40)
        self.ui["race_restart"] = (130, WIN_H - 70, 110, 40)
        self.ui["race_end"] = (250, WIN_H - 70, 110, 40)
        self.ui["finish_back"] = (WIN_W - 220, 80, 180, 48)

    def reset_race(self):
        # Track (selected in menu)
        opt = self.track_options[self.track_index]
        try:
            self.difficulty = str(opt.get("difficulty", "Easy"))
        except Exception:
            self.difficulty = "Easy"
        self.track_width = float(
            opt.get("width", 150.0)
        )  # treated as half-width in drawing/collisions
        self.track = self._make_track_points(opt)
        
        # Reset collectibles
        self.collectibles = []
        self.player_inventory = []
        self.shield_active = False
        self.shield_start_time = None
        self.boost_multiplier = 1.0
        self.candy_projectiles = []
        
        # Clear boss battle data so it doesn't bleed into races
        self.boss_gun_bullets = []
        self.boss_nitro_particles = []
        
        # Race nitro and ghosts
        self.race_nitro_active = False
        self.race_nitro_start_time = None
        self.race_nitro_particles = []
        self.race_ghosts = []
        self.ectoplasm_bullets = []

        # For custom tracks (e.g. Ragged), anchor the start line

        if opt.get("kind") == "custom" and self.track:
            try:
                start_i = min(
                    range(len(self.track)), key=lambda i: self.track[i][0]
                )  # left-most point
                if start_i:
                    self.track = self.track[start_i:] + self.track[:start_i]
            except Exception:
                pass

        self.weather = self.weather_options[self.weather_index]

        # Laps chosen in menu (independent)
        self.laps_target = int(clamp(self.laps_setting, 1, 9))
        self.lap_count = 0
        self.player_s = 0.0
        self.prev_player_s = None
        self._start_gate_prev_side = None
        self._left_start_zone = False

        # Start line
        sx, sy = self.track[0]
        tx, ty = self._track_tangent_at(0.0)
        nx, ny = sx + tx, sy + ty
        self.start_x, self.start_y = sx, sy
        self.start_tx, self.start_ty = tx, ty
        self.start_nx, self.start_ny = -ty, tx

        # Spawn player BEHIND the start line so crossing is detectable
        back = 55.0
        self.kart_x, self.kart_y = sx - tx * back, sy - ty * back
        self.kart_angle = math.degrees(math.atan2(ny - sy, nx - sx))
        self.kart_speed = 0.0
        self.kart_radius = 18.0

        # Initialize gate side (negative behind the line)
        self._start_gate_prev_side = self._start_gate_side(self.kart_x, self.kart_y)

        # Drift
        self.drift_marks = []

        self.race_started_t = None
        self.race_finished_t = None
        self.finish_time_s = None

        # Powerups/inventory/projectiles
        self.projectiles = []
        self.obstacles = []
        self.collectibles = []

        # AI opponents
        self.bots = []

        # Background trees placed outside the track
        self._build_background_objects(seed=int(opt.get("seed", 1)))

        # Initialize camera to behind player
        self._camera_snap_to_player()

    def _camera_snap_to_player(self):
        ang = math.radians(self.kart_angle)
        fx, fy = math.cos(ang), math.sin(ang)
        desired_x = self.kart_x - fx * 240
        desired_y = self.kart_y - fy * 240
        desired_z = 170
        self.cam_x, self.cam_y, self.cam_z = desired_x, desired_y, desired_z

    def _make_track_points(self, opt):
        kind = opt.get("kind", "circuit")

        if kind == "custom":
            return self._make_custom_loop_points(
                control_points=opt.get("points", []),
                n=int(opt.get("n", 160)),
                a=float(opt.get("a", 1800.0)),
                b=float(opt.get("b", 1200.0)),
            )

        return self._make_circuit_points(
            n=int(opt.get("n", 80)),
            a=float(opt.get("a", 1500.0)),
            b=float(opt.get("b", 1050.0)),
            seed=int(opt.get("seed", 1)),
            wobble_scale=float(opt.get("wobble", 1.0)),
        )

    def _make_custom_loop_points(self, control_points, n=160, a=1800.0, b=1200.0):

        if not control_points or len(control_points) < 4:
            return self._make_circuit_points(n=n, a=a, b=b, seed=1, wobble_scale=1.0)

        cps = [(float(x) * a, float(y) * b) for (x, y) in control_points]
        m = len(cps)
        n = max(int(n), m * 4)

        def catmull(p0, p1, p2, p3, t):
            # Uniform Catmull-Rom (t in [0,1])
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            return x, y

        pts = []
        segs = m
        per_seg = max(2, n // segs)
        for i in range(segs):
            p0 = cps[(i - 1) % m]
            p1 = cps[i % m]
            p2 = cps[(i + 1) % m]
            p3 = cps[(i + 2) % m]
            for j in range(per_seg):
                t = j / float(per_seg)
                pts.append(catmull(p0, p1, p2, p3, t))

        if len(pts) <= 0:
            return self._make_circuit_points(n=n, a=a, b=b, seed=1, wobble_scale=1.0)
        if len(pts) != n:
            out = []
            for k in range(n):
                idx = int((k / n) * len(pts))
                out.append(pts[idx % len(pts)])
            pts = out
        return pts

    def _make_circuit_points(self, n=64, a=820.0, b=560.0, seed=1, wobble_scale=1.0):
        rng = random.Random(seed)
        p1 = rng.uniform(0.0, math.tau)
        p2 = rng.uniform(0.0, math.tau)
        pts = []
        for i in range(n):
            t = (i / n) * math.tau
            wobble = 1.0 + float(wobble_scale) * (
                0.12 * math.sin(3 * t + p1) + 0.06 * math.sin(7 * t + p2)
            )
            x = math.cos(t) * a * wobble
            y = math.sin(t) * b * wobble
            pts.append((x, y))
        return pts

    def _spawn_bots(self):
        self.bots = []
        if not hasattr(self, "track") or not self.track or len(self.track) < 3:
            return

        # Scale bot count by difficulty, but keep it small.
        try:
            diff = str(getattr(self, "difficulty", "Easy"))
        except Exception:
            diff = "Easy"
        bot_count = 2 if diff == "Easy" else 3 if diff == "Normal" else 4

        _, total = self._track_cumulative()
        base_s = float(getattr(self, "player_s", 0.0))

        # Place bots behind the player near the start.
        spacing = 85.0
        colors = [
            (0.40, 0.80, 0.55),
            (0.40, 0.60, 0.95),
            (0.95, 0.85, 0.35),
            (0.95, 0.40, 0.55),
        ]
        rng = random.Random(9001 + int(getattr(self, "track_index", 0)))
        for i in range(bot_count):
            s = (base_s - (i + 1) * spacing) % total
            px, py = self._track_point_at(s)
            tx, ty = self._track_tangent_at(s)
            ang = math.degrees(math.atan2(ty, tx))

            params = self._difficulty_params()
            max_speed = float(params.get("max", 520.0))
            bot = {
                "name": f"BOT{i + 1}",
                "s": s,
                "lap": 0,
                "speed": max_speed * rng.uniform(0.78, 0.92),
                "max_speed": max_speed * rng.uniform(0.92, 1.03),
                "acc": float(params.get("acc", 450.0)) * rng.uniform(0.65, 0.85),
                "x": px,
                "y": py,
                "angle": ang,
                "color": colors[i % len(colors)],
                "wiggle_phase": rng.uniform(0.0, math.tau),
            }
            self.bots.append(bot)
    
    def _update_bots(self, dt):
        if not getattr(self, "bots", None):
            return

        _, total = self._track_cumulative()
        for bot in self.bots:
            try:
                # Very simple AI: accelerate toward max_speed and follow the spline.
                bot["speed"] = float(bot.get("speed", 0.0))
                bot["speed"] += float(bot.get("acc", 300.0)) * dt
                bot["speed"] = clamp(bot["speed"], 0.0, float(bot.get("max_speed", 520.0)))

                s = float(bot.get("s", 0.0)) + bot["speed"] * dt
                lap = int(bot.get("lap", 0))
                if s >= total:
                    s -= total
                    lap += 1
                bot["s"] = s
                bot["lap"] = lap

                px, py = self._track_point_at(s)
                tx, ty = self._track_tangent_at(s)
                # Lateral wiggle so bots don't stack perfectly.
                nx, ny = -ty, tx
                wig = math.sin(now_s() * 0.9 + float(bot.get("wiggle_phase", 0.0)))
                lateral = wig * min(28.0, max(8.0, self.track_width * 0.12))
                bot["x"] = px + nx * lateral
                bot["y"] = py + ny * lateral
                bot["angle"] = math.degrees(math.atan2(ty, tx))
            except Exception:
                continue

    def _spawn_collectibles(self, count=8):
        """Spawn collectibles randomly along the track."""
        self.collectibles = []
        if not hasattr(self, 'track') or not self.track or len(self.track) < 2:
            return
        
        collectible_types = [COLLECTIBLE_BOOST]  # Only boost on track
        track_length = len(self.track)
        
        for _ in range(count):
            # Pick random position along track (avoid start area)
            idx = random.randint(track_length // 4, track_length - 1)
            px, py = self.track[idx]
            
            # Add some offset from center of track
            offset_x = random.uniform(-30, 30)
            offset_y = random.uniform(-30, 30)
            
            collectible = {
                "type": random.choice(collectible_types),
                "x": px + offset_x,
                "y": py + offset_y,
                "collected": False,
                "rotation": 0.0,  # For animation
                "bob_offset": random.uniform(0, 6.28)  # Random phase for bobbing
            }
            self.collectibles.append(collectible)

    def _spawn_ghosts(self, count=5):
        """Spawn ghosts along the track at night."""
        self.race_ghosts = []
        if not hasattr(self, 'track') or not self.track or len(self.track) < 2:
            return
        
        track_length = len(self.track)
        for _ in range(count):
            idx = random.randint(0, track_length - 1)
            px, py = self.track[idx]
            
            ghost = {
                'x': px + random.uniform(-50, 50),
                'y': py + random.uniform(-50, 50),
                'z': random.uniform(20, 100),
                'bob': 0.0,
                'health': 1,
                'vx': random.uniform(-30, 30),
                'vy': random.uniform(-30, 30)
            }
            self.race_ghosts.append(ghost)

    def _start_gate_side(self, x, y):
        # distance to the start line
        dx = x - self.start_x
        dy = y - self.start_y
        return dx * self.start_tx + dy * self.start_ty

    def _within_start_gate_band(self, x, y):

        dx = x - self.start_x
        dy = y - self.start_y
        lateral = abs(dx * self.start_nx + dy * self.start_ny)
        return lateral <= (self.track_width * 0.95)

    def _check_gate_crossing(self, prev_side, x, y):
        side = self._start_gate_side(x, y)
        crossed_forward = False
        if prev_side is not None:
            # Cross from negative to positive through the gate band
            if prev_side < 0.0 and side >= 0.0 and self._within_start_gate_band(x, y):
                crossed_forward = True
        return side, crossed_forward

    def standings(self):
        # Returns list of (name, lap, s, total_progress)
        _, total = self._track_cumulative()
        rows = []

        player_display = self.player_name if self.player_name else "Player"
        rows.append(
            (
                "PLAYER",
                player_display,
                self.lap_count,
                self.player_s,
                self.lap_count * total + self.player_s,
            )
        )

        # AI opponents
        try:
            for bot in getattr(self, "bots", []) or []:
                lap = int(bot.get("lap", 0))
                s = float(bot.get("s", 0.0))
                rows.append(("BOT", str(bot.get("name", "BOT")), lap, s, lap * total + s))
        except Exception:
            pass

        rows.sort(key=lambda r: r[4], reverse=True)
        return rows

    def _track_cumulative(self):
        # Closed loop cumulative lengths per vertex
        lengths = [0.0]
        total = 0.0
        for i in range(len(self.track)):
            ax, ay = self.track[i]
            bx, by = self.track[(i + 1) % len(self.track)]
            total += length2(bx - ax, by - ay)
            lengths.append(total)
        return lengths, total

    def _track_point_at(self, dist):
        lengths, total = self._track_cumulative()
        if total <= 1e-6:
            return self.track[0]
        dist = dist % total
        # find segment
        i = 0
        while i < len(self.track) and lengths[i + 1] < dist:
            i += 1
        ax, ay = self.track[i % len(self.track)]
        bx, by = self.track[(i + 1) % len(self.track)]
        seg_len = max(lengths[i + 1] - lengths[i], 1e-6)
        t = (dist - lengths[i]) / seg_len
        return (ax + (bx - ax) * t, ay + (by - ay) * t)

    def _track_tangent_at(self, dist):
        lengths, total = self._track_cumulative()
        if total <= 1e-6:
            return (1.0, 0.0)
        dist = dist % total
        i = 0
        while i < len(self.track) and lengths[i + 1] < dist:
            i += 1
        ax, ay = self.track[i % len(self.track)]
        bx, by = self.track[(i + 1) % len(self.track)]
        dx, dy = bx - ax, by - ay
        d = length2(dx, dy)
        if d <= 1e-6:
            return (1.0, 0.0)
        return (dx / d, dy / d)

    def _progress_along_track(self, px, py):
        # Returns best s along closed loop
        lengths, total = self._track_cumulative()
        best_d = 1e9
        best_s = 0.0
        for i in range(len(self.track)):
            ax, ay = self.track[i]
            bx, by = self.track[(i + 1) % len(self.track)]
            nx, ny, t = self._nearest_point_on_segment(px, py, ax, ay, bx, by)
            d = length2(px - nx, py - ny)
            if d < best_d:
                best_d = d
                seg_len = max(lengths[i + 1] - lengths[i], 1e-6)
                best_s = lengths[i] + t * seg_len
        return best_s, total

    def _build_background_objects(self, seed=1):
        rng = random.Random(1000 + int(seed))
        self.bg_trees = []
        radius = WORLD_HALF - 200
        for i in range(323):
            ang = (i / 32) * math.tau + rng.uniform(-0.08, 0.08)
            r = radius + rng.uniform(-60, 90)
            x = math.cos(ang) * r
            y = math.sin(ang) * r
            h = rng.uniform(70, 130)
            self.bg_trees.append((x, y, h))

    def _difficulty_params(self):
        if self.difficulty == "Easy":
            return {"acc": 450.0, "turn": 120.0, "max": 520.0}
        if self.difficulty == "Normal":
            return {"acc": 480.0, "turn": 140.0, "max": 560.0}
        return {"acc": 410.0, "turn": 160.0, "max": 500.0}

    def start_race(self):
        self.reset_race()
        print(f"[DEBUG] Starting race with weather: {self.weather}")
        self.state = STATE_RACE
        self.race_countdown_start = now_s()
        self.race_started_t = None  # Will be set after countdown
        self.last_t = now_s()
        self._spawn_collectibles(count=5)  # Spawn collectibles on track
        self._spawn_bots()
        # Spawn ghosts at night
        if self.weather == WEATHER_NIGHT:
            print("[DEBUG] Spawning ghosts for night mode")
            self._spawn_ghosts()

    def end_to_start(self):
        self.state = STATE_START
        self.editing_name = False
        self.key_press_time.clear()
        self.special_last_press.clear()
        try:
            self.keys_down.clear()
            self.special_keys_down.clear()
        except Exception:
            pass

    def update(self, dt):
        if self.state == STATE_RACE:
            self._update_race(dt)
            # Only update bots after countdown finishes
            if self.race_countdown_start is None:
                self._update_bots(dt)
            self._update_collectibles(dt)
        elif self.state == STATE_PAUSED:
            pass
        elif self.state == STATE_BOSS:
            update_boss_battle(self, dt)
        elif self.state == STATE_OPEN_WORLD:
            self._update_open_world(dt)
    
    def _update_open_world(self, dt):
        """Update open world exploration."""
        # Movement controls
        current_time = now_s()
        threshold = self.key_hold_threshold
        
        def is_key_held(key1, key2):
            try:
                if key1 in self.keys_down or key2 in self.keys_down:
                    return True
            except Exception:
                pass
            t1 = self.key_press_time.get(key1, 0)
            t2 = self.key_press_time.get(key2, 0)
            return (current_time - t1 < threshold) or (current_time - t2 < threshold)
        
        w_down = is_key_held(b"w", b"W")
        s_down = is_key_held(b"s", b"S")
        a_down = is_key_held(b"a", b"A")
        d_down = is_key_held(b"d", b"D")
        
        # Speed control
        if w_down:
            self.open_world_speed += 400.0 * dt
        elif s_down:
            self.open_world_speed -= 400.0 * dt
        else:
            self.open_world_speed *= 0.95
        
        self.open_world_speed = clamp(self.open_world_speed, -200.0, 600.0)
        
        # Turning
        if a_down:
            self.open_world_angle += 120.0 * dt
        if d_down:
            self.open_world_angle -= 120.0 * dt
        
        # Move
        ang = math.radians(self.open_world_angle)
        self.open_world_x += math.cos(ang) * self.open_world_speed * dt
        self.open_world_y += math.sin(ang) * self.open_world_speed * dt
    
    def _update_collectibles(self, dt):
        """Update collectibles: rotation, collection detection, timers."""
        # Update collectible animations
        for col in self.collectibles:
            if not col["collected"]:
                col["rotation"] += 90.0 * dt  # Rotate collectibles
        
        # Check if player collects any
        collection_radius = 35.0
        for col in self.collectibles:
            if not col["collected"]:
                dx = col["x"] - self.kart_x
                dy = col["y"] - self.kart_y
                dist = length2(dx, dy)
                
                if dist < collection_radius:
                    # Collect item
                    if len(self.player_inventory) < self.max_inventory:
                        self.player_inventory.append(col["type"])
                    col["collected"] = True
        
        # Update shield timer
        if self.shield_active and self.shield_start_time is not None:
            if now_s() - self.shield_start_time > self.shield_duration:
                self.shield_active = False
        
        # Update boost timer
        if hasattr(self, 'boost_start_time') and self.boost_multiplier > 1.0:
            if now_s() - self.boost_start_time > self.boost_duration:
                self.boost_multiplier = 1.0
        
        # Update candy projectiles
        for candy in self.candy_projectiles[:]:
            candy["x"] += candy["vx"] * dt
            candy["y"] += candy["vy"] * dt
            candy["lifetime"] += dt
            
            # Remove expired projectiles
            if candy["lifetime"] > candy["max_lifetime"]:
                self.candy_projectiles.remove(candy)

    def drift_marks(self, dt):
        pass

    def _nearest_point_on_segment(self, px, py, ax, ay, bx, by):
        vx, vy = bx - ax, by - ay
        wx, wy = px - ax, py - ay
        vv = vx * vx + vy * vy
        if vv <= 1e-6:
            return ax, ay, 0.0
        t = (wx * vx + wy * vy) / vv
        t = clamp(t, 0.0, 1.0)
        return ax + vx * t, ay + vy * t, t

    def _distance_to_track(self, px, py):
        best_d = 1e9
        best_x = best_y = 0.0
        for i in range(len(self.track)):
            ax, ay = self.track[i]
            bx, by = self.track[(i + 1) % len(self.track)]
            nx, ny, _ = self._nearest_point_on_segment(px, py, ax, ay, bx, by)
            d = length2(px - nx, py - ny)
            if d < best_d:
                best_d = d
                best_x, best_y = nx, ny
        return best_d, best_x, best_y

    def _bounce_from_point(self, ox, oy, radius):
        dx = self.kart_x - ox
        dy = self.kart_y - oy
        d = length2(dx, dy)
        min_d = self.kart_radius + radius
        if d <= 1e-6 or d >= min_d:
            return
        nx, ny = dx / d, dy / d
        push = (min_d - d) + 0.1
        self.kart_x += nx * push
        self.kart_y += ny * push
        
        vdir = math.radians(self.kart_angle)
        vx = math.cos(vdir) * self.kart_speed
        vy = math.sin(vdir) * self.kart_speed
        vn = vx * nx + vy * ny
        vx2 = vx - 2 * vn * nx
        vy2 = vy - 2 * vn * ny
        self.kart_speed = clamp(length2(vx2, vy2) * 0.65, 0.0, 380.0)
        self.kart_angle = math.degrees(math.atan2(vy2, vx2))

    def _update_race(self, dt):
        # Handle countdown at race start
        if self.race_countdown_start is not None:
            elapsed = now_s() - self.race_countdown_start
            if elapsed >= self.race_countdown_duration:
                # Countdown finished, start race
                if self.race_started_t is None:
                    self.race_started_t = now_s()
                self.race_countdown_start = None
            else:
                # During countdown, don't allow movement
                return

        params = self._difficulty_params()
        acc = params["acc"]
        turn_rate = params["turn"]
        max_speed = params["max"] * self.boost_multiplier  # Apply boost

        # Movement - Check if keys were pressed recently (timestamp-based)
        current_time = now_s()
        threshold = self.key_hold_threshold
        
        def is_key_held(key1, key2):
            """Returns True if either key was pressed within threshold time."""
            # Check real key state first (more reliable)
            try:
                if key1 in self.keys_down or key2 in self.keys_down:
                    return True
            except Exception:
                pass
            # Fall back to timestamp method
            t1 = self.key_press_time.get(key1, 0)
            t2 = self.key_press_time.get(key2, 0)
            return (current_time - t1 < threshold) or (current_time - t2 < threshold)
        
        w_down = is_key_held(b"w", b"W")
        s_down = is_key_held(b"s", b"S")
        a_down = is_key_held(b"a", b"A")
        d_down = is_key_held(b"d", b"D")

        # Speed update
        if w_down:
            # Accelerate
            self.kart_speed += acc * dt
        elif s_down:
            # Brake/reverse
            self.kart_speed -= acc * dt
        else:
            # Natural slowdown
            self.kart_speed *= 0.92 ** (dt * 60.0)

        self.kart_speed = clamp(self.kart_speed, 0.0, max_speed)

        # Turning
        steer = 0.0
        if a_down:
            steer += 1.0
        if d_down:
            steer -= 1.0

        if self.kart_speed > 1.0:
            self.kart_angle += steer * turn_rate * dt

        # Integrate position
        ang = math.radians(self.kart_angle)
        vx = math.cos(ang) * self.kart_speed
        vy = math.sin(ang) * self.kart_speed
        self.kart_x += vx * dt
        self.kart_y += vy * dt

        # Lap counting based on progress wrap-around
        s, total = self._progress_along_track(self.kart_x, self.kart_y)
        self.player_s = s

        # Must leave start area before a lap can count
        if not self._left_start_zone:
            if length2(self.kart_x - self.start_x, self.kart_y - self.start_y) > 260.0:
                self._left_start_zone = True

        side, crossed = self._check_gate_crossing(
            self._start_gate_prev_side, self.kart_x, self.kart_y
        )
        self._start_gate_prev_side = side
        if crossed and self._left_start_zone:
            self.lap_count += 1
            # Require leaving the start zone again before the next lap counts
            self._left_start_zone = False

        # Track bounds collision (bounce if outside width)
        dist, nx, ny = self._distance_to_track(self.kart_x, self.kart_y)
        if dist > (self.track_width - self.kart_radius):
            # push back toward track and damp speed
            dx = self.kart_x - nx
            dy = self.kart_y - ny
            d = length2(dx, dy)
            if d > 1e-6:
                ux, uy = dx / d, dy / d
                over = dist - (self.track_width - self.kart_radius)
                self.kart_x -= ux * (over + 0.1)
                self.kart_y -= uy * (over + 0.1)
                self.kart_speed *= 0.72


        # Update nitro during race
        if self.race_nitro_active:
            elapsed = now_s() - self.race_nitro_start_time
            if elapsed >= 3.0:
                self.race_nitro_active = False
            else:
                self.kart_speed *= 1.05  # Nitro speed boost
                for _ in range(2):
                    particle = {
                        'x': self.kart_x + random.uniform(-15, 15),
                        'y': self.kart_y - 30 + random.uniform(-10, 10),
                        'vx': random.uniform(-150, 150),
                        'vy': -random.uniform(100, 200),
                        'lifetime': 0.0,
                        'max_lifetime': random.uniform(0.5, 0.8)
                    }
                    self.race_nitro_particles.append(particle)
        
        # Update nitro particles
        for particle in self.race_nitro_particles[:]:
            particle['x'] += particle['vx'] * dt
            particle['y'] += particle['vy'] * dt
            particle['lifetime'] += dt
            if particle['lifetime'] >= particle['max_lifetime']:
                self.race_nitro_particles.remove(particle)
        
        # Update ectoplasm bullets
        for bullet in self.ectoplasm_bullets[:]:
            bullet['x'] += bullet['vx'] * dt
            bullet['y'] += bullet['vy'] * dt
            bullet['lifetime'] += dt
            if bullet['lifetime'] >= bullet['max_lifetime']:
                self.ectoplasm_bullets.remove(bullet)
            else:
                # Check collision with ghosts
                for ghost in self.race_ghosts[:]:
                    dist = math.sqrt((bullet['x'] - ghost['x'])**2 + (bullet['y'] - ghost['y'])**2)
                    if dist < 25:
                        ghost['health'] -= 1
                        if ghost['health'] <= 0:
                            self.race_ghosts.remove(ghost)
                        if bullet in self.ectoplasm_bullets:
                            self.ectoplasm_bullets.remove(bullet)
                        break
        
        # Update ghosts
        for ghost in self.race_ghosts:
            ghost['bob'] += 0.1
            ghost['x'] += ghost['vx'] * dt
            ghost['y'] += ghost['vy'] * dt
            # Bounce off track edges
            dist, nx, ny = self._distance_to_track(ghost['x'], ghost['y'])
            if dist > (self.track_width - 30):
                ghost['vx'] *= -0.8
                ghost['vy'] *= -0.8

        # Finish after target laps completed
        if self.race_started_t is not None and self.finish_time_s is None:
            if self.lap_count >= self.laps_target:
                self.finish_time_s = now_s() - self.race_started_t
                best = load_high_score()
                if best is None or self.finish_time_s < best:
                    save_high_score(self.finish_time_s)
                # Trigger boss battle mode instead of finish screen
                start_boss_battle_from_finish(self)

    def use_item(self, item_type):
        """Use a collected item from inventory."""
        if item_type not in self.player_inventory:
            return
        
        self.player_inventory.remove(item_type)
        
        if item_type == COLLECTIBLE_SHIELD:
            # Activate shield
            self.shield_active = True
            self.shield_start_time = now_s()
        
        elif item_type == COLLECTIBLE_BOOST:
            # Apply temporary speed boost
            self.boost_multiplier = 2.0
            self.boost_start_time = now_s()
            self.boost_duration = 3.0  # seconds
        
        elif item_type == COLLECTIBLE_CANDY:
            # Throw candy projectile forward
            if self.state == STATE_BOSS:
                # In boss battle, throw toward monster (3D)
                candy = {
                    "x": self.boss_player_x,
                    "y": self.boss_player_y,
                    "z": 15,
                    "vx": 0,
                    "vy": 600.0,  # Forward toward monster
                    "vz": 0,
                    "lifetime": 0.0,
                    "max_lifetime": 2.0
                }
            else:
                # In race, throw along kart direction
                ang = math.radians(self.kart_angle)
                candy = {
                    "x": self.kart_x,
                    "y": self.kart_y,
                    "vx": math.cos(ang) * 450.0,
                    "vy": math.sin(ang) * 450.0,
                    "lifetime": 0.0,
                    "max_lifetime": 2.0
                }
            self.candy_projectiles.append(candy)


# GAME INSTANCE

game = Game()


# INPUT HANDLERS - Keyboard & Mouse

def keyboard_listener(key, x, y):
    """
    Handles keyboard inputs for player movement, gun rotation, camera updates, and cheat mode toggles.
    Uses timestamp-based key tracking for compatibility.
    """
    global game

    try:
        game.keys_down.add(key)
    except Exception:
        pass

    # Track SHIFT based on uppercase keys (no glutGetModifiers)
    try:
        game.shift_down = any(k in (b"W", b"A", b"S", b"D") for k in getattr(game, "keys_down", set()))
    except Exception:
        game.shift_down = key in (b"W", b"A", b"S", b"D")

    if game.state == STATE_START:
        if key == b"\x1b":  # ESC
            # Exit via Python's sys.exit instead of glutLeaveMainLoop
            import sys
            sys.exit(0)

        if game.editing_name:
            if key in (b"\r", b"\n"):
                game.editing_name = False
                return
            if key == b"\x08":  # backspace
                game.player_name = game.player_name[:-1]
                if not game.player_name:
                    game.player_name = "Player"
                return
            if 32 <= key[0] <= 126:
                ch = chr(key[0])
                if ch.isalnum() or ch in (" ", "_", "-"):
                    if game.player_name == "Player" and len(game.player_name) == 6:
                        # allow overwriting default quickly
                        pass
                    if len(game.player_name) < 14:
                        if game.player_name == "Player" and not any(
                            c.isdigit() or c.isalpha() for c in game.player_name[6:]
                        ):
                            # keep simple: append
                            game.player_name = (
                                game.player_name if game.player_name != "Player" else ""
                            ) + ch
                        else:
                            game.player_name += ch
                return

    # Global controls
    if key == b"q" or key == b"Q":
        # Exit via Python's sys.exit instead of glutLeaveMainLoop
        import sys
        sys.exit(0)

    # Toggle text visibility in-game
    if key == b"z" or key == b"Z":
        game.hide_text = not getattr(game, "hide_text", False)
        return

    # Toggle mountains
    if key == b"m" or key == b"M":
        game.show_mountains = not getattr(game, "show_mountains", True)
        return

    # Bird's-eye toggle
    if key == b"b" or key == b"B":
        game.bird_eye = not getattr(game, "bird_eye", False)
        if game.bird_eye:
            # Make modes exclusive
            game.free_camera = False
            game.bird_pan_x = 0.0
            game.bird_pan_y = 0.0
        else:
            # Back to chase cam
            try:
                game._camera_snap_to_player()
            except Exception:
                pass
        return

    # Bird camera "amplitude" (height) cycle
    if key == b"g" or key == b"G":
        if getattr(game, "bird_eye", False):
            game.bird_cam_i = (int(getattr(game, "bird_cam_i", 0)) + 1) % len(
                BIRD_CAM_HEIGHTS
            )
        return

    # Free camera toggle
    if key == b"f" or key == b"F":
        game.free_camera = not game.free_camera
        if game.free_camera:
            # Make modes exclusive
            game.bird_eye = False
        if not game.free_camera:
            # Return to chase camera
            try:
                game._camera_snap_to_player()
            except Exception:
                pass
        return

    if game.state in (STATE_RACE, STATE_PAUSED, STATE_BOSS):
        # Record key press timestamp for held-key simulation
        if key in (b"w", b"W", b"a", b"A", b"s", b"S", b"d", b"D"):
            game.key_press_time[key] = now_s()
            # Don't return - allow other processing to continue
    
    if game.state in (STATE_RACE, STATE_PAUSED):
        if key == b"p" or key == b"P":
            if game.state == STATE_RACE:
                # Freeze timer display while paused
                try:
                    if game.finish_time_s is not None:
                        game.pause_frozen_time_s = float(game.finish_time_s)
                    elif game.race_started_t is not None:
                        game.pause_frozen_time_s = now_s() - float(game.race_started_t)
                    else:
                        game.pause_frozen_time_s = None
                except Exception:
                    game.pause_frozen_time_s = None
                game.state = STATE_PAUSED
            else:
                # Resume timer from where it was frozen
                try:
                    if (
                        game.finish_time_s is None
                        and game.pause_frozen_time_s is not None
                    ):
                        game.race_started_t = now_s() - float(game.pause_frozen_time_s)
                except Exception:
                    pass
                game.state = STATE_RACE
            return
        if key == b"r" or key == b"R":
            game.reset_race()
            game.start_race()
            return
        if key == b"e" or key == b"E":
            game.state = STATE_FINISH
            if game.finish_time_s is None:
                game.finish_time_s = 0.0
            return
        
        # Nitro with N key during race
        if key == b"n" or key == b"N":
            if not game.race_nitro_active:
                game.race_nitro_active = True
                game.race_nitro_start_time = now_s()
            return
        
        # Ectoplasm gun during race at night (SPACE key)
        if (key == b" " and game.weather == WEATHER_NIGHT):
            fire_ectoplasm_gun(game)
            return
        
        # Use items from inventory (keys 1, 2, 3)
        if key == b"1" and len(game.player_inventory) > 0:
            game.use_item(game.player_inventory[0])
            return
        elif key == b"2" and len(game.player_inventory) > 1:
            game.use_item(game.player_inventory[1])
            return
        elif key == b"3" and len(game.player_inventory) > 2:
            game.use_item(game.player_inventory[2])
            return

    # Open world controls
    if game.state == STATE_OPEN_WORLD:
        if key == b"\x1b":  # ESC - return to menu
            game.state = STATE_START
            return
        
        # Check if player is near a city to start a race
        if key in (b"\r", b"\n"):  # ENTER
            for city in game.open_world_cities:
                dist = math.sqrt((game.open_world_x - city['x'])**2 + (game.open_world_y - city['y'])**2)
                if dist < city['radius']:
                    # Start a race in this city
                    game.start_race()
                    return
            return

    # Boss battle mode controls
    if game.state == STATE_BOSS:
        # Fire gun with space bar
        if key == b" ":
            if game.boss_gun_ammo > 0 and game.boss_gun_cooldown <= 0:
                fire_boss_gun(game)
            return
        
        # Nitro with N key
        if key == b"n" or key == b"N":
            if not game.boss_nitro_active:
                game.boss_nitro_active = True
                game.boss_nitro_start_time = now_s()
            return
        
        # Use items from inventory (keys 1, 2, 3)
        if key == b"1" and len(game.player_inventory) > 0:
            game.use_item(game.player_inventory[0])
            return
        elif key == b"2" and len(game.player_inventory) > 1:
            game.use_item(game.player_inventory[1])
            return
        elif key == b"3" and len(game.player_inventory) > 2:
            game.use_item(game.player_inventory[2])
            return
        
        # Handle victory/defeat screens
        if getattr(game, 'boss_victory', False):
            if key in (b"\r", b"\n"):  # Enter - go to next track or game won
                next_track_index = game.track_index + 1
                if next_track_index < len(game.track_options):
                    # Advance to next track
                    game.track_index = next_track_index
                    game.start_race()
                else:
                    # All tracks completed - game won!
                    game.state = STATE_GAME_WON
                return
            if key == b"\x1b":  # ESC - return to menu
                game.track_index = 0  # Reset to first track
                game.state = STATE_START
                return
        
        if getattr(game, 'boss_defeat', False):
            if key in (b"\r", b"\n"):  # Enter - retry current track's race
                game.start_race()
                return
            if key == b"\x1b":  # ESC - return to menu
                game.track_index = 0  # Reset to first track
                game.state = STATE_START
                return
    
    # Game won state controls
    if game.state == STATE_GAME_WON:
        if key in (b"\r", b"\n", b"\x1b", b" "):  # Any key returns to menu
            game.track_index = 0  # Reset to first track
            game.state = STATE_START
            return

    # No need to track in separate logic - already handled above for WASD keys


def special_key_listener(key, x, y):
    """
    Handles special key inputs (arrow keys) for adjusting the camera angle and height.
    Uses timestamp-based tracking for compatibility.
    """
    global game

    try:
        game.special_keys_down.add(key)
    except Exception:
        pass
    
    # Record last press timestamp for this special key
    game.special_last_press[key] = now_s()


def keyboardupfunch(key, x, y):
    """Keyboard key release handler (GLUT KeyboardUp)."""
    global game
    try:
        game.keys_down.discard(key)
    except Exception:
        pass

    # Clear held-key state/timestamp so movement stops immediately on release.
    try:
        if key in (b"a", b"A"):
            game.key_press_time.pop(b"a", None)
            game.key_press_time.pop(b"A", None)
            game.keys_down.discard(b"a")
            game.keys_down.discard(b"A")
        elif key in (b"d", b"D"):
            game.key_press_time.pop(b"d", None)
            game.key_press_time.pop(b"D", None)
            game.keys_down.discard(b"d")
            game.keys_down.discard(b"D")
        elif key in (b"s", b"S"):
            game.key_press_time.pop(b"s", None)
            game.key_press_time.pop(b"S", None)
            game.keys_down.discard(b"s")
            game.keys_down.discard(b"S")
        elif key in (b"w", b"W"):
            game.key_press_time.pop(b"w", None)
            game.key_press_time.pop(b"W", None)
            game.keys_down.discard(b"w")
            game.keys_down.discard(b"W")
    except Exception:
        pass

    # Recompute SHIFT approximation.
    try:
        game.shift_down = any(k in (b"W", b"A", b"S", b"D") for k in getattr(game, "keys_down", set()))
    except Exception:
        game.shift_down = False


def specialupfunc(key, x, y):
    """Special key release handler (GLUT SpecialUp)."""
    global game
    try:
        game.special_keys_down.discard(key)
        game.special_last_press.pop(key, None)
    except Exception:
        pass


def mouse_listener(button, state, x, y):
    """
    Handles mouse inputs for firing bullets (left click) and toggling camera mode (right click).
    """
    global game
    if state != GLUT_DOWN:
        return

    mx, my = x, (WIN_H - y)

    if game.state == STATE_START:
        if button == GLUT_LEFT_BUTTON:
            if rectangle_contains(mx, my, game.ui["start_play"]):
                game.editing_name = False
                game.start_race()
                return
            if rectangle_contains(mx, my, game.ui["start_open_world"]):
                game.editing_name = False
                game.state = STATE_OPEN_WORLD
                return
            if rectangle_contains(mx, my, game.ui["start_exit"]):
                glutLeaveMainLoop()
            if rectangle_contains(mx, my, game.ui["name_box"]):
                game.editing_name = True
                if game.player_name == "Player":
                    game.player_name = ""
                return

            if rectangle_contains(mx, my, game.ui["laps_left"]):
                game.laps_setting = (
                    1 if game.laps_setting >= 9 else (game.laps_setting + 1)
                )
                return
            if rectangle_contains(mx, my, game.ui["laps_right"]):
                game.laps_setting = (
                    9 if game.laps_setting <= 1 else (game.laps_setting - 1)
                )
                return

            if rectangle_contains(mx, my, game.ui["track_left"]):
                game.track_index = (game.track_index - 1) % len(game.track_options)
                try:
                    game.difficulty = str(
                        game.track_options[game.track_index].get(
                            "difficulty", game.difficulty
                        )
                    )
                except Exception:
                    pass
                return
            if rectangle_contains(mx, my, game.ui["track_right"]):
                game.track_index = (game.track_index + 1) % len(game.track_options)
                try:
                    game.difficulty = str(
                        game.track_options[game.track_index].get(
                            "difficulty", game.difficulty
                        )
                    )
                except Exception:
                    pass
                return

            if rectangle_contains(mx, my, game.ui["weather_left"]):
                game.weather_index = (game.weather_index - 1) % len(
                    game.weather_options
                )
                return
            if rectangle_contains(mx, my, game.ui["weather_right"]):
                game.weather_index = (game.weather_index + 1) % len(
                    game.weather_options
                )
                return

            for i, r in enumerate(game.ui["color_boxes"]):
                if rectangle_contains(mx, my, r):
                    game.kart_color = game.palette[i]
                    return

            for i, r in enumerate(game.ui["cat_color_boxes"]):
                if rectangle_contains(mx, my, r):
                    game.cat_fur_color = game.cat_fur_palette[i]
                    return

    elif game.state in (STATE_RACE, STATE_PAUSED):
        if button == GLUT_LEFT_BUTTON:
            if rectangle_contains(mx, my, game.ui["race_pause"]):
                game.state = STATE_PAUSED if game.state == STATE_RACE else STATE_RACE
                return
            if rectangle_contains(mx, my, game.ui["race_restart"]):
                game.start_race()
                return
            if rectangle_contains(mx, my, game.ui["race_end"]):
                game.end_to_start()
                return

    elif game.state == STATE_FINISH:
        if button == GLUT_LEFT_BUTTON and rectangle_contains(mx, my, game.ui["finish_back"]):
            game.end_to_start()
            return


# CAMERA SETUP

def setup_camera():
    """
    Configures the camera's projection and view settings.
    Uses a perspective projection and positions the camera to look at the target.
    """
    glMatrixMode(GL_PROJECTION)  # Switch to projection matrix mode
    glLoadIdentity()  # Reset the projection matrix
    # Set up a perspective projection (field of view, aspect ratio, near clip, far clip)
   
    gluPerspective(fovY, WIN_W / WIN_H, 15.0, 250000.0)
    glMatrixMode(GL_MODELVIEW)  # Switch to model-view matrix mode
    glLoadIdentity()  # Reset the model-view matrix

    # Third-person camera
    if game.state in (STATE_RACE, STATE_PAUSED, STATE_FINISH):
        if getattr(game, "bird_eye", False):
            cx = game.kart_x + float(getattr(game, "bird_pan_x", 0.0))
            cy = game.kart_y + float(getattr(game, "bird_pan_y", 0.0))
            desired_x = cx
            desired_y = cy
            desired_z = float(
                BIRD_CAM_HEIGHTS[
                    int(getattr(game, "bird_cam_i", 0)) % len(BIRD_CAM_HEIGHTS)
                ]
            )
            k = 0.16
            game.cam_x += (desired_x - game.cam_x) * k
            game.cam_y += (desired_y - game.cam_y) * k
            game.cam_z += (desired_z - game.cam_z) * k

            # Look straight down
            gluLookAt(game.cam_x, game.cam_y, game.cam_z, cx, cy, 0, 0, 1, 0)
            return

        if not getattr(game, "free_camera", False):
            ang = math.radians(game.kart_angle)
            fx, fy = math.cos(ang), math.sin(ang)
            desired_x = game.kart_x - fx * 240
            desired_y = game.kart_y - fy * 240
            desired_z = 170
            # Smooth
            k = 0.12
            game.cam_x += (desired_x - game.cam_x) * k
            game.cam_y += (desired_y - game.cam_y) * k
            game.cam_z += (desired_z - game.cam_z) * k
        # In free mode, keep current cam position but still look at the kart
        gluLookAt(
            game.cam_x, game.cam_y, game.cam_z, game.kart_x, game.kart_y, 25, 0, 0, 1
        )
    else:
        if getattr(game, "free_camera", False):
            gluLookAt(game.cam_x, game.cam_y, game.cam_z, 0, 0, 0, 0, 0, 1)
        else:
            x, y, z = camera_pos
            gluLookAt(x, y, z, 0, 0, 0, 0, 0, 1)


def draw_text_world(x, y, z, text, font=GLUT_BITMAP_HELVETICA_18):

    return


def draw_start_finish_line(start_x, start_y, t_x, t_y, n_x, n_y, half_width):
    # Checker line perpendicular to track 
    length = 44.0
    a_x = start_x - t_x * (length * 0.5)
    a_y = start_y - t_y * (length * 0.5)
    b_x = start_x + t_x * (length * 0.5)
    b_y = start_y + t_y * (length * 0.5)

    # Split across width into tiles
    tiles = 10
    step = (half_width * 2) / tiles
    for i in range(tiles):
        off0 = -half_width + i * step
        off1 = off0 + step
        col = (0.95, 0.95, 0.95) if (i % 2 == 0) else (0.05, 0.05, 0.05)
        glColor3f(col[0], col[1], col[2])
        # four corners
        p1x, p1y = a_x + n_x * off0, a_y + n_y * off0
        p2x, p2y = a_x + n_x * off1, a_y + n_y * off1
        p3x, p3y = b_x + n_x * off1, b_y + n_y * off1
        p4x, p4y = b_x + n_x * off0, b_y + n_y * off0
        glBegin(GL_QUADS)
        glVertex3f(p1x, p1y, 0.68)
        glVertex3f(p2x, p2y, 0.68)
        glVertex3f(p3x, p3y, 0.68)
        glVertex3f(p4x, p4y, 0.68)
        glEnd()

    return


# GAME LOOP & UPDATES

def idle():
    """
    Idle function that runs continuously:
    - Triggers screen redraw for real-time updates.
    """
    t = now_s()
    dt = clamp(t - game.last_t, 0.0, 0.05)
    game.last_t = t

    # Helper to check if special key is held (pressed recently)
    threshold = game.key_hold_threshold
    def special_held(k):
        try:
            if k in getattr(game, "special_keys_down", set()):
                return True
        except Exception:
            pass
        return (t - game.special_last_press.get(k, 0)) < threshold

    # Free camera debug
    if getattr(game, "free_camera", False):
        fast = FREE_CAM_FAST_MULT if getattr(game, "shift_down", False) else 1.0
        sp = FREE_CAM_SPEED * fast
        vz = FREE_CAM_VERTICAL_SPEED * fast
        if special_held(GLUT_KEY_LEFT):
            game.cam_x -= sp * dt
        if special_held(GLUT_KEY_RIGHT):
            game.cam_x += sp * dt
        if special_held(GLUT_KEY_UP):
            game.cam_y += sp * dt
        if special_held(GLUT_KEY_DOWN):
            game.cam_y -= sp * dt
        if special_held(GLUT_KEY_PAGE_UP):
            game.cam_z += vz * dt
        if special_held(GLUT_KEY_PAGE_DOWN):
            game.cam_z -= vz * dt

    # Bird-eye pan
    if getattr(game, "bird_eye", False):
        sp = BIRD_PAN_SPEED
        if special_held(GLUT_KEY_LEFT):
            game.bird_pan_x -= sp * dt
        if special_held(GLUT_KEY_RIGHT):
            game.bird_pan_x += sp * dt

    game.update(dt)
    glutPostRedisplay()


# TRACK & WORLD RENDERING

def draw_track(track_points, width):
    
    if not track_points or len(track_points) < 3:
        return

    n = len(track_points)

    def strip_points(half_w):
        out = []
        for i in range(n):
            px, py = track_points[(i - 1) % n]
            cx, cy = track_points[i]
            nxp, nyp = track_points[(i + 1) % n]
            tx, ty = (nxp - px), (nyp - py)
            d = length2(tx, ty)
            if d <= 1e-6:
                tx, ty = 1.0, 0.0
            else:
                tx, ty = tx / d, ty / d
            nxv, nyv = -ty, tx
            out.append(
                (
                    cx + nxv * half_w,
                    cy + nyv * half_w,
                    cx - nxv * half_w,
                    cy - nyv * half_w,
                )
            )
        return out

    curb = strip_points(width + 18.0)
    road = strip_points(width)

    # curb 
    glColor3f(0.95, 0.35, 0.55)
    glBegin(GL_TRIANGLES)
    for i in range(n):
        l0x, l0y, r0x, r0y = curb[i]
        l1x, l1y, r1x, r1y = curb[(i + 1) % n]
        z = 0.00
        glVertex3f(l0x, l0y, z)
        glVertex3f(r0x, r0y, z)
        glVertex3f(l1x, l1y, z)
        glVertex3f(r0x, r0y, z)
        glVertex3f(r1x, r1y, z)
        glVertex3f(l1x, l1y, z)
    glEnd()

    # road (brighten at night for visibility)
    is_night = (game.weather == WEATHER_NIGHT)
    road_color = (0.35, 0.35, 0.40) if is_night else (0.12, 0.12, 0.15)
    glColor3f(road_color[0], road_color[1], road_color[2])
    glBegin(GL_TRIANGLES)
    for i in range(n):
        l0x, l0y, r0x, r0y = road[i]
        l1x, l1y, r1x, r1y = road[(i + 1) % n]
        z = 0.40
        glVertex3f(l0x, l0y, z)
        glVertex3f(r0x, r0y, z)
        glVertex3f(l1x, l1y, z)
        glVertex3f(r0x, r0y, z)
        glVertex3f(r1x, r1y, z)
        glVertex3f(l1x, l1y, z)
    glEnd()

    
    dash_half_thickness = 7.0
    glColor3f(0.95, 0.95, 0.35)
    glBegin(GL_QUADS)
    for i in range(0, n, 2):
        ax, ay = track_points[i]
        bx, by = track_points[(i + 1) % n]
        dx = bx - ax
        dy = by - ay
        d = length2(dx, dy)
        if d <= 1e-6:
            continue
        # normal to the segment
        nx = -dy / d
        ny = dx / d
        p1x, p1y = ax + nx * dash_half_thickness, ay + ny * dash_half_thickness
        p2x, p2y = ax - nx * dash_half_thickness, ay - ny * dash_half_thickness
        p3x, p3y = bx - nx * dash_half_thickness, by - ny * dash_half_thickness
        p4x, p4y = bx + nx * dash_half_thickness, by + ny * dash_half_thickness
        z = 0.56
        glVertex3f(p1x, p1y, z)
        glVertex3f(p2x, p2y, z)
        glVertex3f(p3x, p3y, z)
        glVertex3f(p4x, p4y, z)
    glEnd()


def draw_kart(x, y, angle_deg, color, shield_on=False, cat_fur_rgb=CAT_FUR_DEFAULT, boost_on=False):
    # Chassis + seat + nose + wheels
    glPushMatrix()
    glTranslatef(x, y, 10)
    glRotatef(angle_deg + KART_MODEL_YAW_OFFSET_DEG, 0, 0, 1)

    # Main chassis
    glPushMatrix()
    glColor3f(color[0], color[1], color[2])
    glScalef(1.2, 1.9, 0.45)
    glutSolidCube(28)
    glPopMatrix()

    # Front nose/bumper
    glPushMatrix()
    glTranslatef(0, 22, 2)
    glColor3f(color[0] * 0.9, color[1] * 0.9, color[2] * 0.9)
    glScalef(1.0, 0.7, 0.35)
    glutSolidCube(26)
    glPopMatrix()

    # Seat
    glPushMatrix()
    glTranslatef(0, -8, 10)
    glColor3f(0.12, 0.12, 0.15)
    glScalef(0.8, 0.9, 0.7)
    glutSolidCube(18)
    glPopMatrix()

    # Cat rider
    glPushMatrix()
    glTranslatef(0, -8, 22)

    # body
    glPushMatrix()
    glTranslatef(0, -3, -4)
    glColor3f(0.90, 0.25, 0.35)
    glScalef(0.55, 0.45, 0.55)
    glutSolidCube(16)
    glPopMatrix()

    # head
    glPushMatrix()
    glTranslatef(0, 2, 6)
    glColor3f(cat_fur_rgb[0], cat_fur_rgb[1], cat_fur_rgb[2])
    quad_head = gluNewQuadric()
    gluSphere(quad_head, 6.5, 12, 12)

    # ears
    glColor3f(cat_fur_rgb[0], cat_fur_rgb[1], cat_fur_rgb[2])
    glPushMatrix()
    glTranslatef(3.0, 1.2, 6.4)
    glRotatef(-18, 0, 1, 0)
    quad_ear = gluNewQuadric()
    gluCylinder(quad_ear, 1.6, 0.0, 3.2, 10, 2)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(-3.0, 1.2, 6.4)
    glRotatef(18, 0, 1, 0)
    quad_ear2 = gluNewQuadric()
    gluCylinder(quad_ear2, 1.6, 0.0, 3.2, 10, 2)
    glPopMatrix()
    glPopMatrix()  # head

    glPopMatrix()  # cat group

    # Wheels (cylinders)
    WHEEL_R = 8.5
    WHEEL_LEN = 7.0

    def wheel(wx, wy):
        glPushMatrix()
        glTranslatef(wx, wy, 4)
        glRotatef(90, 0, 1, 0)
        glColor3f(0.08, 0.08, 0.10)
        quad_w = gluNewQuadric()

        slices = 14
        gluCylinder(quad_w, WHEEL_R, WHEEL_R, WHEEL_LEN, slices, 2)

        # End caps so the wheels are solid
        def cap(z):
            glBegin(GL_TRIANGLES)
            seg = max(3, int(slices))
            for i in range(seg):
                a0 = (i / seg) * math.tau
                a1 = ((i + 1) / seg) * math.tau
                x0, y0 = math.cos(a0) * WHEEL_R, math.sin(a0) * WHEEL_R
                x1, y1 = math.cos(a1) * WHEEL_R, math.sin(a1) * WHEEL_R

                glVertex3f(0.0, 0.0, z)
                glVertex3f(x0, y0, z)
                glVertex3f(x1, y1, z)

                glVertex3f(0.0, 0.0, z)
                glVertex3f(x1, y1, z)
                glVertex3f(x0, y0, z)
            glEnd()

        cap(0.0)
        cap(WHEEL_LEN)
        glPopMatrix()

    wheel(-28, -16)
    wheel(20, -16)
    wheel(-28, 16)
    wheel(20, 16)

    glPopMatrix()  # kart root

    # Shield: draw a blue polygon in front of the kart using only quads and triangles
    if shield_on:
        glPushMatrix()
        # Position shield in front of kart (relative to kart orientation)
        glTranslatef(x, y, 30)  # In front of kart, above ground
        glRotatef(angle_deg + KART_MODEL_YAW_OFFSET_DEG, 0, 0, 1)
        glTranslatef(0, 40, 0)  # Move shield forward from kart
        glColor3f(0.3, 0.6, 1.0)  # Light blue shield
        # Draw a simple convex shield shape (hexagon with a quad center)
        glBegin(GL_QUADS)
        glVertex3f(-18, -5, 0)
        glVertex3f(18, -5, 0)
        glVertex3f(18, 5, 0)
        glVertex3f(-18, 5, 0)
        glEnd()
        glBegin(GL_TRIANGLES)
        # Top triangle
        glVertex3f(-18, 5, 0)
        glVertex3f(18, 5, 0)
        glVertex3f(0, 18, 0)
        # Bottom left triangle
        glVertex3f(-18, -5, 0)
        glVertex3f(-8, -18, 0)
        glVertex3f(0, -5, 0)
        # Bottom right triangle
        glVertex3f(18, -5, 0)
        glVertex3f(8, -18, 0)
        glVertex3f(0, -5, 0)
        glEnd()
        glPopMatrix()
    
    # Boost glow effect
    if boost_on:
        glPushMatrix()
        glTranslatef(x, y, 5)
        glColor3f(1.0, 0.6, 0.0)
        quad = gluNewQuadric()
        gluSphere(quad, 45, 12, 12)
        glPopMatrix()


def draw_headlights(x, y, angle_deg):
    """Draw headlights from the kart during night."""
    angle_rad = math.radians(angle_deg + KART_MODEL_YAW_OFFSET_DEG)
    
    # Light beam direction (forward from kart)
    light_dx = math.cos(angle_rad)
    light_dy = math.sin(angle_rad)
    
    # Perpendicular direction for offset
    perp_dx = -math.sin(angle_rad)
    perp_dy = math.cos(angle_rad)
    
    # Start position ahead of kart
    start_offset = 50
    beam_start_x = x + light_dx * start_offset
    beam_start_y = y + light_dy * start_offset
    beam_start_z = 5
    
    # Enable blending for transparent light
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glDisable(GL_DEPTH_TEST)
    
    # Draw two light beams (left and right)
    glColor4f(1.0, 1.0, 0.8, 0.2)
    for side_offset in [-15, 15]:
        # Offset to the side
        offset_x = perp_dx * side_offset
        offset_y = perp_dy * side_offset
        
        # Beam triangle
        glBegin(GL_TRIANGLES)
        # Origin point (at kart front)
        glVertex3f(beam_start_x + offset_x, beam_start_y + offset_y, beam_start_z)
        # End point (far ahead, spread out)
        glVertex3f(beam_start_x + offset_x + light_dx * 400 + perp_dx * 80, 
                   beam_start_y + offset_y + light_dy * 400 + perp_dy * 80, beam_start_z)
        glVertex3f(beam_start_x + offset_x + light_dx * 400 - perp_dx * 80, 
                   beam_start_y + offset_y + light_dy * 400 - perp_dy * 80, beam_start_z)
        glEnd()
    
    glEnable(GL_DEPTH_TEST)
    glDisable(GL_BLEND)


def draw_ghosts(ghosts):
    """Draw ethereal ghosts."""
    for ghost in ghosts:
        bob_y = ghost['y'] + math.sin(ghost['bob']) * 10
        
        # Ghost body
        glPushMatrix()
        glTranslatef(ghost['x'], bob_y, 0)
        glColor4f(0.8, 0.8, 1.0, 0.6)
        glutSolidSphere(18, 8, 8)
        glPopMatrix()
        
        # Left eye
        glPushMatrix()
        glTranslatef(ghost['x'] - 8, bob_y + 5, 10)
        glColor4f(0.2, 0.2, 0.5, 0.8)
        glutSolidSphere(3, 4, 4)
        glPopMatrix()
        
        # Right eye
        glPushMatrix()
        glTranslatef(ghost['x'] + 8, bob_y + 5, 10)
        glColor4f(0.2, 0.2, 0.5, 0.8)
        glutSolidSphere(3, 4, 4)
        glPopMatrix()


# RACE UI & SCREENS

def draw_race_ui():
    # Buttons
    draw_ui_button(game.ui["race_pause"], "Pause")
    draw_ui_button(game.ui["race_restart"], "Restart")
    draw_ui_button(game.ui["race_end"], "End")

    # Timer (top-middle)
    elapsed_s = None
    try:
        if getattr(game, "finish_time_s", None) is not None:
            elapsed_s = float(game.finish_time_s)
        elif (
            getattr(game, "state", None) == STATE_PAUSED
            and getattr(game, "pause_frozen_time_s", None) is not None
        ):
            elapsed_s = float(game.pause_frozen_time_s)
        elif getattr(game, "race_started_t", None) is not None:
            elapsed_s = now_s() - float(game.race_started_t)
    except Exception:
        elapsed_s = None

    timer_text = f"TIME  {format_time_mmss(elapsed_s)}"
    draw_text_centered(
        WIN_W * 0.5,
        WIN_H - 44,
        timer_text,
        font=GLUT_BITMAP_TIMES_ROMAN_24,
        rgb=(1.0, 0.92, 0.35),
        shadow=True,
    )

    # Player name (shown above kart)
    draw_text(WIN_W / 2 - 60, WIN_H - 115, f"{game.player_name}")

    # Laps
    draw_text(30, WIN_H - 110, f"Laps: {game.lap_count}/{game.laps_target}")

    # Speedometer (right side, large)
    speed_kmh = int(game.kart_speed * 0.36)  # Convert to km/h (arbitrary scale)
    draw_text(WIN_W - 160, WIN_H - 110, f"Speed: {speed_kmh} km/h", rgb=(0.3, 1.0, 0.5))

    # Position/Place in race
    try:
        standings = game.standings()
        player_position = 1
        for i, row in enumerate(standings):
            if row[0] == "PLAYER":
                player_position = i + 1
                break
        total_racers = len(standings)
        if player_position == 1:
            suffix = "st"
        elif player_position == 2:
            suffix = "nd"
        elif player_position == 3:
            suffix = "rd"
        else:
            suffix = "th"
        draw_text(WIN_W - 180, WIN_H - 150, f"Place: {player_position}{suffix}/{total_racers}", 
                 rgb=(1.0, 0.85, 0.3))
    except Exception:
        pass

    # Live mini-leaderboard (top 3)
    try:
        standings = game.standings()
        draw_text(WIN_W - 160, WIN_H - 220, "Leaderboard:", rgb=(1.0, 1.0, 1.0))
        for i, row in enumerate(standings[:3]):
            typ, name, lap, s, total = row
            color = (0.3, 1.0, 0.5) if typ == "PLAYER" else (0.8, 0.8, 0.8)
            short_name = name[:8] if len(name) > 8 else name
            draw_text(WIN_W - 160, WIN_H - 250 - i * 25, f"{i+1}. {short_name}", rgb=color)
    except Exception:
        pass

    # Boss-specific UI
    if game.state == STATE_BOSS:
        # Gun ammo counter
        draw_text(30, WIN_H - 110, f"Gun Ammo: {game.boss_gun_ammo}/30", rgb=(1.0, 1.0, 0.0))
        # Nitro status
        if game.boss_nitro_active:
            elapsed = now_s() - game.boss_nitro_start_time
            remaining = game.boss_nitro_duration - elapsed
            draw_text(30, WIN_H - 140, f"NITRO: {remaining:.1f}s", rgb=(1.0, 0.4, 0.0))
        draw_text(WIN_W - 160, WIN_H - 110, "SPACE: Gun | N: Nitro", rgb=(0.8, 0.8, 0.8))
    
    # Draw inventory UI
    draw_text(30, WIN_H - 180, "Inventory (Press 1, 2, 3 to use):")
    for i in range(game.max_inventory):
        x = 30 + i * 90
        y = WIN_H - 250
        # Draw box
        draw_rectangle(x, y, 80, 60, (0.15, 0.15, 0.20), filled=True, alpha=0.9)
        draw_rectangle(x, y, 80, 60, (1, 1, 1), filled=False, alpha=0.7)
        
        # Draw item if present
        if i < len(game.player_inventory):
            item_type = game.player_inventory[i]
            if item_type == COLLECTIBLE_SHIELD:
                draw_text(x + 10, y + 35, "SHIELD", rgb=(0.3, 0.7, 1.0))
            elif item_type == COLLECTIBLE_BOOST:
                draw_text(x + 10, y + 35, "BOOST", rgb=(1.0, 0.6, 0.0))
            elif item_type == COLLECTIBLE_CANDY:
                draw_text(x + 10, y + 35, "CANDY", rgb=(1.0, 0.3, 0.6))
            draw_text(x + 30, y + 15, f"[{i+1}]", rgb=(0.8, 0.8, 0.8))


def draw_start_screen():
    draw_menu_background()

    # Bouncing centered title
    t = now_s()
    bounce = math.sin(t * 2.6) * 14.0
    wob = math.sin(t * 1.7) * 4.0

    title_x = (WIN_W * 0.5) + (wob * 1.5)
    title_y = (WIN_H - 120) + bounce
    draw_text_centered(
        title_x,
        title_y,
        "PEKOKART",
        font=GLUT_BITMAP_TIMES_ROMAN_24,
        rgb=(0.10, 0.10, 0.12),
        shadow=False,
    )
    draw_text_centered(
        title_x + 2,
        title_y - 2,
        "PEKOKART",
        font=GLUT_BITMAP_TIMES_ROMAN_24,
        rgb=(1.0, 0.92, 0.35),
        shadow=True,
    )

    # Name
    draw_text(70, WIN_H - 100, "Player Name")

    draw_rectangle(*game.ui["name_box"], rgb=(0.14, 0.14, 0.18), filled=True, alpha=0.95)
    draw_rectangle(*game.ui["name_box"], rgb=(1, 1, 1), filled=False, alpha=0.8)
    shown = game.player_name if game.player_name else "(type name)"
    draw_text(82, WIN_H - 146, shown)
    if game.editing_name:
        draw_text(82 + 10 * len(shown), WIN_H - 146, "|")

    # Difficulty
    draw_text(WIN_W - 320, WIN_H - 120, "Difficulty")
    draw_rectangle(
        WIN_W - 260, WIN_H - 180, 180, 44, (0.14, 0.14, 0.18), filled=True, alpha=0.95
    )
    draw_rectangle(WIN_W - 260, WIN_H - 180, 180, 44, (1, 1, 1), filled=False, alpha=0.8)
    draw_text(WIN_W - 236, WIN_H - 166, str(getattr(game, "difficulty", "Easy")))

    # Laps
    draw_text(MENU_LABEL_X, WIN_H - 230, "Laps")
    draw_ui_button(game.ui["laps_left"], "+")
    draw_ui_button(game.ui["laps_right"], "-")
    draw_rectangle(
        WIN_W - 260, WIN_H - 240, 180, 44, (0.14, 0.14, 0.18), filled=True, alpha=0.95
    )
    draw_rectangle(WIN_W - 260, WIN_H - 240, 180, 44, (1, 1, 1), filled=False, alpha=0.8)
    draw_text(WIN_W - 236, WIN_H - 226, str(game.laps_setting))

    # Track
    draw_text(MENU_LABEL_X, WIN_H - 290, "Track")
    draw_ui_button(game.ui["track_left"], "<")
    draw_ui_button(game.ui["track_right"], ">")
    draw_rectangle(
        WIN_W - 260, WIN_H - 300, 180, 44, (0.14, 0.14, 0.18), filled=True, alpha=0.95
    )
    draw_rectangle(WIN_W - 260, WIN_H - 300, 180, 44, (1, 1, 1), filled=False, alpha=0.8)
    draw_text(WIN_W - 252, WIN_H - 286, game.track_options[game.track_index]["name"])

    # Weather
    draw_text(MENU_LABEL_X, WIN_H - 353, "Weather")
    draw_ui_button(game.ui["weather_left"], "<")
    draw_ui_button(game.ui["weather_right"], ">")
    draw_rectangle(
        WIN_W - 260, WIN_H - 360, 180, 44, (0.14, 0.14, 0.18), filled=True, alpha=0.95
    )
    draw_rectangle(WIN_W - 260, WIN_H - 360, 180, 44, (1, 1, 1), filled=False, alpha=0.8)
    draw_text(WIN_W - 248, WIN_H - 346, game.weather_options[game.weather_index])

    # Colors
    draw_text(MENU_LABEL_X, WIN_H - 400, "Kart Color")
    for i, r in enumerate(game.ui["color_boxes"]):
        x, y, w, h = r
        col = game.palette[i]
        draw_rectangle(x, y, w, h, col, filled=True, alpha=0.95)
        outline = (1, 1, 1) if col == game.kart_color else (0.6, 0.6, 0.6)
        draw_rectangle(x, y, w, h, outline, filled=False, alpha=0.9)

    draw_text(MENU_LABEL_X, WIN_H - 460, "Cat Fur")
    for i, r in enumerate(game.ui["cat_color_boxes"]):
        x, y, w, h = r
        col = game.cat_fur_palette[i]
        draw_rectangle(x, y, w, h, col, filled=True, alpha=0.95)
        outline = (1, 1, 1) if col == game.cat_fur_color else (0.6, 0.6, 0.6)
        draw_rectangle(x, y, w, h, outline, filled=False, alpha=0.9)

    # Buttons
    draw_text(WIN_W - 220, 250, "Ready?")
    draw_ui_button(game.ui["start_open_world"], "Open World")
    draw_ui_button(game.ui["start_play"], "Play")
    draw_ui_button(game.ui["start_exit"], "Exit")

    # 3D kart preview in menu
    draw_text(80, 200, "Preview")
    preview = (80, 95, 240, 170)
    draw_rectangle(
        preview[0],
        preview[1],
        preview[2],
        preview[3],
        (0.10, 0.10, 0.12),
        filled=True,
        alpha=0.65,
    )
    draw_rectangle(
        preview[0],
        preview[1],
        preview[2],
        preview[3],
        (1, 1, 1),
        filled=False,
        alpha=0.55,
    )

    def _render_preview_3d():

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluOrtho2D(0, 1, 0, 1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glBegin(GL_QUADS)
        glColor3f(0.30, 0.60, 0.95)
        glVertex3f(0, 1, 0.0)
        glVertex3f(1, 1, 0.0)
        glColor3f(0.80, 0.93, 1.00)
        glVertex3f(1, 0, 0.0)
        glVertex3f(0, 0, 0.0)
        glEnd()
        glEnable(GL_DEPTH_TEST)
        glClear(GL_DEPTH_BUFFER_BIT)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        gluPerspective(35, preview[2] / preview[3], 0.1, 2000)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(70, -130, 95, 0, 0, 18, 0, 0, 1)

        draw_world_rectangle(-2200, -2200, -6.0, 4400, 4400, (0.18, 0.55, 0.22))
        rot = (now_s() * 35.0) % 360.0
        draw_kart(
            0, 0, rot, game.kart_color, shield_on=False, cat_fur_rgb=game.cat_fur_color
        )

        glDisable(GL_DEPTH_TEST)

    with_viewport(preview[0], preview[1], preview[2], preview[3], _render_preview_3d)

    # Track map preview (selected track)

    map_rect = (80, 20, 240, 64)
    draw_rectangle(
        map_rect[0],
        map_rect[1],
        map_rect[2],
        map_rect[3],
        (0.10, 0.10, 0.12),
        filled=True,
        alpha=0.55,
    )
    draw_rectangle(
        map_rect[0],
        map_rect[1],
        map_rect[2],
        map_rect[3],
        (1, 1, 1),
        filled=False,
        alpha=0.45,
    )
    try:
        opt = game.track_options[game.track_index]
        key = (
            game.track_index,
            opt.get("kind", "circuit"),
            opt.get("n"),
            opt.get("a"),
            opt.get("b"),
            opt.get("seed"),
            opt.get("wobble", 1.0),
            opt.get("amp"),
            opt.get("freq"),
            opt.get("width"),
            opt.get("key"),
        )
        pts = game._menu_track_cache.get(key)
        if pts is None:
            pts = game._make_track_points(opt)
            game._menu_track_cache[key] = pts
        draw_track_minimap(map_rect, pts)
    except Exception:
        pass


def draw_background_mountains_and_trees():
    # Simple distant mountains + trees around the perimeter
    # Brighten at night for visibility
    is_night = (game.weather == WEATHER_NIGHT)

    if getattr(game, "show_mountains", True):
        # Mountains ring
        mountain_color = (0.50, 0.55, 0.70) if is_night else (0.35, 0.45, 0.62)
        glColor3f(mountain_color[0], mountain_color[1], mountain_color[2])
        ring = WORLD_HALF * 0.95
        segments = 57
        ridge = ring + 120
        glBegin(GL_TRIANGLES)
        for i in range(segments):
            i0 = i
            i1 = (i + 1) % segments

            a0 = (i0 / segments) * math.tau
            a1 = (i1 / segments) * math.tau

            h0 = 220 + 90 * math.sin(i0 * 0.9)
            h1 = 220 + 90 * math.sin(i1 * 0.9)

            xb0, yb0 = math.cos(a0) * ring, math.sin(a0) * ring
            xb1, yb1 = math.cos(a1) * ring, math.sin(a1) * ring
            xr0, yr0 = math.cos(a0) * ridge, math.sin(a0) * ridge
            xr1, yr1 = math.cos(a1) * ridge, math.sin(a1) * ridge

            # Two triangles forming a quad between base ring and ridge ring.
            # This produces one continuous connected mountain band.
            glVertex3f(xb0, yb0, 0.0)
            glVertex3f(xb1, yb1, 0.0)
            glVertex3f(xr0, yr0, h0)

            glVertex3f(xr0, yr0, h0)
            glVertex3f(xb1, yb1, 0.0)
            glVertex3f(xr1, yr1, h1)
        glEnd()

    # Trees
    if not hasattr(game, "bg_trees"):
        return
    trunk_color = (0.55, 0.35, 0.25) if is_night else (0.45, 0.25, 0.15)
    canopy_color = (0.25, 0.55, 0.30) if is_night else (0.10, 0.45, 0.18)
    for x, y, h in game.bg_trees:
        glPushMatrix()
        glTranslatef(x, y, 0.0)
        # trunk
        glColor3f(trunk_color[0], trunk_color[1], trunk_color[2])
        quad = gluNewQuadric()
        glPushMatrix()
        glTranslatef(0, 0, 0)
        gluCylinder(quad, 6.0, 4.0, h * 0.35, 10, 2)
        glPopMatrix()
        # canopy
        glTranslatef(0, 0, h * 0.35)
        glColor3f(canopy_color[0], canopy_color[1], canopy_color[2])
        quad_can = gluNewQuadric()
        gluCylinder(quad_can, 26.0, 0.0, h * 0.55, 12, 2)
        glTranslatef(0, 0, h * 0.25)
        quad_can2 = gluNewQuadric()
        gluCylinder(quad_can2, 20.0, 0.0, h * 0.40, 12, 2)
        glPopMatrix()


def draw_finish_screen():
    draw_rectangle(0, 0, WIN_W, WIN_H, (0.06, 0.06, 0.08), filled=True, alpha=1.0)
    draw_text_centered(
        WIN_W / 2, WIN_H - 60, "Race Finished!",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.92, 0.35), shadow=True
    )

    # Show time taken
    if game.finish_time_s is not None:
        time_text = f"Time: {format_time_mmss(game.finish_time_s)}"
        draw_text_centered(
            WIN_W / 2, WIN_H - 110, time_text,
            font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(0.9, 0.9, 1.0), shadow=True
        )

    # If player is in 1st place, show animated 3D-style win text
    player_first = False
    try:
        rows = game.standings()
        player_first = len(rows) > 0 and rows[0][0] == "PLAYER"
    except Exception:
        player_first = False

    if player_first:
        t = now_s()
        bounce = math.sin(t * 3.2) * 18.0
        wob = math.sin(t * 2.1) * 5.0
        scale = 0.26 + 0.02 * math.sin(t * 4.1)
        glPushMatrix()
        glTranslatef(WIN_W * 0.5, WIN_H - 260 + bounce, 0)
        glRotatef(wob, 0, 0, 1)
        draw_stroke_text(
            0, 0, "YOU WIN!", scale=scale, rgb=(1.0, 0.90, 0.25), center=True
        )
        glPopMatrix()
    
    # Additional stats
    if game.finish_time_s is not None:
        st = stars_for_time(game.finish_time_s)
        draw_text(60, WIN_H - 160, f"Stars: {st} ({st}/3)")
        best = load_high_score()
        if best is not None:
            draw_text(60, WIN_H - 200, f"Best: {format_time_mmss(best)}")
    
    draw_ui_button(game.ui["finish_back"], "Back to Start")


def show_screen():
    """
    Display function to render the game scene:
    - Clears the screen and sets up the camera.
    - Draws everything of the screen
    """
    if game.state == STATE_RACE and game.race_countdown_start is not None:
        print(f"[DEBUG RENDER] Race state, countdown active, weather={game.weather}")
    
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glViewport(0, 0, WIN_W, WIN_H)

    # Pure 2D for start/finish/boss/game_won screens (avoid camera/depth issues)
    if game.state in (STATE_START, STATE_FINISH, STATE_GAME_WON):
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluOrtho2D(0, WIN_W, 0, WIN_H)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        if game.state == STATE_START:
            draw_start_screen()
        elif game.state == STATE_GAME_WON:
            draw_game_won_screen()
        else:
            draw_finish_screen()
        glutSwapBuffers()
        return
    
    # Boss battle uses its own 3D setup
    if game.state == STATE_BOSS:
        draw_boss_battle_screen()
        glutSwapBuffers()
        return
    
    # Open world uses its own 3D setup
    if game.state == STATE_OPEN_WORLD:
        draw_open_world_screen()
        glutSwapBuffers()
        return

    # Sky backdrop first (weather-aware)
    draw_sky(game.weather)

    setup_camera()

    # World (race/pause/finish)
    if game.state in (STATE_RACE, STATE_PAUSED, STATE_FINISH):
        # Distant background props
        draw_background_mountains_and_trees()

        # Ground (separate Z to avoid z-fighting)
        # Brighten at night for visibility
        is_night = (game.weather == WEATHER_NIGHT)
        ground_color = (0.35, 0.55, 0.35) if is_night else (0.15, 0.55, 0.22)
        draw_world_rectangle(
            -WORLD_HALF,
            -WORLD_HALF,
            -6.0,
            WORLD_HALF * 2,
            WORLD_HALF * 2,
            ground_color,
        )

        # Track
        draw_track(game.track, game.track_width)

        # Start/Finish marker
        draw_start_finish_line(
            game.start_x,
            game.start_y,
            game.start_tx,
            game.start_ty,
            game.start_nx,
            game.start_ny,
            game.track_width,
        )
        
        # Draw collectibles on track
        draw_collectibles()
        
        # Draw candy projectiles
        draw_candy_projectiles()

        # AI opponents
        try:
            for bot in getattr(game, "bots", []) or []:
                draw_kart(
                    float(bot.get("x", 0.0)),
                    float(bot.get("y", 0.0)),
                    float(bot.get("angle", 0.0)),
                    bot.get("color", (0.8, 0.8, 0.8)),
                    shield_on=False,
                    cat_fur_rgb=CAT_FUR_DEFAULT,
                    boost_on=False,
                )
        except Exception:
            pass

        # Player
        draw_kart(
            game.kart_x,
            game.kart_y,
            game.kart_angle,
            game.kart_color,
            shield_on=game.shield_active,
            cat_fur_rgb=game.cat_fur_color,
            boost_on=False,
        )
        
        # Draw headlights at night
        if game.weather == WEATHER_NIGHT:
            draw_headlights(game.kart_x, game.kart_y, game.kart_angle)
        
        # Draw ghosts at night
        if game.weather == WEATHER_NIGHT:
            draw_ghosts(game.race_ghosts)
        
        # Draw ectoplasm bullets
        if game.weather == WEATHER_NIGHT:
            glColor3f(0.0, 1.0, 0.5)
            for bullet in game.ectoplasm_bullets:
                glPushMatrix()
                glTranslatef(bullet['x'], bullet['y'], 0)
                glutSolidSphere(6, 8, 8)
                glPopMatrix()
        
        # Draw race nitro particles
        for particle in game.race_nitro_particles:
            glPushMatrix()
            glTranslatef(particle['x'], particle['y'], 0)
            alpha = 1.0 - (particle['lifetime'] / particle['max_lifetime'])
            glColor3f(1.0, 0.6 * alpha, 0.1 * alpha)
            glutSolidSphere(4, 6, 6)
            glPopMatrix()
        
        # Draw floating boost above player if in inventory
        draw_floating_boost_above_player()

        # Name above kart (projected as UI text; simplified as fixed area)
        draw_race_ui()

        # Race countdown overlay
        if game.race_countdown_start is not None:
            elapsed = now_s() - game.race_countdown_start
            remaining = game.race_countdown_duration - elapsed
            if remaining > 0:
                countdown_num = int(math.ceil(remaining))
                if countdown_num > 0:
                    countdown_text = str(countdown_num)
                else:
                    countdown_text = "GO!"
                
                # Semi-transparent overlay
                draw_rectangle(0, 0, WIN_W, WIN_H, (0, 0, 0), filled=True, alpha=0.3)
                
                # Big countdown text
                draw_text_centered(
                    WIN_W / 2, WIN_H / 2 + 40, countdown_text,
                    font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.92, 0.35), shadow=True
                )
                
                # Instruction text
                draw_text_centered(
                    WIN_W / 2, WIN_H / 2 - 20, "Get Ready!",
                    font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True
                )

        if game.state == STATE_PAUSED:
            draw_rectangle(0, 0, WIN_W, WIN_H, (0, 0, 0), filled=True, alpha=0.35)
            draw_text_centered(WIN_W / 2, WIN_H / 2 + 20, "PAUSED", 
                             font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 1.0, 1.0), shadow=True)
            draw_text_centered(WIN_W / 2, WIN_H / 2 - 20, 'Press "P" to unpause', 
                             font=GLUT_BITMAP_HELVETICA_18, rgb=(0.8, 0.8, 0.8))

        if game.state == STATE_FINISH:
            draw_finish_screen()

    glutSwapBuffers()


def draw_collectibles():
    """Draw collectibles on the track."""
    t = now_s()
    for col in game.collectibles:
        if col["collected"]:
            continue
        
        x, y = col["x"], col["y"]
        rotation = col["rotation"]
        bob = math.sin(t * 3.0 + col["bob_offset"]) * 5.0  # Bobbing animation
        z = 15.0 + bob
        
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(rotation, 0, 0, 1)  # Rotate around Z axis
        
        # Different colors/shapes for different types
        if col["type"] == COLLECTIBLE_SHIELD:
            # Blue sphere for shield
            glColor3f(0.3, 0.7, 1.0)
            quad = gluNewQuadric()
            gluSphere(quad, 12, 12, 12)
        elif col["type"] == COLLECTIBLE_BOOST:
            # Orange/yellow cube for boost
            glColor3f(1.0, 0.6, 0.0)
            glutSolidCube(24)
        elif col["type"] == COLLECTIBLE_CANDY:
            # Pink sphere for candy
            glColor3f(1.0, 0.3, 0.6)
            quad = gluNewQuadric()
            gluSphere(quad, 10, 12, 12)
        
        glPopMatrix()


def draw_floating_boost_above_player():
    """Draw boost item floating above player's head when active (used)."""
    # Check if boost is active (being used)
    if game.boost_multiplier <= 1.0:
        return
    
    t = now_s()
    # Small bobbing animation
    bob = math.sin(t * 4.0) * 3.0
    
    # Position above player's kart
    x = game.kart_x
    y = game.kart_y
    z = 50.0 + bob  # Float above the kart
    
    glPushMatrix()
    glTranslatef(x, y, z)
    glRotatef(t * 50.0, 0, 0, 1)  # Slow rotation
    
    # Small orange/yellow cube
    glColor3f(1.0, 0.6, 0.0)
    glutSolidCube(12)  # Half the size of collectible
    
    glPopMatrix()


def draw_candy_projectiles():
    """Draw thrown candy projectiles."""
    for candy in game.candy_projectiles:
        x, y = candy["x"], candy["y"]
        glPushMatrix()
        glTranslatef(x, y, 12)
        glColor3f(1.0, 0.2, 0.5)
        quad = gluNewQuadric()
        gluSphere(quad, 8, 10, 10)
        glPopMatrix()


# BOSS BATTLE MODE (Level Up Mode)

class BossBattleRock:
    """A rock thrown by the monster towards the player """
    def __init__(self, x, y, z, target_x, speed=350.0):
        self.x = x
        self.y = y  # Y is forward/back in world
        self.z = z
        self.target_x = target_x
        self.speed = speed
        self.radius = 30.0
        self.active = True
        # Calculate direction toward player
        dx = target_x - x
        dist = abs(dx) if abs(dx) > 1 else 1
        self.vx = (dx / dist) * speed * 0.3  # Slight x movement
    
    def update_rock(self, dt):
        """Move the rock toward player (negative Y direction in world)."""
        self.y -= self.speed * dt
        self.x += self.vx * dt
        # Slight arc - rock falls down as it travels
        self.z -= 50.0 * dt
        if self.z < 0:
            self.z = 0
        # Deactivate if past player
        if self.y < -500:
            self.active = False


class BossBattleRocket:
    """A rocket fired by the player towards the monster"""
    def __init__(self, x, y, z, speed=550.0):
        self.x = x
        self.y = y  # Y is forward in world
        self.z = z
        self.speed = speed
        self.radius = 18.0
        self.active = True
    
    def update_rocket(self, dt):
        """Move the rocket forward (positive Y direction in world)."""
        self.y += self.speed * dt
        # Deactivate if too far
        if self.y > 1500:
            self.active = False


class BossMonster:
    """The monster boss that throws rocks at the player"""
    def __init__(self):
        self.x = 0  # Center of arena
        self.y = 800  # Far from player in world Y
        self.z = 0  # Ground level
        self.width = 150
        self.height = 200
        self.health = 3  # Takes 3 hits to defeat
        self.max_health = 3
        self.move_speed = 200.0
        self.move_direction = 1  # 1 = right (+X), -1 = left (-X)
        self.throw_cooldown = 0.0
        self.throw_interval = 1.8  # Seconds between rock throws
        self.hit_flash_timer = 0.0
        self.arena_width = 400  # How far monster can move left/right
    
    def update_monster(self, dt, player_x):
        """Update monster position and throwing."""
        # Move side to side
        self.x += self.move_speed * self.move_direction * dt
        
        # Bounce off arena edges
        if self.x > self.arena_width:
            self.x = self.arena_width
            self.move_direction = -1
        elif self.x < -self.arena_width:
            self.x = -self.arena_width
            self.move_direction = 1
        
        # Update throw cooldown
        self.throw_cooldown -= dt
        
        # Update hit flash
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= dt
    
    def can_throw_rock(self):
        """Check if monster can throw a rock."""
        return self.throw_cooldown <= 0 and self.health > 0
    
    def throw_rock_at_player(self, player_x):
        """Create a rock targeting the player."""
        self.throw_cooldown = self.throw_interval
        # Aim at player position with some randomness
        target_x = player_x + random.uniform(-80, 80)
        return BossBattleRock(self.x, self.y - 50, 120, target_x)
    
    def take_damage(self):
        """Monster takes damage from player rocket."""
        self.health -= 1
        self.hit_flash_timer = 0.3
        return self.health <= 0


def init_boss_battle(game_obj):
    """Initialize the boss battle state in 3D world coordinates."""
    # Player position in world (center of arena, near camera)
    game_obj.boss_player_x = 0
    game_obj.boss_player_y = 0  # Player Y position in world
    game_obj.boss_player_z = 0  # Ground level
    game_obj.boss_player_width = 50
    game_obj.boss_player_height = 40
    game_obj.boss_arena_width = 350  # How far player can move left/right
    game_obj.boss_lives = 3
    game_obj.boss_monster = BossMonster()
    game_obj.boss_rocks = []
    game_obj.boss_player_rockets = []
    game_obj.boss_rocket_cooldown = 0.0
    game_obj.boss_rocket_interval = 0.5  # Seconds between rocket shots
    game_obj.boss_victory = False
    game_obj.boss_defeat = False
    game_obj.boss_invincibility_timer = 0.0  # Brief invincibility after hit
    
    # Gun system
    game_obj.boss_gun_ammo = 30
    game_obj.boss_gun_bullets = []
    game_obj.boss_gun_cooldown = 0.0
    game_obj.boss_gun_interval = 0.15
    
    # Nitro system
    game_obj.boss_nitro_active = False
    game_obj.boss_nitro_start_time = None
    game_obj.boss_nitro_duration = 3.0
    game_obj.boss_nitro_particles = []
    
    # Chuck Norris NPC
    game_obj.boss_chuck_norris = {'x': -800, 'y': 600, 'z': 0, 'active': False, 
                                   'spawn_time': 8.0, 'captured_bots': []}
    # Camera for boss battle
    game_obj.boss_cam_x = 0
    game_obj.boss_cam_y = -400
    game_obj.boss_cam_z = 200
    # Boss battle collectibles (shield and candy)
    game_obj.boss_collectibles = []
    game_obj.player_inventory = []  # Clear inventory at boss start
    _spawn_boss_collectibles(game_obj)
    
    # Cinematic: NPC bots from race & vultures to sweep them
    game_obj.boss_npc_bots = []
    game_obj.boss_vultures = []
    game_obj.boss_intro_timer = 0.0
    game_obj.boss_intro_duration = 4.0
    
    # Spawn NPCs and vultures
    try:
        if hasattr(game_obj, 'bots') and game_obj.bots:
            for i, bot in enumerate(game_obj.bots[:3]):
                npc = {'name': bot.get('name', f'BOT{i+1}'), 'x': -200 + i * 150,
                       'y': -100, 'z': 0, 'color': bot.get('color', (0.8, 0.8, 0.8)),
                       'alive': True, 'swept_time': 1.5 + i * 0.8}
                game_obj.boss_npc_bots.append(npc)
                vulture = {'target_bot_index': i, 'x': npc['x'] + random.uniform(-100, 100),
                          'y': npc['y'] + 400, 'z': 200, 'active': True, 'swooping': False,
                          'swoop_start_time': npc['swept_time']}
                game_obj.boss_vultures.append(vulture)
    except Exception:
        pass


def _spawn_boss_collectibles(game_obj):
    """Spawn shield and candy collectibles in boss arena"""
    game_obj.boss_collectibles = []
    collectible_types = [COLLECTIBLE_SHIELD, COLLECTIBLE_CANDY]
    
    # Player movement: X between -350 to 350, Y stays at 0
    # Spawn 2 collectibles within player's reach
    for _ in range(2):
        col_type = random.choice(collectible_types)
        # X: Within arena width where player can move (with some margin)
        x = random.uniform(-320, 320)
        # Y: Very close to player's fixed Y position (0), with small variation
        y = random.uniform(-30, 30)
        
        collectible = {
            "type": col_type,
            "x": x,
            "y": y,
            "z": 15,
            "collected": False,
            "rotation": 0.0,
            "bob_offset": random.uniform(0, 6.28)
        }
        game_obj.boss_collectibles.append(collectible)


def update_boss_battle(game_obj, dt):
    """Update the boss battle logic in 3D world."""
    # Handle intro cinematic with vultures
    if hasattr(game_obj, 'boss_intro_timer'):
        game_obj.boss_intro_timer += dt
        
        # Update vultures during intro
        for vulture in getattr(game_obj, 'boss_vultures', []):
            if not vulture['active']:
                continue
                
            if game_obj.boss_intro_timer >= vulture['swoop_start_time'] and not vulture['swooping']:
                vulture['swooping'] = True
            
            if vulture['swooping']:
                # Swoop down towards target bot
                target_idx = vulture['target_bot_index']
                if target_idx < len(game_obj.boss_npc_bots):
                    bot = game_obj.boss_npc_bots[target_idx]
                    if bot['alive']:
                        # Move towards bot
                        dx = bot['x'] - vulture['x']
                        dy = bot['y'] - vulture['y']
                        dz = bot['z'] - vulture['z']
                        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
                        
                        if dist > 20:
                            speed = 450.0
                            vulture['x'] += (dx / dist) * speed * dt
                            vulture['y'] += (dy / dist) * speed * dt
                            vulture['z'] += (dz / dist) * speed * dt
                        else:
                            # Grabbed the bot! Fly away
                            bot['alive'] = False
                            vulture['active'] = False
    
    if game_obj.boss_victory or game_obj.boss_defeat:
        return
    
    # Player movement
    current_time = now_s()
    threshold = game_obj.key_hold_threshold
    
    try:
        a_pressed = (b"a" in game_obj.keys_down) or (b"A" in game_obj.keys_down)
        d_pressed = (b"d" in game_obj.keys_down) or (b"D" in game_obj.keys_down)
    except Exception:
        a_pressed = False
        d_pressed = False
    if not (a_pressed or d_pressed):
        a_pressed = (current_time - game_obj.key_press_time.get(b"a", 0) < threshold) or \
                    (current_time - game_obj.key_press_time.get(b"A", 0) < threshold)
        d_pressed = (current_time - game_obj.key_press_time.get(b"d", 0) < threshold) or \
                    (current_time - game_obj.key_press_time.get(b"D", 0) < threshold)
    

    move_speed = 380.0  # units per second
    if a_pressed:
        game_obj.boss_player_x -= move_speed * dt
    if d_pressed:
        game_obj.boss_player_x += move_speed * dt
    
    # Clamp player position to arena
    game_obj.boss_player_x = clamp(game_obj.boss_player_x, -game_obj.boss_arena_width, game_obj.boss_arena_width)
    
    # Update rocket cooldown
    game_obj.boss_rocket_cooldown -= dt
    
    # Update invincibility timer
    if game_obj.boss_invincibility_timer > 0:
        game_obj.boss_invincibility_timer -= dt
    
    # Update NPC bots fighting the boss
    for npc in getattr(game_obj, 'boss_npc_bots', []):
        if npc['alive'] and not npc.get('captured', False):
            # Move toward monster
            monster = game_obj.boss_monster
            dx = monster.x - npc['x']
            dy = monster.y - npc['y']
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 30:
                speed = 250.0
                npc['x'] += (dx / dist) * speed * dt
                npc['y'] += (dy / dist) * speed * dt
    
    # Rocks hit NPCs
    for rock in game_obj.boss_rocks[:]:
        if rock.active:
            for npc in game_obj.boss_npc_bots:
                if npc['alive']:
                    dist = math.sqrt((rock.x - npc['x'])**2 + (rock.y - npc['y'])**2 + (rock.z - npc['z'])**2)
                    if dist < rock.radius + 30:
                        rock.active = False
                        npc['alive'] = False
                        break
    
    # Chuck Norris captures NPCs
    chuck = getattr(game_obj, 'boss_chuck_norris', None)
    if chuck:
        if not chuck['active'] and game_obj.boss_intro_timer >= chuck['spawn_time']:
            chuck['active'] = True
        
        if chuck['active']:
            for npc in game_obj.boss_npc_bots:
                if npc['alive'] and not npc.get('captured', False):
                    dx = npc['x'] - chuck['x']
                    dy = npc['y'] - chuck['y']
                    dist = math.sqrt(dx*dx + dy*dy)
                    if dist < 50:
                        chuck['captured_bots'].append(npc)
                        npc['captured'] = True
                    elif dist > 0:
                        speed = 320.0
                        chuck['x'] += (dx / dist) * speed * dt
                        chuck['y'] += (dy / dist) * speed * dt
            
            for npc in chuck['captured_bots']:
                target_x = game_obj.boss_player_x
                target_y = game_obj.boss_player_y
                dx = target_x - npc['x']
                dy = target_y - npc['y']
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 5:
                    speed = 300.0
                    npc['x'] += (dx / dist) * speed * dt
                    npc['y'] += (dy / dist) * speed * dt
    
    # Nitro flames
    if game_obj.boss_nitro_active:
        elapsed = now_s() - game_obj.boss_nitro_start_time
        if elapsed >= game_obj.boss_nitro_duration:
            game_obj.boss_nitro_active = False
        else:
            for _ in range(3):
                particle = {
                    'x': game_obj.boss_player_x + random.uniform(-30, 30),
                    'y': game_obj.boss_player_y - 50 + random.uniform(-20, 20),
                    'z': random.uniform(10, 40),
                    'vx': random.uniform(-100, 100),
                    'vy': -random.uniform(80, 150),
                    'vz': random.uniform(50, 150),
                    'lifetime': 0.0,
                    'max_lifetime': random.uniform(0.6, 1.0)
                }
                game_obj.boss_nitro_particles.append(particle)
    
    for particle in game_obj.boss_nitro_particles[:]:
        particle['x'] += particle['vx'] * dt
        particle['y'] += particle['vy'] * dt
        particle['z'] += particle['vz'] * dt
        particle['lifetime'] += dt
        if particle['lifetime'] >= particle['max_lifetime']:
            game_obj.boss_nitro_particles.remove(particle)
    
    # Gun bullets
    game_obj.boss_gun_cooldown -= dt
    for bullet in game_obj.boss_gun_bullets[:]:
        bullet['y'] += 600.0 * dt
        if bullet['y'] > 1500:
            game_obj.boss_gun_bullets.remove(bullet)
        else:
            monster = game_obj.boss_monster
            dist = math.sqrt((bullet['x'] - monster.x)**2 + (bullet['y'] - monster.y)**2 + (bullet['z'] - monster.z)**2)
            if dist < 80 + bullet.get('radius', 8):
                if bullet in game_obj.boss_gun_bullets:
                    game_obj.boss_gun_bullets.remove(bullet)
                if random.random() < 0.3:
                    monster.take_damage()
                    if monster.health <= 0:
                        game_obj.boss_victory = True
                break
    
    # Update monster
    game_obj.boss_monster.update_monster(dt, game_obj.boss_player_x)
    
    # Monster throws rocks
    if game_obj.boss_monster.can_throw_rock():
        rock = game_obj.boss_monster.throw_rock_at_player(game_obj.boss_player_x)
        game_obj.boss_rocks.append(rock)
    
    # Update rocks
    for rock in game_obj.boss_rocks:
        rock.update_rock(dt)
        
        # Check collision with player (if not invincible and shield not active)
        if rock.active and game_obj.boss_invincibility_timer <= 0:
            if check_boss_collision_player_3d(game_obj, rock.x, rock.y, rock.z, rock.radius):
                rock.active = False
                # Shield blocks the rock without taking damage
                if not game_obj.shield_active:
                    game_obj.boss_lives -= 1
                    game_obj.boss_invincibility_timer = 1.5  # 1.5 seconds of invincibility
                    
                    if game_obj.boss_lives <= 0:
                        game_obj.boss_defeat = True
    
    # Remove inactive rocks
    game_obj.boss_rocks = [r for r in game_obj.boss_rocks if r.active]
    
    # Update boss collectibles (rotation animation)
    t = now_s()
    for col in game_obj.boss_collectibles:
        if not col["collected"]:
            col["rotation"] += 90.0 * dt
    
    # Update shield timer
    if game_obj.shield_active and game_obj.shield_start_time is not None:
        if now_s() - game_obj.shield_start_time > game_obj.shield_duration:
            game_obj.shield_active = False
    
    # Check collectible collection
    collection_radius = 45.0
    for col in game_obj.boss_collectibles:
        if not col["collected"]:
            px = game_obj.boss_player_x
            py = game_obj.boss_player_y
            dx = col["x"] - px
            dy = col["y"] - py
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < collection_radius:
                if len(game_obj.player_inventory) < game_obj.max_inventory:
                    game_obj.player_inventory.append(col["type"])
                col["collected"] = True
    
    # Respawn collected items to maintain 2 active collectibles
    active_count = sum(1 for col in game_obj.boss_collectibles if not col["collected"])
    if active_count < 2:
        collectible_types = [COLLECTIBLE_SHIELD, COLLECTIBLE_CANDY]
        for _ in range(2 - active_count):
            col_type = random.choice(collectible_types)
            x = random.uniform(-320, 320)
            y = random.uniform(-30, 30)
            
            new_collectible = {
                "type": col_type,
                "x": x,
                "y": y,
                "z": 15,
                "collected": False,
                "rotation": 0.0,
                "bob_offset": random.uniform(0, 6.28)
            }
            game_obj.boss_collectibles.append(new_collectible)
    
    # Update candy projectiles (thrown in boss battle)
    for candy in game_obj.candy_projectiles[:]:
        candy["x"] += candy["vx"] * dt
        candy["y"] += candy["vy"] * dt
        candy["z"] = candy.get("z", 15) + candy.get("vz", 0) * dt
        candy["lifetime"] += dt
        
        # Check collision with monster
        if check_boss_collision_monster_3d(game_obj, candy["x"], candy["y"], candy.get("z", 15), 15, is_candy=True):
            game_obj.candy_projectiles.remove(candy)
            defeated = game_obj.boss_monster.take_damage()
            if defeated:
                game_obj.boss_victory = True
            continue
        
        # Remove expired projectiles
        if candy["lifetime"] > candy["max_lifetime"]:
            game_obj.candy_projectiles.remove(candy)
    
    # Update player rockets
    for rocket in game_obj.boss_player_rockets:
        rocket.update_rocket(dt)
        
        # Check collision with monster
        if rocket.active:
            if check_boss_collision_monster_3d(game_obj, rocket.x, rocket.y, rocket.z, rocket.radius):
                rocket.active = False
                defeated = game_obj.boss_monster.take_damage()
                if defeated:
                    game_obj.boss_victory = True
    
    # Remove inactive rockets
    game_obj.boss_player_rockets = [r for r in game_obj.boss_player_rockets if r.active]


def check_boss_collision_player_3d(game_obj, obj_x, obj_y, obj_z, obj_radius):
    """Check if an object collides with the player in 3D."""
    px = game_obj.boss_player_x
    py = game_obj.boss_player_y
    pz = 25  # Player center height
    player_radius = 40
    
    # 3D distance check
    dist = math.sqrt((obj_x - px)**2 + (obj_y - py)**2 + (obj_z - pz)**2)
    return dist < (obj_radius + player_radius)


def check_boss_collision_monster_3d(game_obj, obj_x, obj_y, obj_z, obj_radius, is_candy=False):
    """Check if an object collides with the monster in 3D."""
    monster = game_obj.boss_monster
    mx = monster.x
    my = monster.y
    mz = 100  # Monster center height
    monster_radius = 80
    
    # 3D distance check
    dist = math.sqrt((obj_x - mx)**2 + (obj_y - my)**2 + (obj_z - mz)**2)
    if dist < (obj_radius + monster_radius):
        # Candy does double damage
        if is_candy:
            monster.take_damage()
        return True
    return False


def fire_boss_gun(game_obj):
    """Fire a bullet from the gun."""
    if game_obj.boss_gun_ammo > 0 and game_obj.boss_gun_cooldown <= 0:
        bullet = {
            'x': game_obj.boss_player_x + random.uniform(-15, 15),
            'y': game_obj.boss_player_y + 40,
            'z': 25,
            'radius': 8
        }
        game_obj.boss_gun_bullets.append(bullet)
        game_obj.boss_gun_ammo -= 1
        game_obj.boss_gun_cooldown = game_obj.boss_gun_interval


def fire_ectoplasm_gun(game_obj):
    """Fire ectoplasm at ghosts during night race."""
    bullet = {
        'x': game_obj.kart_x,
        'y': game_obj.kart_y,
        'vx': math.cos(math.radians(game_obj.kart_angle)) * 500.0,
        'vy': math.sin(math.radians(game_obj.kart_angle)) * 500.0,
        'lifetime': 0.0,
        'max_lifetime': 3.0
    }
    game_obj.ectoplasm_bullets.append(bullet)


def fire_boss_rocket(game_obj):
    if game_obj.boss_rocket_cooldown <= 0 and not game_obj.boss_victory and not game_obj.boss_defeat:
        rocket = BossBattleRocket(game_obj.boss_player_x, game_obj.boss_player_y + 40, 30)
        game_obj.boss_player_rockets.append(rocket)
        game_obj.boss_rocket_cooldown = game_obj.boss_rocket_interval


def draw_boss_battle_screen():
    """Draw the boss battle scene in 3D."""
    # Draw sky first
    draw_sky(game.weather)
    
    # Set up 3D camera for boss arena
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovY, WIN_W / WIN_H, 15.0, 250000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    # Camera looking at the arena from behind the player
    cam_x = game.boss_cam_x
    cam_y = game.boss_cam_y
    cam_z = game.boss_cam_z
    look_y = 400  # Look toward the monster
    gluLookAt(cam_x, cam_y, cam_z, 0, look_y, 50, 0, 0, 1)
    
    glEnable(GL_DEPTH_TEST)
    
    # Draw arena floor
    draw_boss_arena_3d()
    
    # Draw NPC bots and vultures during intro
    if hasattr(game, 'boss_intro_timer') and game.boss_intro_timer < game.boss_intro_duration:
        for npc in getattr(game, 'boss_npc_bots', []):
            if npc['alive']:
                draw_kart(npc['x'], npc['y'], 0, npc['color'], False, CAT_FUR_DEFAULT, False)
        for vulture in getattr(game, 'boss_vultures', []):
            if vulture['active']:
                glPushMatrix()
                glTranslatef(vulture['x'], vulture['y'], vulture['z'])
                glColor3f(0.15, 0.12, 0.10)
                glPushMatrix()
                glScalef(1.5, 1.0, 0.8)
                glutSolidSphere(15, 8, 8)
                glPopMatrix()
                glColor3f(0.12, 0.10, 0.08)
                glBegin(GL_TRIANGLES)
                glVertex3f(-10, 0, 0)
                glVertex3f(-40, -20, 5)
                glVertex3f(-40, 20, 5)
                glVertex3f(10, 0, 0)
                glVertex3f(40, -20, 5)
                glVertex3f(40, 20, 5)
                glEnd()
                glPopMatrix()
    
    # Draw alive NPC bots (after intro)
    for npc in getattr(game, 'boss_npc_bots', []):
        if npc['alive'] and (not hasattr(game, 'boss_intro_timer') or game.boss_intro_timer >= game.boss_intro_duration):
            draw_kart(npc['x'], npc['y'], 90, npc['color'], False, CAT_FUR_DEFAULT, False)
    
    # Draw Chuck Norris
    chuck = getattr(game, 'boss_chuck_norris', None)
    if chuck and chuck['active']:
        glPushMatrix()
        glTranslatef(chuck['x'], chuck['y'], chuck['z'])
        glColor3f(1.0, 0.85, 0.5)  # Tan/blonde
        glPushMatrix()
        glScalef(1.2, 1.2, 1.2)
        glutSolidCube(30)  # Bigger than regular kart
        glPopMatrix()
        # Sunglasses effect
        glColor3f(0.1, 0.1, 0.1)
        glPushMatrix()
        glTranslatef(-8, 5, 12)
        glutSolidSphere(6, 8, 8)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(8, 5, 12)
        glutSolidSphere(6, 8, 8)
        glPopMatrix()
        glPopMatrix()
    
    # Draw nitro particles
    for particle in getattr(game, 'boss_nitro_particles', []):
        glPushMatrix()
        glTranslatef(particle['x'], particle['y'], particle['z'])
        alpha = 1.0 - (particle['lifetime'] / particle['max_lifetime'])
        glColor3f(1.0, 0.6 * alpha, 0.1 * alpha)
        quad = gluNewQuadric()
        gluSphere(quad, 12, 6, 6)
        glPopMatrix()
    
    # Draw gun bullets
    for bullet in getattr(game, 'boss_gun_bullets', []):
        glPushMatrix()
        glTranslatef(bullet['x'], bullet['y'], bullet['z'])
        glColor3f(1.0, 1.0, 0.0)
        quad = gluNewQuadric()
        gluSphere(quad, 8, 8, 8)
        glPopMatrix()
    
    # Draw monster
    draw_boss_monster_3d(game.boss_monster)
    
    # Draw rocks
    for rock in game.boss_rocks:
        draw_boss_rock_3d(rock)
    
    # Draw boss collectibles (shield and candy)
    draw_boss_collectibles_3d()
    
    # Draw candy projectiles
    for candy in game.candy_projectiles:
        x = candy["x"]
        y = candy["y"]
        z = candy.get("z", 15)
        glPushMatrix()
        glTranslatef(x, y, z)
        glColor3f(1.0, 0.2, 0.5)
        quad = gluNewQuadric()
        gluSphere(quad, 12, 10, 10)
        glPopMatrix()
    
    # Draw player kart
    draw_boss_player_3d()
    
    # Draw player rockets
    for rocket in game.boss_player_rockets:
        draw_boss_rocket_3d(rocket)
    
    glDisable(GL_DEPTH_TEST)
    
    # Draw 2D UI overlay
    draw_boss_ui()
    
    # Victory/Defeat overlay
    if game.boss_victory:
        draw_boss_victory_overlay()
    elif game.boss_defeat:
        draw_boss_defeat_overlay()


def draw_boss_arena_3d():
    """Draw the 3D boss battle arena."""
    # Arena floor
    arena_size = 600
    glColor3f(0.25, 0.18, 0.35)
    glBegin(GL_QUADS)
    glVertex3f(-arena_size, -200, 0)
    glVertex3f(arena_size, -200, 0)
    glVertex3f(arena_size, 1200, 0)
    glVertex3f(-arena_size, 1200, 0)
    glEnd()


def draw_boss_collectibles_3d():
    """Draw collectibles in boss arena."""
    # Check if boss_collectibles exists
    if not hasattr(game, 'boss_collectibles'):
        return
    
    t = now_s()
    for col in game.boss_collectibles:
        if col["collected"]:
            continue
        
        x, y = col["x"], col["y"]
        rotation = col["rotation"]
        bob = math.sin(t * 3.0 + col["bob_offset"]) * 8.0
        z = 15.0 + bob
        
        glPushMatrix()
        glTranslatef(x, y, z)
        glRotatef(rotation, 0, 0, 1)
        
        if col["type"] == COLLECTIBLE_SHIELD:
            # Blue sphere for shield
            glColor3f(0.3, 0.7, 1.0)
            quad = gluNewQuadric()
            gluSphere(quad, 22, 16, 16) 
        elif col["type"] == COLLECTIBLE_CANDY:
            # Pink sphere for candy
            quad = gluNewQuadric()
            gluSphere(quad, 18, 16, 16)
        
        glPopMatrix()


def draw_boss_arena_3d():
    """Draw the 3D boss battle arena."""
    # Arena floor
    arena_size = 600
    glColor3f(0.25, 0.18, 0.35)
    glBegin(GL_QUADS)
    glVertex3f(-arena_size, -200, 0)
    glVertex3f(arena_size, -200, 0)
    glVertex3f(arena_size, 1200, 0)
    glVertex3f(-arena_size, 1200, 0)
    glEnd()
    
    # Arena border/walls
    wall_height = 80
    glColor3f(0.45, 0.30, 0.55)
    
    # Left wall
    glBegin(GL_QUADS)
    glVertex3f(-arena_size, -200, 0)
    glVertex3f(-arena_size, 1200, 0)
    glVertex3f(-arena_size, 1200, wall_height)
    glVertex3f(-arena_size, -200, wall_height)
    glEnd()
    
    # Right wall
    glBegin(GL_QUADS)
    glVertex3f(arena_size, -200, 0)
    glVertex3f(arena_size, 1200, 0)
    glVertex3f(arena_size, 1200, wall_height)
    glVertex3f(arena_size, -200, wall_height)
    glEnd()
    
    # Back wall (behind monster)
    glBegin(GL_QUADS)
    glVertex3f(-arena_size, 1200, 0)
    glVertex3f(arena_size, 1200, 0)
    glVertex3f(arena_size, 1200, wall_height * 2)
    glVertex3f(-arena_size, 1200, wall_height * 2)
    glEnd()
    
    # Arena lane markers
    glColor3f(0.55, 0.45, 0.65)
    for lane_x in [-200, 0, 200]:
        glBegin(GL_QUADS)
        glVertex3f(lane_x - 5, -100, 0.5)
        glVertex3f(lane_x + 5, -100, 0.5)
        glVertex3f(lane_x + 5, 1000, 0.5)
        glVertex3f(lane_x - 5, 1000, 0.5)
        glEnd()


def draw_boss_monster_3d(monster):
    """Draw the monster in 3D."""
    glPushMatrix()
    glTranslatef(monster.x, monster.y, 0)
    
    # Flash white when hit
    if monster.hit_flash_timer > 0:
        body_color = (1.0, 1.0, 1.0)
    else:
        body_color = (0.65, 0.15, 0.15)
    
    # Body (large box)
    glPushMatrix()
    glTranslatef(0, 0, 70)
    glColor3f(body_color[0], body_color[1], body_color[2])
    glScalef(1.5, 1.0, 1.4)
    glutSolidCube(100)
    glPopMatrix()
    
    # Head (sphere on top)
    glPushMatrix()
    glTranslatef(0, 0, 160)
    glColor3f(body_color[0] * 0.9, body_color[1] * 0.9, body_color[2] * 0.9)
    quad_head = gluNewQuadric()
    gluSphere(quad_head, 55, 16, 16)
    
    # Eyes (yellow spheres)
    glColor3f(1.0, 0.9, 0.2)
    for eye_x in [-22, 22]:
        glPushMatrix()
        glTranslatef(eye_x, -45, 10)
        quad_eye = gluNewQuadric()
        gluSphere(quad_eye, 12, 10, 10)
        glPopMatrix()
    
    # Horns
    glColor3f(0.35, 0.25, 0.15)
    for horn_x in [-35, 35]:
        glPushMatrix()
        glTranslatef(horn_x, 0, 35)
        glRotatef(-90 if horn_x < 0 else 90, 0, 1, 0)
        glRotatef(30, 1, 0, 0)
        quad_horn = gluNewQuadric()
        gluCylinder(quad_horn, 12, 3, 50, 10, 2)
        glPopMatrix()
    
    glPopMatrix()  # Head
    
    # Arms
    glColor3f(body_color[0] * 0.8, body_color[1] * 0.8, body_color[2] * 0.8)
    for arm_x in [-90, 90]:
        glPushMatrix()
        glTranslatef(arm_x, 0, 80)
        glScalef(0.5, 0.5, 1.2)
        glutSolidCube(60)
        glPopMatrix()
    
    # Legs
    for leg_x in [-40, 40]:
        glPushMatrix()
        glTranslatef(leg_x, 0, 0)
        glColor3f(body_color[0] * 0.7, body_color[1] * 0.7, body_color[2] * 0.7)
        quad_leg = gluNewQuadric()
        gluCylinder(quad_leg, 25, 25, 40, 12, 2)
        glPopMatrix()
    
    glPopMatrix()  # Monster root
    
    # Health bar (drawn as 3D bar above monster)
    bar_width = 120
    bar_height = 15
    bar_z = 240
    health_pct = monster.health / monster.max_health
    
    # Background
    glColor3f(0.3, 0.3, 0.3)
    glBegin(GL_QUADS)
    glVertex3f(monster.x - bar_width/2, monster.y, bar_z)
    glVertex3f(monster.x + bar_width/2, monster.y, bar_z)
    glVertex3f(monster.x + bar_width/2, monster.y, bar_z + bar_height)
    glVertex3f(monster.x - bar_width/2, monster.y, bar_z + bar_height)
    glEnd()
    
    # Health fill
    glColor3f(0.9, 0.2, 0.2)
    glBegin(GL_QUADS)
    glVertex3f(monster.x - bar_width/2, monster.y, bar_z)
    glVertex3f(monster.x - bar_width/2 + bar_width * health_pct, monster.y, bar_z)
    glVertex3f(monster.x - bar_width/2 + bar_width * health_pct, monster.y, bar_z + bar_height)
    glVertex3f(monster.x - bar_width/2, monster.y, bar_z + bar_height)
    glEnd()


def draw_boss_rock_3d(rock):
    """Draw a falling rock in 3D."""
    glPushMatrix()
    glTranslatef(rock.x, rock.y, rock.z + rock.radius)
    
    # Rock body (brown sphere)
    glColor3f(0.45, 0.35, 0.25)
    quad_rock = gluNewQuadric()
    gluSphere(quad_rock, rock.radius, 12, 12)
    
    # Rock highlights
    glColor3f(0.55, 0.45, 0.35)
    glTranslatef(5, 5, 5)
    quad_high = gluNewQuadric()
    gluSphere(quad_high, rock.radius * 0.4, 8, 8)
    
    glPopMatrix()


def draw_boss_player_3d():
    """Draw the player kart in 3D boss battle mode."""
    # Flash effect during invincibility
    if game.boss_invincibility_timer > 0:
        if int(game.boss_invincibility_timer * 10) % 2 == 0:
            return  # Blink effect
    
    # Use the existing kart drawing function
    # Player faces forward (+Y direction), so angle is 90 degrees
    draw_kart(
        game.boss_player_x,
        game.boss_player_y,
        90,  # Facing forward
        game.kart_color,
        shield_on=game.shield_active,
        cat_fur_rgb=game.cat_fur_color
    )


def draw_boss_rocket_3d(rocket):
    """Draw a player rocket in 3D."""
    glPushMatrix()
    glTranslatef(rocket.x, rocket.y, rocket.z)
    
    
    glColor3f(0.95, 0.35, 0.15)
    glRotatef(-90, 1, 0, 0)  # Point forward (along Y)
    quad_body = gluNewQuadric()
    gluCylinder(quad_body, rocket.radius * 0.5, rocket.radius * 0.5, rocket.radius * 2.5, 10, 2)
    
  
    glTranslatef(0, 0, rocket.radius * 2.5)
    glColor3f(0.9, 0.8, 0.2)
    quad_tip = gluNewQuadric()
    gluCylinder(quad_tip, rocket.radius * 0.5, 0, rocket.radius, 10, 2)
    
    
    glTranslatef(0, 0, -rocket.radius * 2.5)
    glRotatef(180, 1, 0, 0)
    glColor3f(1.0, 0.6, 0.1)
    quad_flame = gluNewQuadric()
    gluCylinder(quad_flame, rocket.radius * 0.4, 0, rocket.radius * 1.5, 8, 2)
    
    glPopMatrix()


def draw_boss_ui():
    """Draw the boss battle UI."""
    
    # Set up 2D orthographic projection for UI
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    track_name = game.track_options[game.track_index]["name"]
    draw_text_centered(
        WIN_W / 2, WIN_H - 40, f"BOSS BATTLE - {track_name}",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.8, 0.2), shadow=True
    )
    
    
    draw_text(50, WIN_H - 80, f"LIVES:", font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0))
    

    for i in range(game.boss_lives):
        heart_x = 130 + i * 35
        heart_y = WIN_H - 76
        draw_boss_heart(heart_x, heart_y, 12)
    
   
    for i in range(game.boss_lives, 3):
        heart_x = 130 + i * 35
        heart_y = WIN_H - 76
        draw_boss_heart_empty(heart_x, heart_y, 12)
    
   
    track_num = game.track_index + 1
    total_tracks = len(game.track_options)
    draw_text(WIN_W - 180, WIN_H - 80, f"Track: {track_num}/{total_tracks}", 
              font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0))
    
    # Boss health display
    draw_text(WIN_W - 180, WIN_H - 120, "BOSS HP:", font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 0.8, 0.2))
    boss_health = game.boss_monster.health
    boss_max_health = game.boss_monster.max_health
    
    # Draw boss health hearts
    for i in range(boss_health):
        heart_x = WIN_W - 90 + i * 35
        heart_y = WIN_H - 116
        draw_boss_heart(heart_x, heart_y, 12)
    
    # Draw empty boss hearts
    for i in range(boss_health, boss_max_health):
        heart_x = WIN_W - 90 + i * 35
        heart_y = WIN_H - 116
        draw_boss_heart_empty(heart_x, heart_y, 12)
    
    # Draw inventory (items collected in boss battle)
    draw_text(50, WIN_H - 150, "Items (1, 2, 3):", font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0))
    for i in range(game.max_inventory):
        x = 50 + i * 70
        y = WIN_H - 210
        # Draw box
        draw_rectangle(x, y, 60, 50, (0.15, 0.15, 0.20), filled=True, alpha=0.9)
        draw_rectangle(x, y, 60, 50, (1, 1, 1), filled=False, alpha=0.7)
        
        # Draw item if present
        if i < len(game.player_inventory):
            item_type = game.player_inventory[i]
            if item_type == COLLECTIBLE_SHIELD:
                draw_text(x + 8, y + 28, "SHLD", rgb=(0.3, 0.7, 1.0))
            elif item_type == COLLECTIBLE_CANDY:
                draw_text(x + 8, y + 28, "CNDY", rgb=(1.0, 0.3, 0.6))
            draw_text(x + 22, y + 10, f"[{i+1}]", rgb=(0.8, 0.8, 0.8))
    
   
    draw_text(50, 30, "A/D: Move   SPACE: Fire Rocket", 
              font=GLUT_BITMAP_HELVETICA_18, rgb=(0.7, 0.7, 0.7))
    
    # Draw NPC help chat bubbles
    npc_bots = getattr(game, 'boss_npc_bots', [])
    alive_npcs = [npc for npc in npc_bots if npc['alive'] and (not hasattr(game, 'boss_intro_timer') or game.boss_intro_timer >= game.boss_intro_duration)]
    
    bubble_start_y = WIN_H - 300
    for i, npc in enumerate(alive_npcs[:3]):  # Show up to 3 NPCs
        bubble_x = WIN_W - 180
        bubble_y = bubble_start_y - i * 80
        
        # Draw bubble background
        draw_rectangle(bubble_x - 10, bubble_y - 10, 160, 65, (0.1, 0.1, 0.15), filled=True, alpha=0.85)
        draw_rectangle(bubble_x - 10, bubble_y - 10, 160, 65, (1, 1, 1), filled=False, alpha=0.5)
        
        # Draw mini kart icon (NPC color)
        kart_x = bubble_x + 10
        kart_y = bubble_y + 30
        glColor3f(npc['color'][0], npc['color'][1], npc['color'][2])
        glBegin(GL_QUADS)
        glVertex3f(kart_x - 15, kart_y - 10, 0.0)
        glVertex3f(kart_x + 15, kart_y - 10, 0.0)
        glVertex3f(kart_x + 15, kart_y + 10, 0.0)
        glVertex3f(kart_x - 15, kart_y + 10, 0.0)
        glEnd()
        
        # Draw "HELP!" text
        draw_text(bubble_x + 40, bubble_y + 35, "HELP!", font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 0.3, 0.3))
        draw_text(bubble_x + 5, bubble_y + 10, npc.get('name', 'NPC'), font=GLUT_BITMAP_HELVETICA_12, rgb=(0.8, 0.8, 0.8))
    
    # Restore matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_boss_heart(x, y, size):
    """Draw a filled heart icon."""
    glColor3f(0.95, 0.2, 0.3)
    
    
    glBegin(GL_TRIANGLES)
    
    for i in range(8):
        a0 = (i / 8) * math.pi
        a1 = ((i + 1) / 8) * math.pi
        cx = x - size * 0.3
        cy = y + size * 0.3
        r = size * 0.5
        glVertex3f(cx, cy, 0.0)
        glVertex3f(cx + math.cos(a0) * r, cy + math.sin(a0) * r, 0.0)
        glVertex3f(cx + math.cos(a1) * r, cy + math.sin(a1) * r, 0.0)
    
    for i in range(8):
        a0 = (i / 8) * math.pi
        a1 = ((i + 1) / 8) * math.pi
        cx = x + size * 0.3
        cy = y + size * 0.3
        r = size * 0.5
        glVertex3f(cx, cy, 0.0)
        glVertex3f(cx + math.cos(a0) * r, cy + math.sin(a0) * r, 0.0)
        glVertex3f(cx + math.cos(a1) * r, cy + math.sin(a1) * r, 0.0)
   
    glVertex3f(x, y - size * 0.8, 0.0)
    glVertex3f(x - size * 0.8, y + size * 0.3, 0.0)
    glVertex3f(x + size * 0.8, y + size * 0.3, 0.0)
    glEnd()


def draw_boss_heart_empty(x, y, size):
    """Draw an empty heart icon outline."""
    glColor3f(0.4, 0.15, 0.2)
    
    # Simple heart shape outline
    outline_pts = []

    # Left arc
    cx_l = x - size * 0.3
    cy = y + size * 0.3
    r = size * 0.5
    for i in range(8):
        a = math.pi - (i / 8) * math.pi
        outline_pts.append((cx_l + math.cos(a) * r, cy + math.sin(a) * r))

    # Right arc
    cx_r = x + size * 0.3
    for i in range(8):
        a = (i / 8) * math.pi
        outline_pts.append((cx_r + math.cos(a) * r, cy + math.sin(a) * r))

    # Bottom point
    outline_pts.append((x + size * 0.8, y + size * 0.3))
    outline_pts.append((x, y - size * 0.8))
    outline_pts.append((x - size * 0.8, y + size * 0.3))

    
    if len(outline_pts) >= 2:
        glBegin(GL_LINES)
        for i in range(len(outline_pts)):
            x0, y0 = outline_pts[i]
            x1, y1 = outline_pts[(i + 1) % len(outline_pts)]
            glVertex3f(x0, y0, 0.0)
            glVertex3f(x1, y1, 0.0)
        glEnd()


def draw_boss_victory_overlay():
    """Draw victory overlay."""
    # Semi-transparent background
    draw_rectangle(0, 0, WIN_W, WIN_H, (0.0, 0.2, 0.0), filled=True, alpha=0.6)
    
    t = now_s()
    bounce = math.sin(t * 3.0) * 15.0
    
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 + 80 + bounce, "MONSTER DEFEATED!",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.9, 0.2), shadow=True
    )

    # Show stars
    if getattr(game, "finish_time_s", None) is not None:
        st = stars_for_time(float(game.finish_time_s))
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 + 50, f"Stars:({st}/3)",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True
        )
    
    # Check if there's a next track
    next_track_index = game.track_index + 1
    if next_track_index < len(game.track_options):
        next_track_name = game.track_options[next_track_index]["name"]
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 + 20, f"Next Track: {next_track_name}",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(0.8, 1.0, 0.8), shadow=True
        )
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 - 20, "Press ENTER to continue",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True
        )
    else:
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 + 20, "All tracks completed!",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(0.8, 1.0, 0.8), shadow=True
        )
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 - 20, "Press ENTER for victory screen",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True
        )
    
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 - 60, "Press ESC to return to menu",
        font=GLUT_BITMAP_HELVETICA_18, rgb=(0.8, 0.8, 0.8), shadow=True
    )


def draw_boss_defeat_overlay():
    """Draw defeat overlay."""
    # Semi-transparent background
    draw_rectangle(0, 0, WIN_W, WIN_H, (0.3, 0.0, 0.0), filled=True, alpha=0.6)
    
    t = now_s()
    shake = math.sin(t * 8.0) * 3.0
    
    draw_text_centered(
        WIN_W / 2 + shake, WIN_H / 2 + 60, "GAME OVER",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.3, 0.3), shadow=True
    )
    
    draw_text_centered(
        WIN_W / 2, WIN_H / 2, "Press ENTER to retry this level",
        font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True
    )
    
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 - 40, "Press ESC to return to menu",
        font=GLUT_BITMAP_HELVETICA_18, rgb=(0.8, 0.8, 0.8), shadow=True
    )


def start_boss_battle_from_finish(game_obj):
    """Transition from race finish to boss battle."""
    init_boss_battle(game_obj)
    game_obj.state = STATE_BOSS


def draw_game_won_screen():
    """Draw the game won screen when all tracks are completed."""
    # Set up 2D projection
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    # Background gradient (golden/celebratory)
    glBegin(GL_QUADS)
    glColor3f(0.95, 0.85, 0.30)
    glVertex3f(0, WIN_H, 0.0)
    glVertex3f(WIN_W, WIN_H, 0.0)
    glColor3f(0.85, 0.55, 0.15)
    glVertex3f(WIN_W, 0, 0.0)
    glVertex3f(0, 0, 0.0)
    glEnd()
    
    t = now_s()
    
    # Animated stars/sparkles
    glColor3f(1.0, 1.0, 1.0)
    for i in range(20):
        star_x = (i * 53 + t * 40) % WIN_W
        star_y = WIN_H - 100 - (i * 37) % 500
        size = 3 + math.sin(t * 3 + i) * 2
        glBegin(GL_TRIANGLES)
        for j in range(6):
            a0 = (j / 6) * math.tau + t
            a1 = ((j + 1) / 6) * math.tau + t
            glVertex3f(star_x, star_y, 0.0)
            glVertex3f(star_x + math.cos(a0) * size, star_y + math.sin(a0) * size, 0.0)
            glVertex3f(star_x + math.cos(a1) * size, star_y + math.sin(a1) * size, 0.0)
        glEnd()
    
    # Title
    bounce = math.sin(t * 2.5) * 20.0
    scale_pulse = 1.0 + math.sin(t * 4) * 0.05
    
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 + 150 + bounce, "CONGRATULATIONS!",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(0.15, 0.10, 0.05), shadow=False
    )
    draw_text_centered(
        WIN_W / 2 + 2, WIN_H / 2 + 148 + bounce, "CONGRATULATIONS!",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 1.0, 1.0), shadow=True
    )
    
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 + 80, "YOU COMPLETED ALL TRACKS!",
        font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(0.2, 0.15, 0.05), shadow=True
    )
    
    # Player name
    player_name = game.player_name if game.player_name else "Player"
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 + 20, f"Champion: {player_name}",
        font=GLUT_BITMAP_HELVETICA_18, rgb=(0.3, 0.2, 0.1), shadow=True
    )

    # Show stars earned for time (3-slot display)
    if getattr(game, "finish_time_s", None) is not None:
        st = stars_for_time(float(game.finish_time_s))
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 - 10, f"Stars: {stars_for_time(st)} ({st}/3)",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(0.3, 0.2, 0.1), shadow=True
        )
    
    # Track completion summary
    draw_text_centered(
        WIN_W / 2, WIN_H / 2 - 40, "Tracks Conquered:",
        font=GLUT_BITMAP_HELVETICA_18, rgb=(0.3, 0.2, 0.1), shadow=False
    )
    
    for i, track in enumerate(game.track_options):
        track_name = track["name"]
        draw_text_centered(
            WIN_W / 2, WIN_H / 2 - 70 - i * 25, f"✓ {track_name}",
            font=GLUT_BITMAP_HELVETICA_18, rgb=(0.2, 0.5, 0.2), shadow=False
        )
    
    # Continue prompt
    draw_text_centered(
        WIN_W / 2, 80, "Press any key to return to menu",
        font=GLUT_BITMAP_HELVETICA_18, rgb=(0.4, 0.3, 0.2), shadow=True
    )


# Main function to set up OpenGL window and loop
def main():
    glutInit()
    glutInitDisplayMode(
        GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH
    )  # Double buffering, RGB color, depth buffer
    glutInitWindowSize(1000, 800)  # Window size
    glutInitWindowPosition(0, 0)  # Window position
    wind = glutCreateWindow(b"3D OpenGL Intro")  # Create the window

    glutDisplayFunc(show_screen)  # Register display function
    glutKeyboardFunc(keyboard_listener)  # Register keyboard listener
    glutKeyboardUpFunc(keyboardupfunch)
    glutSpecialFunc(special_key_listener)
    glutSpecialUpFunc(specialupfunc)
    glutMouseFunc(mouse_listener)
    glutIdleFunc(idle)  # Register the idle function to move the bullet automatically

    glutMainLoop()  # Enter the GLUT main loop


def draw_open_world_screen():
    """Draw the Minecraft-style open world exploration mode."""
    # Draw sky
    draw_sky(WEATHER_SUNNY)
    
    # Set up 3D perspective
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fovY, WIN_W / WIN_H, 10.0, 50000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    # Camera follows player from behind and above
    cam_dist = 800
    cam_height = 500
    cam_angle = math.radians(game.open_world_angle)
    cam_x = game.open_world_x - math.cos(cam_angle) * cam_dist
    cam_y = game.open_world_y - math.sin(cam_angle) * cam_dist
    cam_z = cam_height
    
    gluLookAt(
        cam_x, cam_y, cam_z,  # Camera position
        game.open_world_x, game.open_world_y, 100,  # Look at player
        0, 0, 1  # Up vector
    )
    
    # Draw Minecraft-style voxel terrain
    player_chunk_x = int(game.open_world_x / (game.open_world_block_size * 16))
    player_chunk_y = int(game.open_world_y / (game.open_world_block_size * 16))
    
    render_distance = 8  # Chunks to render around player
    
    for cx in range(player_chunk_x - render_distance, player_chunk_x + render_distance):
        for cy in range(player_chunk_y - render_distance, player_chunk_y + render_distance):
            chunk_key = (cx, cy)
            
            # Generate chunk if not already generated
            if chunk_key not in game.open_world_terrain:
                game.open_world_terrain[chunk_key] = game._generate_minecraft_chunk(cx, cy)
            
            # Draw all blocks in this chunk
            blocks = game.open_world_terrain[chunk_key]
            
            # Batch draw blocks by type for efficiency
            for block_type in ['stone', 'dirt', 'grass', 'sand', 'snow', 'water']:
                blocks_of_type = [b for b in blocks if b['type'] == block_type]
                if not blocks_of_type:
                    continue
                
                # Set color for this block type
                if block_type == 'grass':
                    glColor3f(0.3, 0.8, 0.2)
                elif block_type == 'dirt':
                    glColor3f(0.6, 0.4, 0.2)
                elif block_type == 'stone':
                    glColor3f(0.5, 0.5, 0.5)
                elif block_type == 'sand':
                    glColor3f(0.9, 0.8, 0.5)
                elif block_type == 'snow':
                    glColor3f(0.95, 0.95, 1.0)
                elif block_type == 'water':
                    glColor3f(0.2, 0.4, 0.9)
                
                size = game.open_world_block_size
                half = size / 2
                
                # Draw all blocks of this type in one batch
                glBegin(GL_QUADS)
                for block in blocks_of_type:
                    bx, by, bz = block['x'], block['y'], block['z']
                    
                    # Front face
                    glVertex3f(bx - half, by - half, bz - half)
                    glVertex3f(bx + half, by - half, bz - half)
                    glVertex3f(bx + half, by - half, bz + half)
                    glVertex3f(bx - half, by - half, bz + half)
                    
                    # Back face
                    glVertex3f(bx - half, by + half, bz - half)
                    glVertex3f(bx - half, by + half, bz + half)
                    glVertex3f(bx + half, by + half, bz + half)
                    glVertex3f(bx + half, by + half, bz - half)
                    
                    # Top face
                    glVertex3f(bx - half, by - half, bz + half)
                    glVertex3f(bx + half, by - half, bz + half)
                    glVertex3f(bx + half, by + half, bz + half)
                    glVertex3f(bx - half, by + half, bz + half)
                    
                    # Bottom face
                    glVertex3f(bx - half, by - half, bz - half)
                    glVertex3f(bx - half, by + half, bz - half)
                    glVertex3f(bx + half, by + half, bz - half)
                    glVertex3f(bx + half, by - half, bz - half)
                    
                    # Left face
                    glVertex3f(bx - half, by - half, bz - half)
                    glVertex3f(bx - half, by - half, bz + half)
                    glVertex3f(bx - half, by + half, bz + half)
                    glVertex3f(bx - half, by + half, bz - half)
                    
                    # Right face
                    glVertex3f(bx + half, by - half, bz - half)
                    glVertex3f(bx + half, by + half, bz - half)
                    glVertex3f(bx + half, by + half, bz + half)
                    glVertex3f(bx + half, by - half, bz + half)
                
                glEnd()
    
    # Draw Minecraft-style roads (stone path blocks)
    glColor3f(0.4, 0.4, 0.4)
    size = game.open_world_block_size
    glBegin(GL_QUADS)
    for i, city in enumerate(game.open_world_cities[:-1]):
        next_city = game.open_world_cities[i + 1]
        dx = next_city['x'] - city['x']
        dy = next_city['y'] - city['y']
        dist = math.sqrt(dx*dx + dy*dy)
        steps = int(dist / 200)  # Less road blocks
        
        for step in range(0, steps, 2):  # Skip every other for performance
            t = step / steps
            road_x = city['x'] + dx * t
            road_y = city['y'] + dy * t
            
            # Draw stone block
            half = size / 2
            glVertex3f(road_x - half, road_y - half, -half)
            glVertex3f(road_x + half, road_y - half, -half)
            glVertex3f(road_x + half, road_y - half, half)
            glVertex3f(road_x - half, road_y - half, half)
    glEnd()
    
    # Draw cities as Minecraft-style structures
    for city in game.open_world_cities:
        dist_to_city = math.sqrt((game.open_world_x - city['x'])**2 + (game.open_world_y - city['y'])**2)
        
        # Build city with fewer blocks
        glColor3f(*city['color'])
        city_blocks = 3  # Reduced from 5
        glBegin(GL_QUADS)
        for bx in range(-city_blocks, city_blocks):
            for by in range(-city_blocks, city_blocks):
                if bx*bx + by*by > city_blocks*city_blocks:
                    continue
                
                # Single tall tower instead of multiple heights
                height = 5
                for h in range(height):
                    cx = city['x'] + bx * game.open_world_block_size
                    cy = city['y'] + by * game.open_world_block_size
                    cz = h * game.open_world_block_size
                    half = game.open_world_block_size * 0.45
                    
                    # Just draw top face for performance
                    glVertex3f(cx - half, cy - half, cz + half)
                    glVertex3f(cx + half, cy - half, cz + half)
                    glVertex3f(cx + half, cy + half, cz + half)
                    glVertex3f(cx - half, cy + half, cz + half)
        glEnd()
        glPopMatrix()
        
        # Check if player is in city - show interaction prompt
        if dist_to_city < city['radius']:
            # Draw 2D UI prompt
            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            gluOrtho2D(0, WIN_W, 0, WIN_H)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()
            
            draw_text_centered(WIN_W / 2, WIN_H - 150, f"Welcome to {city['name']}!",
                             font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.9, 0.3), shadow=True)
            draw_text_centered(WIN_W / 2, WIN_H - 190, "Press ENTER to start a race",
                             font=GLUT_BITMAP_HELVETICA_18, rgb=(1.0, 1.0, 1.0), shadow=True)
            
            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
    
    # Draw player kart at proper height
    player_z = 200  # Above the terrain
    glPushMatrix()
    glTranslatef(game.open_world_x, game.open_world_y, player_z)
    glRotatef(game.open_world_angle - 90, 0, 0, 1)
    glColor3f(*game.kart_color)
    glutSolidCube(40)
    glPopMatrix()
    
    # Draw 2D UI overlay
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    # Title
    draw_text_centered(WIN_W / 2, WIN_H - 40, "MINECRAFT OPEN WORLD",
                      font=GLUT_BITMAP_TIMES_ROMAN_24, rgb=(1.0, 0.8, 0.2), shadow=True)
    
    # Controls
    draw_text(20, WIN_H - 80, "W/S: Accelerate/Brake", rgb=(0.9, 0.9, 0.9))
    draw_text(20, WIN_H - 110, "A/D: Turn", rgb=(0.9, 0.9, 0.9))
    draw_text(20, WIN_H - 140, "ESC: Return to Menu", rgb=(0.9, 0.9, 0.9))
    
    # Minimap in corner
    minimap_x = WIN_W - 220
    minimap_y = 20
    minimap_size = 200
    minimap_scale = 0.02
    
    draw_rectangle(minimap_x, minimap_y, minimap_size, minimap_size, (0.1, 0.1, 0.15), filled=True, alpha=0.8)
    draw_rectangle(minimap_x, minimap_y, minimap_size, minimap_size, (1, 1, 1), filled=False, alpha=0.5)
    
    # Draw cities on minimap
    for city in game.open_world_cities:
        city_map_x = minimap_x + minimap_size/2 + (city['x'] - game.open_world_x) * minimap_scale
        city_map_y = minimap_y + minimap_size/2 + (city['y'] - game.open_world_y) * minimap_scale
        
        if minimap_x < city_map_x < minimap_x + minimap_size and minimap_y < city_map_y < minimap_y + minimap_size:
            glColor3f(*city['color'])
            glBegin(GL_TRIANGLES)
            for i in range(6):
                angle = (i / 6) * math.tau
                glVertex3f(city_map_x + math.cos(angle) * 8, city_map_y + math.sin(angle) * 8, 0.0)
                glVertex3f(city_map_x, city_map_y, 0.0)
                angle2 = ((i+1) / 6) * math.tau
                glVertex3f(city_map_x + math.cos(angle2) * 8, city_map_y + math.sin(angle2) * 8, 0.0)
            glEnd()
    
    # Draw player on minimap (center)
    glColor3f(1.0, 0.3, 0.3)
    glBegin(GL_TRIANGLES)
    glVertex3f(minimap_x + minimap_size/2, minimap_y + minimap_size/2 + 6, 0.0)
    glVertex3f(minimap_x + minimap_size/2 - 4, minimap_y + minimap_size/2 - 6, 0.0)
    glVertex3f(minimap_x + minimap_size/2 + 4, minimap_y + minimap_size/2 - 6, 0.0)
    glEnd()
    
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


if __name__ == "__main__":
    main()



