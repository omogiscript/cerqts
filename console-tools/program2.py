# Builds the text of examples/console2.asm and console3.asm (the dodge and chase programs) for gen2.py, and assembles them
# the way src/code/asm.oms does. One loop, no subroutines: every sprite move is straight-line code made of fused instructions
# (a PLOT and a step in one instruction), each of which can be made conditional by the condition byte.
import itertools

# ---- the instruction set ----------------------------------------------------------------------------------------
# byte order inside a .op line: ext, opcode, argument, condition
#   ext       bits 0-1 shade   bit 2 value (SETF) or sign (BTN, CHASE)   bit 3 NOT   bit 4 axis (0 = X, 1 = Y)
#             bits 5-6 flag number   bit 7 toggle (level 3)
#   opcode    bit 0 ADDX   1 ADDY   2 PLOT   3 JUMP   4 SETF   5 LD   6 LATCH   7 SEL
#   condition bit 0 BTN (a button: axis and sign pick R L D U)   1 HIT   2 FLAG   3 EQ   4 FEQ (flag and EQ)   5 CHASE (level 3)
SUFFIX = {   # cond bit, axis, sign, neg, takes a flag number
    '':     (0, 0, 0, 0, 0),
    '_R':   (1, 0, 0, 0, 0), '_L': (1, 0, 1, 0, 0), '_D': (1, 1, 0, 0, 0), '_U': (1, 1, 1, 0, 0),
    '_HIT': (2, 0, 0, 0, 0),
    '_F':   (4, 0, 0, 0, 1), '_NF': (4, 0, 0, 1, 1),
    '_CR':  (32, 0, 0, 0, 0), '_CL': (32, 0, 1, 0, 0), '_CD': (32, 1, 0, 0, 0), '_CU': (32, 1, 1, 0, 0),
    # level 4: the same chase, but vertical first (ext bit 5 set); NEAR / FAR (within 8 of the player on both axes); a random direction
    '_YR':  (32, 0, 0, 0, 0), '_YL': (32, 0, 1, 0, 0), '_YD': (32, 1, 0, 0, 0), '_YU': (32, 1, 1, 0, 0),
    '_NR':  (64, 0, 0, 0, 0), '_FR': (64, 0, 0, 1, 0),
    '_RR':  (128, 0, 0, 0, 0), '_RL': (128, 0, 1, 0, 0), '_RD': (128, 1, 0, 0, 0), '_RU': (128, 1, 1, 0, 0),
}
YFIRST = ('_YR', '_YL', '_YD', '_YU')           # ext bit 5 (the IDX0 bit, unused by an add) says: close the Y gap first
BASE = {'ADDX': 0x01, 'ADDY': 0x02, 'ADDXY': 0x03, 'LDX': 0x21, 'LDY': 0x22, 'LDXY': 0x23,
        'PUT': 0x04, 'PUTX': 0x05, 'PUTY': 0x06, 'PUTXY': 0x07, 'JUMP': 0x08}

def b8(n): return format(n, '08b')
def spec(name):
    """-> opcode, cond, axis, sign/value, neg, toggle, has shade, has flag number, argument pattern, extra ext bits"""
    if name in ('SEL', 'LATCH'): return (0x80 if name == 'SEL' else 0x40, 0, 0, 0, 0, 0, 0, 0, 'n' * 8 if name == 'SEL' else '0' * 8, 0)
    if name == 'TOG': return (0x10, 0, 0, 1, 0, 1, 0, 1, '0' * 8, 0)
    if name.startswith('SETF'):
        val = int(name[4]); rest = name[5:]
        if rest == '': return (0x10, 0, 0, val, 0, 0, 0, 1, '0' * 8, 0)
        kind, axis = rest[1:-1], 'XY'.index(rest[-1])
        if kind == 'EQ': return (0x10, 8, axis, val, 0, 0, 0, 1, '00nnnnnn', 0)
        if kind == 'FEQ': return (0x10, 16, axis, val, 0, 0, 0, 1, 'kknnnnnn', 0)
    for sfx in sorted(SUFFIX, key=len, reverse=True):
        base = name[:-len(sfx)] if sfx else name
        if (sfx == '' or name.endswith(sfx)) and base in BASE:
            cond, axis, sign, neg, idx = SUFFIX[sfx]
            shade = base.startswith('PUT')
            step = base not in ('PUT',)
            return (BASE[base], cond, axis, sign, neg, 0, int(shade), idx, 'n' * 8 if step else '0' * 8, 32 if sfx in YFIRST else 0)
    raise KeyError(name)
def op_line(name):
    opc, cond, axis, sv, neg, tog, shade, idx, argp, more = spec(name)
    ext = str(tog) + ('ii' if idx else format(more >> 5 & 3, '02b')) + str(axis) + str(neg) + str(sv) + ('ss' if shade else '00')
    return '.op %-10s %s %s %s %s' % (name, ext, b8(opc), argp, b8(cond))

# ---- sprites ---------------------------------------------------------------------------------------------------------
DIAMOND = [(0, 0, 3), (0, -1, 2), (1, 0, 2), (0, 1, 2), (-1, 0, 2)]       # player: dark centre, grey arms
RING = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]   # mob: hollow 3x3 square
MOB = 2

def mv(a, b, sfx=''):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == dy == 0: return []
    if dx == dy: return [('ADDXY' + sfx, dx & 255)]
    return ([('ADDX' + sfx, dx & 255)] if dx else []) + ([('ADDY' + sfx, dy & 255)] if dy else [])

def plan(order, start, end, sfx=''):
    """instructions that visit order (x, y, shade) from start, plot each, and finish on end"""
    pos, out = start, []
    for i, (x, y, s) in enumerate(order):
        out += mv(pos, (x, y), sfx); pos = (x, y)
        nxt = order[i + 1][:2] if i + 1 < len(order) else end
        dx, dy = nxt[0] - x, nxt[1] - y
        if dx == 0 and dy == 0: out.append(('PUT' + sfx, s))
        elif dy == 0: out.append(('PUTX' + sfx, s, dx & 255)); pos = nxt
        elif dx == 0: out.append(('PUTY' + sfx, s, dy & 255)); pos = nxt
        elif dx == dy: out.append(('PUTXY' + sfx, s, dx & 255)); pos = nxt
        else: out.append(('PUT' + sfx, s))
    return out + mv(pos, end, sfx)

def best(cells, start, end, sfx=''):
    bo, bn = None, 10 ** 9
    for o in itertools.permutations(cells):
        n = len(plan(o, start, end, sfx))
        if n < bn: bo, bn = o, n
    return plan(bo, start, end, sfx)

def diamond_move(dx, dy):
    old = {(x, y): s for x, y, s in DIAMOND}
    new = {(x + dx, y + dy): s for x, y, s in DIAMOND}
    return [(p[0], p[1], 0) for p in old if p not in new] + [(p[0], p[1], s) for p, s in new.items() if old.get(p) != s]

def ring_walk(shade, from_centre=True):
    """(centre ->) top left, plot the eight ring cells, end on the top left"""
    steps = [(1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (-1, 0), (0, -1), (0, -1)]
    out = [('ADDXY', 255)] if from_centre else []
    for dx, dy in steps: out.append(('PUTX' if dx else 'PUTY', shade, (dx if dx else dy) & 255))
    return out
def mob_draw(shade): return ring_walk(shade) + [('ADDXY', 1)]

# ---- the games -----------------------------------------------------------------------------------------------------
START = (32, 32)
# flags of a mob (0..3). A rect mob uses them as "moving +x, +y, -x, -y"; a diag mob uses 0 = moving +x and 1 = moving +y.
LEVELS = {
    2: [dict(kind='rect', cw=True,  x=(6, 56),  y=(4, 12),  start=(6, 4),   flag=0, note='walks round a box along the top, clockwise'),
        dict(kind='rect', cw=False, x=(52, 60), y=(20, 58), start=(60, 58), flag=3, note='walks round a tall box on the right, anticlockwise'),
        dict(kind='diag', x=(4, 44), y=(18, 58), start=(10, 50), flags=(0,),  note='bounces diagonally')],
    3: [dict(kind='rect', cw=True,  x=(6, 56),  y=(4, 12),  start=(6, 4),   flag=0, note='walks round a box along the top, clockwise'),
        dict(kind='chase', start=(56, 56), note='chases you, one step along one axis at a time, every other frame'),
        dict(kind='diag', x=(4, 44), y=(18, 58), start=(10, 50), flags=(0,),  note='bounces diagonally')],
}
CHASE_PERIOD_FLAG = 0
# level 4: four chasers, each with its own rule. prio: which gap it closes first; mode: chase always, chase only when far (and wander when
# near), or chase only when near (and wander when far). shade: the two dark shades tell the pure chasers from the mixed ones.
LEVELS[4] = [
    dict(kind='ai', name='Blinky', start=(58, 6),  shade=3, prio='x', mode='chase', note='Blinky chases you along x first, every other frame'),
    dict(kind='ai', name='Pinky',  start=(6, 58),  shade=3, prio='y', mode='chase', note='Pinky chases you along y first, every other frame'),
    dict(kind='ai', name='Clyde',  start=(58, 58), shade=2, prio='x', mode='far',   note='Clyde chases you while you are far and wanders when you are near'),
    dict(kind='ai', name='Guard',  start=(6, 6),   shade=2, prio='y', mode='near',  note='Guard wanders until you come near, then chases you'),
]
LEVELS[5] = LEVELS[4]
LEVELS[6] = LEVELS[4]
LEVELS[7] = LEVELS[4]
LEVELS[8] = LEVELS[4]

# ---- level 8: event sounds. The chip plays short patterns on a buzzer: a pattern is up to 8 steps of (divisor, length) kept after the
# program like the font: the divisors at SND_BASE + 8 * event + step, the lengths (in 1/16 s, minus one; 15 ends the pattern) 64 bytes on.
# The tone is SND_HZ / (2 * N): at the game's own 3000 Hz that gives 750, 500, 375, 300, 250 ... Hz; a faster sound clock gives true notes. ----
SND_HZ = 3000
SND_SU = round(SND_HZ / 16)                 # clocks of the sound clock in one length unit (1/16 s)
SND_BASE = 1280
EV_START, EV_TIER, EV_LOSE, EV_WIN = 0, 1, 2, 3        # the events
PATTERNS = {                                # (frequency in Hz, 0 for a rest; length in 1/16 s)
    EV_START: [(300, 2), (375, 2), (500, 2), (750, 4)],                                   # the game begins: going up
    EV_TIER:  [(500, 1), (0, 1), (750, 3)],                                               # the chasers got faster: two quick beeps
    EV_LOSE:  [(750, 2), (500, 2), (375, 2), (300, 2), (250, 2), (200, 2), (150, 4)],     # you were caught: going down
    EV_WIN:   [(375, 2), (500, 2), (750, 2), (0, 1), (750, 2), (500, 1), (750, 5)]}       # you are in the table
def snd_div(freq):
    return 0 if freq == 0 else max(1, round(SND_HZ / (2 * freq))) - 1      # the divisor register holds N - 1; 0 is a rest
def snd_bytes():
    d = {}
    for ev in range(4):
        steps = PATTERNS[ev]
        for st in range(8):
            f, ln = steps[st] if st < len(steps) else (0, 0)
            d[SND_BASE + 8 * ev + st] = snd_div(f)
            d[SND_BASE + 64 + 8 * ev + st] = (ln - 1) if st < len(steps) else 15
    return d

# ---- level 6: text on the screen. The chip draws 4 x 8 pixel cells (a 3 x 5 glyph and a blank column and rows) from data kept after the
# program in the .bin: a layout (4 bytes per cell: position, source, 2 spare) at HUD_BASE and a font (8 bytes per glyph) at FONT_BASE ----
HUD_BASE, FONT_BASE = 512, 1024
GLYPHS = {      # code: five rows of three pixels, left to right; codes 0..9 are the digits, 10 a point, 11 blank, 12 a dash
    0: ('###', '#.#', '#.#', '#.#', '###'), 1: ('.#.', '##.', '.#.', '.#.', '###'), 2: ('###', '..#', '###', '#..', '###'),
    3: ('###', '..#', '###', '..#', '###'), 4: ('#.#', '#.#', '###', '..#', '..#'), 5: ('###', '#..', '###', '..#', '###'),
    6: ('###', '#..', '###', '#.#', '###'), 7: ('###', '..#', '..#', '.#.', '.#.'), 8: ('###', '#.#', '###', '#.#', '###'),
    9: ('###', '#.#', '###', '..#', '###'), 10: ('...', '...', '...', '...', '.#.'), 11: ('...',) * 5, 12: ('...', '...', '###', '...', '...')}
POINT, BLANK = 10, 11
def const_src(code): return code ^ 0b1011            # a constant character is stored xor 11, so that a record of zeros is a blank
def timer_src(j): return 0x40 | j                    # digit j (0 = tenths) of the run time
def table_src(e, j): return 0x80 | (e << 2) | j      # digit j of entry e of the table
def hud_cells():
    """-> [(x cell 0..15, line 0..7, source byte)]: the live time at the top middle (cells 0 to 4), then the table in two columns"""
    cells = [(6, 0, timer_src(3)), (7, 0, timer_src(2)), (8, 0, timer_src(1)), (9, 0, const_src(POINT)), (10, 0, timer_src(0))]      # top middle: no corner is there
    for e in range(1, 11):
        x, line = 8 * ((e - 1) // 5), 2 + (e - 1) % 5
        cells += [(x, line, const_src(1 if e == 10 else BLANK)), (x + 1, line, const_src(e % 10))]
        cells += [(x + 3, line, table_src(e, 3)), (x + 4, line, table_src(e, 2)), (x + 5, line, table_src(e, 1)),
                  (x + 6, line, const_src(POINT)), (x + 7, line, table_src(e, 0))]
    return cells
HUD_CELLS = len(hud_cells())
def hud_bytes():
    """-> {flat address: byte}"""
    d = {}
    for k, (x, line, src) in enumerate(hud_cells()): d[HUD_BASE + 4 * k] = (line << 4) | x; d[HUD_BASE + 4 * k + 1] = src
    for code, rows in GLYPHS.items():
        for r, row in enumerate(rows): d[FONT_BASE + code * 8 + r] = sum(1 << c for c, ch in enumerate(row) if ch == '#')
    return d
WANDER_STEPS = 2          # a wanderer takes this many steps in its random direction each frame

def fmt(ins, note=''):
    name, *args = ins
    return '        %-10s %s' % (name, ', '.join(str(a) for a in args)) + ('' if not note else '    ; ' + note)

def rect_rules(m):
    """turn at the corners: (from flag, to flag, axis, limit); the test is 'flag from is set and X (or Y) is at the limit'"""
    (xl, xh), (yl, yh) = m['x'], m['y']
    if m['cw']: return [(0, 1, 'X', xh), (1, 2, 'Y', yh), (2, 3, 'X', xl), (3, 0, 'Y', yl)]
    return [(3, 2, 'Y', yl), (2, 1, 'X', xl), (1, 0, 'Y', yh), (0, 3, 'X', xh)]

def program(level):
    """lines: ('text', s) / ('label', s) / ('ins', tuple, note)"""
    mobs = LEVELS[level]
    P = []
    def T(s): P.append(('text', s))
    def L(s): P.append(('label', s))
    def I(t, note=''): P.append(('ins', t, note))
    def many(lst, note=''):
        for k, t in enumerate(lst): I(t, note if k == 0 else '')
    if level >= 4: return program4(level, mobs, P, T, L, I, many)
    chaser = [m for m, d in enumerate(mobs, 1) if d['kind'] == 'chase']
    T('; ---- start: place the player and the three mobs, draw them once, then run the loop ----')
    L('start:')
    I(('SEL', 0), 'sprite 0 is the player; every instruction after SEL works on that sprite')
    I(('LDXY', START[0]), 'X = Y = 32')
    many(best(DIAMOND, (0, 0), (0, 0)), 'draw the diamond')
    for m, d in enumerate(mobs, 1):
        T('')
        I(('SEL', m), 'mob %d: %s' % (m, d['note']))
        I(('LDX', d['start'][0])); I(('LDY', d['start'][1]))
        if d['kind'] == 'rect': I(('SETF1', d['flag']), 'it starts moving %s' % '+x +y -x -y'.split()[d['flag']])
        if d['kind'] == 'diag':
            for f in d['flags']: I(('SETF1', f), 'moving towards larger %s' % 'xy'[f])
        many(mob_draw(MOB), 'draw the ring')
    I(('JUMP', 'loop'), 'skip the hit routine')
    T('')
    T('; ---- the player was hit: rub it out, put it back at the start, draw it ----')
    L('hit:')
    I(('SEL', 0))
    many(best([(x, y, 0) for x, y, _ in DIAMOND], (0, 0), (0, 0)), 'rub out the diamond')
    I(('LDXY', START[0]))
    many(best(DIAMOND, (0, 0), (0, 0)), 'draw it at the start')
    for m in chaser:
        T('')
        I(('SEL', m), 'and the chaser starts again too')
        many(mob_draw(0), 'rub out its ring')
        I(('LDX', mobs[m - 1]['start'][0])); I(('LDY', mobs[m - 1]['start'][1]))
        many(mob_draw(MOB), 'draw it at its start')
    I(('JUMP', 'loop'))
    T('')
    T('; ---- the loop: buttons, then the player, then each mob ----')
    L('loop:')
    I(('LATCH',), 'copy the four buttons: every instruction below sees the same ones')
    I(('SEL', 0))
    for name, sfx, d in (('right', '_R', (1, 0)), ('left', '_L', (-1, 0)), ('down', '_D', (0, 1)), ('up', '_U', (0, -1))):
        T('')
        many(best(diamond_move(*d), (0, 0), d, sfx), 'player %s' % name)
    for m, d in enumerate(mobs, 1):
        T('')
        I(('SEL', m), 'mob %d: %s' % (m, d['note']))
        if d['kind'] == 'rect':
            for k, (f, t, ax, lim) in enumerate(rect_rules(d)):
                I(('SETF1_FEQ' + ax, t, f, (-lim) % 64), 'at %s = %d while in state %d: go to state %d' % (ax.lower(), lim, f, t) if k == 0 else '')
                I(('SETF0_FEQ' + ax, f, f, (-lim) % 64))
            many(ring_walk(0), 'rub out the ring')
            I(('ADDX_F', 0, 1), 'step: only the one that matches the mob\'s state runs')
            I(('ADDY_F', 1, 1)); I(('ADDX_F', 2, 255)); I(('ADDY_F', 3, 255))
            many(ring_walk(MOB, False) + [('ADDXY', 1)], 'draw the ring')
        elif d['kind'] == 'diag':
            (xl, xh), (yl, yh) = d['x'], d['y']
            I(('SETF0_EQX', 0, (-xh) % 64), 'turn at the ends of the box')
            I(('SETF1_EQX', 0, (-xl) % 64)); I(('SETF0_EQY', 1, (-yh) % 64)); I(('SETF1_EQY', 1, (-yl) % 64))
            many(ring_walk(0), 'rub out the ring')
            I(('ADDX_F', 0, 1)); I(('ADDX_NF', 0, 255)); I(('ADDY_F', 1, 1)); I(('ADDY_NF', 1, 255))
            many(ring_walk(MOB, False) + [('ADDXY', 1)], 'draw the ring')
        else:
            I(('TOG', CHASE_PERIOD_FLAG), 'flag 0 flips every frame ...')
            I(('JUMP_NF', CHASE_PERIOD_FLAG, 'skip%d' % m), '... and the chaser only moves when it is set')
            many(mob_draw(0), 'rub out the ring')
            I(('ADDY_CD', 1), 'player below and lined up in x: down')
            I(('ADDY_CU', 255)); I(('ADDX_CR', 1), 'player to the right: right'); I(('ADDX_CL', 255))
            many(mob_draw(MOB), 'draw the ring')
            L('skip%d:' % m)
        I(('JUMP_HIT', 'hit'), 'touching the player? then start over')
    I(('JUMP', 'loop'))
    return P

def program4(level, mobs, P, T, L, I, many):
    """console4: the program starts by jumping to the hit routine (it draws everything and restarts the frame counter), so every label
    that a jump needs sits low in the program: a jump can only reach 0 to 255 (the argument byte)"""
    T('; ---- start: the hit routine also draws everything for the first time (the screen starts blank, so rubbing out first does no harm) ----')
    L('start:')
    I(('JUMP', 'hit'))
    T('')
    T('; ---- the loop: buttons, then the player, then each chaser ----')
    L('loop:')
    I(('LATCH',), 'copy the four buttons (and count one frame, and step the random bits): every instruction below sees the same ones')
    I(('SEL', 0))
    I(('SETF0', 0), 'player flag 0 is the frame counter\'s reset: it was set by the hit routine and has just reset the counter')
    if level == 5: I(('SETF0', 1), 'player flag 1 starts the score table: the hit routine set it, the table is done long before this')
    for name, sfx, d in (('right', '_R', (1, 0)), ('left', '_L', (-1, 0)), ('down', '_D', (0, 1)), ('up', '_U', (0, -1))):
        T('')
        many(best(diamond_move(*d), (0, 0), d, sfx), 'player %s' % name)
    for m, d in enumerate(mobs, 1):
        T('')
        sh = d['shade']
        if level >= 7:
            I(('SEL', 6), 'mob %d: %s. Sprite 6 has no registers: its flag 0 says "skip this frame" for Blinky and Pinky, flag 1 for Clyde and Guard' % (m, d['note']))
            I(('JUMP_F', 0 if m <= 2 else 1, 'skip%d' % m), 'they move every other frame at first, then 3 of 4, then every frame (Blinky and Pinky after 15 and 30 s, Clyde and Guard after 30 and 60 s)')
            I(('SEL', m))
        else:
            I(('SEL', m), 'mob %d: %s' % (m, d['note']))
            I(('TOG', CHASE_PERIOD_FLAG), 'flag 0 flips every frame ...')
            I(('JUMP_NF', CHASE_PERIOD_FLAG, 'skip%d' % m), '... and it only moves when the flag is set')
        many(mob_draw(0), 'rub out the ring')
        if d['mode'] == 'far': I(('JUMP_NR', 'wander%d' % m), 'the player is near: wander instead')
        if d['mode'] == 'near': I(('JUMP_FR', 'wander%d' % m), 'the player is far: wander instead')
        if d['prio'] == 'x':
            I(('ADDY_CD', 1), 'player below and lined up in x: down'); I(('ADDY_CU', 255)); I(('ADDX_CR', 1), 'player to the right: right'); I(('ADDX_CL', 255))
        else:
            I(('ADDX_YR', 1), 'player to the right and lined up in y: right'); I(('ADDX_YL', 255)); I(('ADDY_YD', 1), 'player below: down'); I(('ADDY_YU', 255))
        if d['mode'] != 'chase':
            I(('JUMP', 'draw%d' % m))
            L('wander%d:' % m)
            for _ in range(WANDER_STEPS):
                I(('ADDX_RR', 1), 'one of these four runs: the two random bits say which' if _ == 0 else ''); I(('ADDX_RL', 255)); I(('ADDY_RD', 1)); I(('ADDY_RU', 255))
            L('draw%d:' % m)
        many(mob_draw(sh), 'draw the ring')
        L('skip%d:' % m)
        if level >= 7: I(('SEL', m), 'the hit test looks at the selected sprite')
        I(('JUMP_HIT', 'hit'), 'touching the player? then start over')
    I(('JUMP', 'loop'))
    T('')
    if level >= 6: return hit6(mobs, P, T, L, I, many)
    T('; ---- the player was hit (and the first time through): rub everything out, put everyone at their start, draw, restart the frame counter ----')
    L('hit:')
    I(('SEL', 0))
    I(('SETF1', 0), 'player flag 0 resets the frame counter on the next LATCH')
    if level >= 5: I(('SETF1', 1), 'player flag 1 puts the counter\'s value into the score table (it takes about 25 clocks, the counter keeps its value until the LATCH)')
    many(best([(x, y, 0) for x, y, _ in DIAMOND], (0, 0), (0, 0)), 'rub out the diamond')
    I(('LDXY', START[0]))
    many(best(DIAMOND, (0, 0), (0, 0)), 'draw it at the start')
    for m, d in enumerate(mobs, 1):
        T('')
        I(('SEL', m), '%s starts again in its corner' % d['name'])
        many(mob_draw(0), 'rub out its ring')
        I(('LDX', d['start'][0])); I(('LDY', d['start'][1]))
        many(mob_draw(d['shade']), 'draw it at its start')
    I(('JUMP', 'loop'))
    return P

def hit6(mobs, P, T, L, I, many):
    T('; ---- the player was hit (and the first time through): rub everyone out, show the table, then put everyone at their start and go on ----')
    L('hit:')
    I(('SEL', 0))
    many(best([(x, y, 0) for x, y, _ in DIAMOND], (0, 0), (0, 0)), 'rub out the diamond')
    for m, d in enumerate(mobs, 1):
        I(('SEL', m)); many(mob_draw(0), 'rub out ring %d' % m)
    I(('SEL', 0))
    I(('SETF1', 1), 'player flag 1: put this run into the table (the time stops while the menu flag is set)')
    I(('SETF1', 2), 'player flag 2: the menu: the screen shows the table until about 3 seconds have passed')
    I(('SEL', 5), 'sprite 5 has no registers: its flags are signals: flag 0 = the menu time is up, flag 1 = the screen has been wiped')
    L('menuwait:')
    I(('JUMP_NF', 0, 'menuwait'))
    I(('SEL', 0))
    I(('SETF0', 2), 'menu off ...')
    I(('SETF1', 3), '... and wipe: the chip blanks the table cells once')
    I(('SEL', 5))
    L('wipewait:')
    I(('JUMP_NF', 1, 'wipewait'))
    I(('SEL', 0))
    I(('SETF0', 3)); I(('SETF0', 1))
    I(('LDXY', START[0]))
    many(best(DIAMOND, (0, 0), (0, 0)), 'draw the player at the start')
    for m, d in enumerate(mobs, 1):
        I(('SEL', m), '%s starts again in its corner' % d['name'])
        I(('LDX', d['start'][0])); I(('LDY', d['start'][1]))
        many(mob_draw(d['shade']), 'draw it at its start')
    I(('SEL', 0))
    I(('SETF1', 0), 'player flag 0 restarts the time (it is cleared again at the top of the loop)')
    I(('JUMP', 'loop'))
    return P

def header(level, used):
    extra = [] if level < 4 else [
        ';   level 4 adds   _NR / _FR  the player is near (within 8 on both axes) / far     _RR _RL _RD _RU  this frame\'s random direction is right / left / down / up',
        ';            _YR _YL _YD _YU  the chase, but the Y gap is closed first (the plain _CR _CL _CD _CU close X first)',
        ';            SEL chooses sprite 0..4 (0 the player, 1..4 the chasers); player flag 0 restarts the frame counter (SETF1 0 in the hit routine)', '']
    return ['; console%d: level %d, %s. Built from console by gamecpu%d.' % (level, level, {2: 'dodge', 3: 'chase', 4: 'four chasers', 5: 'four chasers and a table of the ten longest runs', 6: 'four chasers, the time on the screen and a menu with the table', 7: 'chasers that speed up and one that aims ahead, the time and a menu', 8: 'console7 with sounds on a buzzer'}[level], level),
            '; Edit, save, then Stop and Run.  Each instruction is 4 bytes: ext, opcode, argument, condition (see the .lanes line).',
            '.lanes 24576 0 8192 16384', '',
            ';   opcode   bit 0 ADDX   X = X + argument            bit 4 SETF  write a flag of the sprite (it has four, 0 to 3)',
            ';            bit 1 ADDY   Y = Y + argument            bit 5 LD    X / Y = argument (the adder adds to 0)',
            ';            bit 2 PLOT   pixel at X,Y, shade in ext  bit 6 LATCH copy the buttons (once per loop)',
            ';            bit 3 JUMP   go to the argument          bit 7 SEL   choose sprite 0..3 (0 player, 1..3 mobs)',
            ';   condition  one bit per test; none set = always, and ext bit 3 turns the test round:',
            ';            _R _L _D _U  a button is held         _HIT  the sprite touches the player',
            ';            _F  _NF      flag n is set / not set  _CR _CL _CD _CU  the player is right / left / below / above (level 3)',
            ';            SETF0 / SETF1 write a flag; _EQX / _EQY only when X (or Y) + argument is 0 (so the limit is 64 - limit);',
            ';            _FEQX / _FEQY the same, but only when a second flag is set too (the argument\'s top two bits say which).',
            ';   PLOT draws at the place X,Y has NOW, then the adds happen. The shade is the first operand, the step the last.',
            ';   Numbers cannot be negative here: 255 is -1, 254 is -2.   Sprites: 0 the player, 1 to 3 the mobs.',
            ''] + extra + [op_line(n) for n in used]

def asm_text(level):
    P = program(level)
    used = []
    for p in P:
        if p[0] == 'ins' and p[1][0] not in used: used.append(p[1][0])
    assert len(used) <= 64, 'more than 64 .op lines: %d' % len(used)
    out = header(level, used) + ['']
    for p in P:
        out.append(fmt(p[1], p[2]) if p[0] == 'ins' else p[1])
    if level >= 6:                       # the layout and the font: raw bytes after the last instruction (they go to the flat addresses)
        n = sum(1 for p in P if p[0] == 'ins'); data = hud_bytes(); top = max(data) + 1
        if level >= 8: data.update(snd_bytes()); top = max(data) + 1
        out += ['', '; ---- data after the program (flat addresses): the cells of the text on the screen at %d (4 bytes each: position, source), the font at %d%s ----' % (HUD_BASE, FONT_BASE, (' and the sound patterns at %d (divisors) and %d (lengths)' % (SND_BASE, SND_BASE + 64)) if level >= 8 else '')]
        assert n <= HUD_BASE
        vals = [data.get(a, 0) for a in range(n, top)]
        for i in range(0, len(vals), 16): out.append('.byte ' + ', '.join(str(v) for v in vals[i:i + 16]))
    return '\n'.join(out) + '\n'

# ---- assembler: the same rules as src/code/asm.oms ------------------------------------------------------------------
def assemble(src):
    ops, lanes, labels, items, raw_bytes = {}, [], {}, [], {}
    pc = 0
    for raw in src.split('\n'):
        line = raw.split(';')[0].replace(',', ' ').split()
        if not line: continue
        if line[0].endswith(':'): labels[line[0][:-1]] = pc; line = line[1:]
        if not line: continue
        if line[0] == '.lanes': lanes = [int(t) for t in line[1:]]; continue
        if line[0] == '.byte':                      # raw data at the flat address pc, one byte each (as src/code/asm.oms does)
            for t in line[1:]: raw_bytes[pc] = int(t, 0); pc += 1
            continue
        if line[0] == '.op':
            bits = ''.join(line[2:]); assert len(bits) % 8 == 0 and len(ops) < 64; ops[line[1]] = bits; continue
        items.append((pc, line)); pc += 1
    out = {}
    for pc, (name, *args) in items:
        bits = ops[name]; vals = {}; letters = []
        for ch in bits:
            if ch not in '01' and ch not in letters: letters.append(ch)
        assert len(args) == len(letters), 'operands of %s: %s' % (name, args)
        for ch, a in zip(letters, args):
            v = int(a) if a.isdigit() else labels[a]
            assert 0 <= v < (1 << bits.count(ch)), '%s %s does not fit' % (name, a)
            vals[ch] = v
        for b in range(len(bits) // 8):
            v = 0
            for k in range(8):
                ch = bits[b * 8 + k]
                if ch in '01': bit = int(ch)
                else: seen = bits[:b * 8 + k].count(ch); bit = (vals[ch] >> (bits.count(ch) - 1 - seen)) & 1
                v = v * 2 + bit
            out[lanes[b] + pc] = v
    out.update(raw_bytes)
    top = max(out) + 1
    return bytes(out.get(i, 0) for i in range(top)), labels, pc

if __name__ == '__main__':
    for level in (2, 3, 4, 5, 6, 7, 8):
        t = asm_text(level); binary, labels, n = assemble(t)
        print(level, n, 'instructions', labels, 'ops', len([l for l in t.split('\n') if l.startswith('.op')]))
