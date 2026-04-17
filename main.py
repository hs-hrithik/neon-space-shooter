import sys
import os
import random
import time
import math
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
# Explicitly import fonts to resolve IDE/linter "Could not find name" warnings
from OpenGL.GLUT.fonts import GLUT_BITMAP_HELVETICA_18, GLUT_BITMAP_HELVETICA_12, GLUT_BITMAP_TIMES_ROMAN_24

# Window dimensions
WIDTH, HEIGHT = 800, 600

# --- HIGH SCORE SYSTEM START ---
HIGH_SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "high_score.txt")

def load_high_score():
    """Loads high score from local text file"""
    if os.path.exists(HIGH_SCORE_FILE):
        try:
            with open(HIGH_SCORE_FILE, "r") as f:
                return int(f.read().strip())
        except:
            return 0
    return 0

def save_high_score(score):
    """Saves high score to local text file"""
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            f.write(str(score))
    except:
        pass
# --- HIGH SCORE SYSTEM END ---

# Game State Management
class GameState:
    def __init__(self):
        # Load high score once on startup
        self.high_score = load_high_score()
        self.reset()
        # Track key presses for smooth movement
        self.keys = {'a': False, 'd': False, 'left': False, 'right': False, 'space': False}
        self.last_shot_time = 0

    def reset(self):
        self.player_x = WIDTH / 2
        self.player_y = 50
        self.player_size = 15
        self.player_speed = 6.0
        
        self.bullets = []
        self.enemies = []
        self.particles = []
        
        # --- ENEMY BULLETS START ---
        self.enemy_bullets = []
        # --- ENEMY BULLETS END ---
        
        # --- BOSS SYSTEM START ---
        self.boss_active = False
        self.boss = None
        self.boss_threshold = 150
        self.bosses_defeated = 0
        # --- BOSS SYSTEM END ---
        
        # --- POWER-UP SYSTEM START ---
        self.powerups = []
        self.active_powerups = {}
        # --- POWER-UP SYSTEM END ---
        
        # --- COMBO SYSTEM START ---
        self.combo = 1
        self.last_kill_time = 0
        # --- COMBO SYSTEM END ---

        # --- SCREEN SHAKE START ---
        self.shake_magnitude = 0
        self.shake_duration = 0
        # --- SCREEN SHAKE END ---

        # Starfield background
        self.stars = [{'x': random.randint(0, WIDTH), 'y': random.randint(0, HEIGHT), 
                       'speed': random.uniform(0.5, 3.0), 'size': random.uniform(1, 3)} for _ in range(100)]
        
        self.score = 0
        self.game_over = False
        self.start_time = time.time()
        self.last_enemy_spawn = time.time()
        
        # Difficulty variables that scale over time
        self.base_enemy_speed = 2.0
        self.spawn_rate = 1.0 # starting spawn rate in seconds

state = GameState()

# Neon color palette
COLORS = [
    (0.0, 1.0, 1.0), # Cyan
    (1.0, 0.0, 1.0), # Magenta
    (1.0, 1.0, 0.0), # Yellow
    (0.0, 1.0, 0.2), # Neon Green
]

# --- POWER-UP SYSTEM START ---
POWERUP_TYPES = [
    {'type': 'rapid', 'color': (1.0, 0.5, 0.0), 'duration': 5.0}, # Orange
    {'type': 'double', 'color': (0.0, 1.0, 0.5), 'duration': 5.0},# Mint
    {'type': 'shield', 'color': (0.0, 0.5, 1.0), 'duration': 0}    # Blue (permanent until hit)
]
# --- POWER-UP SYSTEM END ---

def init():
    """Initialize OpenGL parameters"""
    glClearColor(0.02, 0.0, 0.05, 1.0) # Very dark purple/blue background
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIDTH, 0, HEIGHT)  # 2D Orthographic projection
    glMatrixMode(GL_MODELVIEW)
    
    # Enable blending for neon glow effect
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE) # Additive blending creates the "glow"
    
    # Smooth line and point drawing
    glEnable(GL_LINE_SMOOTH)
    glEnable(GL_POINT_SMOOTH)
    glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)

def draw_text(text, x, y, font, color=(1,1,1)):
    """Utility function to render text on the screen using GLUT"""
    glColor3f(*color)
    glRasterPos2f(x, y)
    for char in text:
        try:
            glutBitmapCharacter(font, ord(char))
        except:
            pass

def draw_circle(cx, cy, r, num_segments, fill=True):
    """Utility to draw a circle/polygon"""
    if fill:
        glBegin(GL_POLYGON)
    else:
        glBegin(GL_LINE_LOOP)
    for i in range(num_segments):
        theta = 2.0 * math.pi * float(i) / float(num_segments)
        x = r * math.cos(theta)
        y = r * math.sin(theta)
        glVertex2f(x + cx, y + cy)
    glEnd()

def draw_player():
    """Draw the triangular spaceship with glow and exhaust effects"""
    x, y, s = state.player_x, state.player_y, state.player_size
    
    # --- POWER-UP SYSTEM START ---
    # Draw shield aura if active
    if state.active_powerups.get('shield'):
        glColor4f(0.0, 0.5, 1.0, 0.4)
        draw_circle(x, y, s * 2.0, 16)
        glColor4f(0.0, 0.5, 1.0, 0.8)
        glLineWidth(2.0)
        draw_circle(x, y, s * 2.0, 16, fill=False)
    # --- POWER-UP SYSTEM END ---
    
    # Ship Outer Glow
    glColor4f(0.0, 0.8, 1.0, 0.3)
    glBegin(GL_TRIANGLES)
    glVertex2f(x, y + s * 1.5)
    glVertex2f(x - s * 1.2, y - s)
    glVertex2f(x + s * 1.2, y - s)
    glEnd()

    # Ship Core
    glColor4f(0.0, 1.0, 1.0, 1.0)
    glBegin(GL_TRIANGLES)
    glVertex2f(x, y + s)
    glVertex2f(x - s, y - s)
    glVertex2f(x + s, y - s)
    glEnd()
    
    # Engine exhaust flicker
    glColor4f(1.0, 0.5, 0.0, random.uniform(0.4, 0.9))
    glBegin(GL_TRIANGLES)
    glVertex2f(x - s/2.5, y - s)
    glVertex2f(x + s/2.5, y - s)
    glVertex2f(x, y - s - random.uniform(10, 25))
    glEnd()

def draw_bullets():
    """Render player bullets with a glowing trail"""
    for b in state.bullets:
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glPointSize(3.0)
        glBegin(GL_POINTS)
        glVertex2f(b['x'], b['y'])
        glEnd()
        
        glColor4f(0.0, 1.0, 1.0, 0.6)
        glLineWidth(2.0)
        glBegin(GL_LINES)
        glVertex2f(b['x'], b['y'])
        glVertex2f(b['x'], b['y'] - 15)
        glEnd()

# --- ENEMY BULLETS START ---
def draw_enemy_bullets():
    """Render enemy/boss bullets falling down screen"""
    for eb in state.enemy_bullets:
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glPointSize(3.0)
        glBegin(GL_POINTS)
        glVertex2f(eb['x'], eb['y'])
        glEnd()
        
        c = eb['color']
        glColor4f(c[0], c[1], c[2], 0.7)
        glLineWidth(2.0)
        glBegin(GL_LINES)
        glVertex2f(eb['x'], eb['y'])
        glVertex2f(eb['x'], eb['y'] + 10)
        glEnd()
# --- ENEMY BULLETS END ---

def draw_enemies():
    """Render descending enemies with a neon halo"""
    for e in state.enemies:
        x, y, s, c = e['x'], e['y'], e['size'], e['color']
        
        # Additive Glow
        glColor4f(c[0], c[1], c[2], 0.3)
        draw_circle(x, y, s * 1.4, 16) 
        
        # Solid Hexagon Outline
        glColor4f(c[0], c[1], c[2], 1.0)
        glLineWidth(2.5)
        if e['type'] == 'fast':
            draw_circle(x, y, s, 3, fill=False) # Triangle for fast
        elif e['type'] == 'tank':
            draw_circle(x, y, s, 4, fill=False) # Square/Diamond for tank
            glColor4f(c[0], c[1], c[2], 0.5)
            draw_circle(x, y, s * (e['hp'] / 3.0), 4, fill=True)
        else:
            draw_circle(x, y, s, 6, fill=False) # Hexagon for normal

# --- BOSS SYSTEM START ---
def draw_boss():
    """Renders the Boss entity and its health bar at the top of the screen"""
    if not state.boss_active or not state.boss: return
    b = state.boss
    x, y, s, c = b['x'], b['y'], b['size'], b['color']
    
    # Outer dangerous glow
    glColor4f(c[0], c[1], c[2], 0.4)
    draw_circle(x, y, s * 1.6, 32)
    # Boss body
    glColor4f(c[0], c[1], c[2], 1.0)
    glLineWidth(3.0)
    draw_circle(x, y, s, 8, fill=False) # Octagon
    # Inner moving core
    glColor4f(1.0, 1.0, 1.0, 0.8)
    draw_circle(x, y, s * 0.4 + math.sin(b['time']*5)*5, 4, fill=False)
    
    # Boss Health bar rendering logic
    hp_pct = max(0.0, b['hp'] / float(b['max_hp']))
    bar_width = 400
    bar_height = 15
    bar_x = WIDTH / 2 - bar_width / 2
    bar_y = HEIGHT - 40
    
    # HP Bar Border
    glColor4f(1.0, 1.0, 1.0, 0.8)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    glVertex2f(bar_x, bar_y)
    glVertex2f(bar_x + bar_width, bar_y)
    glVertex2f(bar_x + bar_width, bar_y + bar_height)
    glVertex2f(bar_x, bar_y + bar_height)
    glEnd()
    
    # HP Bar Fill
    glColor4f(1.0, 0.0, 0.0, 0.8)
    glBegin(GL_QUADS)
    glVertex2f(bar_x, bar_y)
    glVertex2f(bar_x + bar_width * hp_pct, bar_y)
    glVertex2f(bar_x + bar_width * hp_pct, bar_y + bar_height)
    glVertex2f(bar_x, bar_y + bar_height)
    glEnd()
    
    draw_text("WARNING: BOSS", bar_x, bar_y + 20, GLUT_BITMAP_HELVETICA_18, (1, 0.2, 0.2))
# --- BOSS SYSTEM END ---

def draw_powerups():
    for p in state.powerups:
        x, y, c = p['x'], p['y'], p['color']
        glColor4f(c[0], c[1], c[2], 0.5)
        draw_circle(x, y, 15, 8)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        draw_circle(x, y, 8, 8, fill=False)
        glLineWidth(2.0)
        draw_text(p['type'][0].upper(), x - 4, y - 5, GLUT_BITMAP_HELVETICA_12, c)

def draw_particles():
    glPointSize(2.5)
    glBegin(GL_POINTS)
    for p in state.particles:
        c = p['color']
        glColor4f(c[0], c[1], c[2], p['life']) 
        glVertex2f(p['x'], p['y'])
    glEnd()

def draw_stars():
    glPointSize(1.0)
    glBegin(GL_POINTS)
    for star in state.stars:
        bright = random.uniform(0.2, 0.8) + (star['speed'] * 0.1)
        glColor4f(1.0, 1.0, 1.0, bright)
        glVertex2f(star['x'], star['y'])
    glEnd()

def display():
    glClear(GL_COLOR_BUFFER_BIT)
    
    glPushMatrix()
    if state.shake_duration > 0:
        shake_x = random.uniform(-state.shake_magnitude, state.shake_magnitude)
        shake_y = random.uniform(-state.shake_magnitude, state.shake_magnitude)
        glTranslatef(shake_x, shake_y, 0)

    draw_stars()
    
    if not state.game_over:
        draw_powerups()
        draw_player()
        draw_bullets()
        draw_enemy_bullets() # --- ENEMY BULLETS ---
        draw_enemies()
        draw_boss() # --- BOSS SYSTEM ---
        draw_particles()
        
        # In-Game UI
        draw_text(f"SCORE: {state.score}", 20, HEIGHT - 30, GLUT_BITMAP_HELVETICA_18, (1.0, 1.0, 1.0))
        # --- HIGH SCORE SYSTEM START ---
        draw_text(f"HI-SCORE: {state.high_score}", 20, HEIGHT - 55, GLUT_BITMAP_HELVETICA_12, (0.7, 0.7, 0.7))
        # --- HIGH SCORE SYSTEM END ---
        
        if state.combo > 1:
            draw_text(f"COMBO x{state.combo}!", 20, HEIGHT - 80, GLUT_BITMAP_HELVETICA_18, (1.0, 1.0, 0.0))
            
        y_offset = HEIGHT - 30
        for p_type, end_time in state.active_powerups.items():
            if p_type == 'shield':
                if end_time:
                    draw_text("SHIELD ACTIVE", WIDTH - 150, y_offset, GLUT_BITMAP_HELVETICA_18, (0.0, 0.5, 1.0))
                    y_offset -= 30
            else:
                rem = max(0, int(end_time - time.time()))
                if rem > 0:
                    draw_text(f"{p_type.upper()}: {rem}s", WIDTH - 150, y_offset, GLUT_BITMAP_HELVETICA_18, (0.0, 1.0, 0.5))
                    y_offset -= 30
        
    else:
        draw_particles()
        draw_text("GAME OVER", WIDTH/2 - 60, HEIGHT/2 + 20, GLUT_BITMAP_TIMES_ROMAN_24, (1.0, 0.2, 0.2))
        draw_text(f"FINAL SCORE: {state.score}", WIDTH/2 - 70, HEIGHT/2 - 20, GLUT_BITMAP_HELVETICA_18, (1.0, 1.0, 1.0))
        # --- HIGH SCORE SYSTEM START ---
        draw_text(f"HIGH SCORE: {state.high_score}", WIDTH/2 - 70, HEIGHT/2 - 45, GLUT_BITMAP_HELVETICA_12, (0.7, 0.7, 0.7))
        draw_text("Press 'R' to Restart", WIDTH/2 - 80, HEIGHT/2 - 70, GLUT_BITMAP_HELVETICA_18, (1.0, 1.0, 0.0))
        # --- HIGH SCORE SYSTEM END ---
        
    glPopMatrix()
    glutSwapBuffers()

def create_explosion(x, y, color):
    for _ in range(25):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.0, 6.0)
        state.particles.append({
            'x': x, 'y': y,
            'vx': math.cos(angle) * speed,
            'vy': math.sin(angle) * speed,
            'life': 1.0,
            'decay': random.uniform(0.01, 0.04),
            'color': color
        })

def spawn_enemies():
    curr_time = time.time()
    elapsed_time = curr_time - state.start_time
    
    # Pause normal spawns when boss is active
    if state.boss_active:
        return
        
    current_spawn_rate = max(0.25, state.spawn_rate - (elapsed_time * 0.015))
    
    # --- BOSS SYSTEM START ---
    if state.score >= state.boss_threshold:
        state.boss_active = True
        state.enemies = [] # Clean minor enemies when Boss appears
        # Boss HP scales for the consecutive bosses (base 20+)
        hp = 20 + state.bosses_defeated * 15
        state.boss = {
            'x': WIDTH / 2,
            'y': HEIGHT + 100,
            'target_y': HEIGHT - 120,
            'hp': hp,
            'max_hp': hp,
            'color': (1.0, 0.0, 0.2), # Red
            'size': 40.0,
            'time': 0.0
        }
        return
    # --- BOSS SYSTEM END ---
    
    if curr_time - state.last_enemy_spawn > current_spawn_rate:
        etype = random.choices(['normal', 'fast', 'tank'], weights=[70, 20, 10])[0]
        base_speed = state.base_enemy_speed + (elapsed_time * 0.03) + random.uniform(-0.5, 1.0)
        
        if etype == 'fast':
            size = random.uniform(8, 12)
            speed = base_speed * 1.5
            hp = 1
            color = (1.0, 0.0, 0.2)
        elif etype == 'tank':
            size = random.uniform(20, 30)
            speed = base_speed * 0.6
            hp = 3
            color = (1.0, 0.5, 0.0)
        else:
            size = random.uniform(12, 18)
            speed = base_speed
            hp = 1
            color = random.choice(COLORS)
            
        # --- ENEMY MOVEMENT PATTERNS START ---
        # Generate what movement pattern this enemy will lock on to
        pattern = random.choices(['straight', 'sine', 'zigzag'], weights=[60, 20, 20])[0]
        start_x = random.randint(int(size + 10), int(WIDTH - size - 10))
        # --- ENEMY MOVEMENT PATTERNS END ---
        
        state.enemies.append({
            'x': start_x,
            'start_x': start_x,
            'y': HEIGHT + size,
            'size': size,
            'speed': speed,
            'color': color,
            'type': etype,
            'hp': hp,
            'pattern': pattern,
            'time_alive': 0.0
        })
        state.last_enemy_spawn = curr_time

def collision_detection():
    bullets_to_remove = []
    enemies_to_remove = []
    curr_time = time.time()
    
    # Check Bullets vs Enemies
    for i, b in enumerate(state.bullets):
        for j, e in enumerate(state.enemies):
            if j in enemies_to_remove: continue
            
            dist = math.hypot(b['x'] - e['x'], b['y'] - e['y'])
            if dist < e['size'] + 5:
                bullets_to_remove.append(i)
                e['hp'] -= 1
                if e['hp'] <= 0:
                    enemies_to_remove.append(j)
                    create_explosion(e['x'], e['y'], e['color'])
                    
                    if curr_time - state.last_kill_time < 2.0:
                        state.combo += 1
                    else:
                        state.combo = 1
                    state.last_kill_time = curr_time
                    state.score += 10 * state.combo
                    
                    state.shake_magnitude = 3.0
                    state.shake_duration = 0.1

                    if random.random() < 0.1:
                        ptype = random.choice(POWERUP_TYPES)
                        state.powerups.append({
                            'x': e['x'], 'y': e['y'],
                            'speed': 2.0,
                            'type': ptype['type'],
                            'color': ptype['color'],
                            'duration': ptype['duration']
                        })
                else:
                    create_explosion(b['x'], b['y'], (1.0, 1.0, 1.0))
                break # Prevents bullet from hitting multiple enemies at the exact same frame
                
        # --- BOSS SYSTEM START ---
        # Check Bullet vs Boss collision
        if state.boss_active and state.boss and i not in bullets_to_remove:
            dist = math.hypot(b['x'] - state.boss['x'], b['y'] - state.boss['y'])
            if dist < state.boss['size'] + 5:
                bullets_to_remove.append(i)
                state.boss['hp'] -= 1
                create_explosion(b['x'], b['y'], (1.0, 1.0, 1.0))
                
                # Boss dead logic
                if state.boss['hp'] <= 0:
                    create_explosion(state.boss['x'], state.boss['y'], state.boss['color'])
                    state.score += 50 * state.combo # Massive bonus
                    state.boss_active = False
                    state.bosses_defeated += 1
                    state.boss_threshold = state.score + 150 # Schedule next boss
                    state.boss = None
                    state.shake_magnitude = 20.0 # Huge shake
                    state.shake_duration = 0.5
        # --- BOSS SYSTEM END ---

    for i in sorted(bullets_to_remove, reverse=True):
        if i < len(state.bullets):
            state.bullets.pop(i)
    for j in sorted(enemies_to_remove, reverse=True):
        if j < len(state.enemies):
            state.enemies.pop(j)

    def kill_player():
        """Helper to process player death or shield consumption cleanly"""
        if state.active_powerups.get('shield'):
            state.active_powerups['shield'] = False
            state.shake_magnitude = 10.0
            state.shake_duration = 0.3
            return False
        else:
            state.game_over = True
            create_explosion(state.player_x, state.player_y, (0.0, 1.0, 1.0))
            state.shake_magnitude = 15.0
            state.shake_duration = 0.5
            # --- HIGH SCORE SYSTEM START ---
            if state.score > state.high_score:
                state.high_score = state.score
                save_high_score(state.high_score)
            # --- HIGH SCORE SYSTEM END ---
            return True

    # Check Player vs Enemies
    for j, e in enumerate(state.enemies):
        dist = math.hypot(state.player_x - e['x'], state.player_y - e['y'])
        if dist < e['size'] + state.player_size - 6:
            if not kill_player():
                state.enemies.pop(j)
                create_explosion(e['x'], e['y'], (0.0, 0.5, 1.0))
            break
            
    # --- ENEMY BULLETS START ---
    # Check Player vs Enemy Bullets!
    enemy_bullets_removed = []
    for j, eb in enumerate(state.enemy_bullets):
        dist = math.hypot(state.player_x - eb['x'], state.player_y - eb['y'])
        if dist < state.player_size + 3:
            if not kill_player():
                enemy_bullets_removed.append(j)
                create_explosion(eb['x'], eb['y'], (0.0, 0.5, 1.0))
            break
            
    for j in sorted(enemy_bullets_removed, reverse=True):
        if j < len(state.enemy_bullets):
            state.enemy_bullets.pop(j)
    # --- ENEMY BULLETS END ---
    
    # Check Player vs Boss!
    if state.boss_active and state.boss:
        dist = math.hypot(state.player_x - state.boss['x'], state.player_y - state.boss['y'])
        if dist < state.boss['size'] + state.player_size - 10:
            kill_player()

    # Check Player vs Powerups
    powerups_to_remove = []
    for i, p in enumerate(state.powerups):
        dist = math.hypot(state.player_x - p['x'], state.player_y - p['y'])
        if dist < 15 + state.player_size:
            powerups_to_remove.append(i)
            if p['type'] == 'shield':
                state.active_powerups['shield'] = True
            else:
                state.active_powerups[p['type']] = curr_time + p['duration']
            create_explosion(p['x'], p['y'], p['color']) 
            
    for i in sorted(powerups_to_remove, reverse=True):
        if i < len(state.powerups):
            state.powerups.pop(i)

def update(value):
    curr_time = time.time()
    
    if not state.game_over:

        if state.keys['a'] or state.keys['left']: state.player_x -= state.player_speed
        if state.keys['d'] or state.keys['right']: state.player_x += state.player_speed
        state.player_x = max(state.player_size, min(WIDTH - state.player_size, state.player_x))

        if state.keys['space']:
            fire_rate = 0.06 if state.active_powerups.get('rapid', 0) > curr_time else 0.12
            if curr_time - state.last_shot_time > fire_rate:
                if state.active_powerups.get('double', 0) > curr_time:
                    state.bullets.append({'x': state.player_x - 10, 'y': state.player_y + state.player_size})
                    state.bullets.append({'x': state.player_x + 10, 'y': state.player_y + state.player_size})
                else:
                    state.bullets.append({'x': state.player_x, 'y': state.player_y + state.player_size})
                state.last_shot_time = curr_time
                
        keys_to_remove = []
        for k, v in state.active_powerups.items():
            if k != 'shield' and v <= curr_time: keys_to_remove.append(k)
        for k in keys_to_remove: del state.active_powerups[k]
            
        for p in state.powerups: p['y'] -= p['speed']
        state.powerups = [p for p in state.powerups if p['y'] > -20]
                
        for b in state.bullets: b['y'] += 12.0
        state.bullets = [b for b in state.bullets if b['y'] < HEIGHT + 20]
        
        # --- ENEMY BULLETS START ---
        for eb in state.enemy_bullets: eb['y'] -= 6.0
        state.enemy_bullets = [eb for eb in state.enemy_bullets if eb['y'] > -20]
        # --- ENEMY BULLETS END ---
        
        spawn_enemies()
        
        # --- ENEMY MOVEMENT PATTERNS START ---
        for e in state.enemies:
            e['time_alive'] += 0.016
            e['y'] -= e['speed']
            
            # Apply movement patterns
            if e['pattern'] == 'sine':
                e['x'] = e['start_x'] + math.sin(e['time_alive'] * 3.0) * 80
            elif e['pattern'] == 'zigzag':
                # Quick triangular wave
                period = 1.5
                phase = (e['time_alive'] % period) / period
                e['x'] = e['start_x'] + (abs(phase * 2 - 1) - 0.5) * 150
            
            # Allow enemies to randomly shoot straight down
            if random.random() < 0.005: 
                state.enemy_bullets.append({'x': e['x'], 'y': e['y'] - e['size'], 'color': e['color']})
        # --- ENEMY MOVEMENT PATTERNS END ---
                
        state.enemies = [e for e in state.enemies if e['y'] > -20]
        
        # --- BOSS SYSTEM START ---
        if state.boss_active and state.boss:
            b = state.boss
            b['time'] += 0.016
            
            # Boss enter screen animation (target tracking)
            if b['y'] > b['target_y']:
                b['y'] -= 2.0
            else:
                # Hover left and right infinitely
                b['x'] = (WIDTH / 2) + math.sin(b['time'] * 1.5) * (WIDTH / 2 - 60)
                
            # Boss shooting (high rate, dual cannons)
            if random.random() < 0.05:
                state.enemy_bullets.append({'x': b['x'] - 20, 'y': b['y'] - b['size'], 'color': b['color']})
                state.enemy_bullets.append({'x': b['x'] + 20, 'y': b['y'] - b['size'], 'color': b['color']})
        # --- BOSS SYSTEM END ---
        
        if state.combo > 1 and curr_time - state.last_kill_time >= 2.0:
            state.combo = 1 

        collision_detection()

    if state.shake_duration > 0:
        state.shake_duration -= 0.016
        if state.shake_duration < 0:
            state.shake_magnitude = 0
            state.shake_duration = 0

    for p in state.particles:
        p['x'] += p['vx']
        p['y'] += p['vy']
        p['life'] -= p['decay']
    state.particles = [p for p in state.particles if p['life'] > 0]
    
    for s in state.stars:
        s['y'] -= s['speed']
        if s['y'] < 0:
            s['y'] = HEIGHT
            s['x'] = random.randint(0, WIDTH)
            
    glutPostRedisplay()
    glutTimerFunc(16, update, 0) 

def keyboard(key, x, y):
    try: key_lower = key.lower()
    except AttributeError: key_lower = key
        
    if key_lower == b'a': state.keys['a'] = True
    elif key_lower == b'd': state.keys['d'] = True
    elif key_lower == b' ': state.keys['space'] = True
    elif key_lower == b'r' and state.game_over: state.reset()
    elif key == b'\x1b': sys.exit()

def keyboard_up(key, x, y):
    try: key_lower = key.lower()
    except: key_lower = key
        
    if key_lower == b'a': state.keys['a'] = False
    elif key_lower == b'd': state.keys['d'] = False
    elif key_lower == b' ': state.keys['space'] = False

def special_keys(key, x, y):
    if key == GLUT_KEY_LEFT: state.keys['left'] = True
    elif key == GLUT_KEY_RIGHT: state.keys['right'] = True

def special_keys_up(key, x, y):
    if key == GLUT_KEY_LEFT: state.keys['left'] = False
    elif key == GLUT_KEY_RIGHT: state.keys['right'] = False

def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_MULTISAMPLE)
    glutInitWindowSize(WIDTH, HEIGHT)
    glutCreateWindow(b"2D Neon Space Shooter - Boss Edition")
    
    init()
    
    glutDisplayFunc(display)
    glutKeyboardFunc(keyboard)
    glutKeyboardUpFunc(keyboard_up)
    glutSpecialFunc(special_keys)
    glutSpecialUpFunc(special_keys_up)
    
    glutTimerFunc(0, update, 0)
    glutMainLoop()

if __name__ == '__main__':
    main()
