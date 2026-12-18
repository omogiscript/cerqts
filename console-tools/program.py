# Builds the text of examples/console.asm (the game program) for gen.py.
# The program is plain straight-line code: no loops except the main one, so the work is in choosing
# an order of pixels that needs the fewest instructions. A fused instruction (ADDX + PLOT, ...) draws
# at the CURRENT place first and then moves, and its one argument is both the step and the shade
# (shade = low two bits), so a step of -1 draws shade 3, +1 shade 1, +2 or -2 shade 2, +-4 shade 0.
import itertools

DIRS = [('R', 0x10, 1, 0), ('L', 0x20, -1, 0), ('D', 0x40, 0, 1), ('U', 0x80, 0, -1)]
FRAME = 1                      # shade of the corner marks
BODY, ARM = 3, 2               # shades of the sprite: dark centre, mid-grey arms

def bits(n): return format(n, '08b')

def ops_text():
    L = ['.op ADDX    00000001 nnnnnnnn', '.op ADDY    00000010 nnnnnnnn',
         '.op PUT     00000100 000000cc', '.op JUMP    00001000 nnnnnnnn',
         '.op PUTX    00000101 nnnnnnnn', '.op PUTY    00000110 nnnnnnnn',
         '.op ADDXY   00000011 nnnnnnnn', '.op PUTD    00000111 nnnnnnnn', '']
    for n, c, _, _ in DIRS:
        L.append('.op MOVX_%s  %s nnnnnnnn' % (n, bits(c | 1)))
        L.append('.op MOVY_%s  %s nnnnnnnn' % (n, bits(c | 2)))
        L.append('.op MOVD_%s  %s nnnnnnnn' % (n, bits(c | 3)))
        L.append('.op PUT_%s   %s 000000cc' % (n, bits(c | 4)))
        L.append('.op PUTX_%s  %s nnnnnnnn' % (n, bits(c | 5)))
        L.append('.op PUTY_%s  %s nnnnnnnn' % (n, bits(c | 6)))
        L.append('.op PUTD_%s  %s nnnnnnnn' % (n, bits(c | 7)))
        L.append('')
    return '\n'.join(L)

def moves(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == 0 and dy == 0: return 0
    return 1 if (dx == 0 or dy == 0 or dx == dy) else 2

def emit_move(a, b, sfx):
    dx, dy = b[0] - a[0], b[1] - a[1]
    out = []
    if dx == 0 and dy == 0: return out
    if dx == dy: out.append(('MOVD' + sfx, dx & 255, 'both'))
    else:
        if dx: out.append(('MOVX' + sfx, dx & 255, 'x'))
        if dy: out.append(('MOVY' + sfx, dy & 255, 'y'))
    return out

def fuse_to(a, b, shade):
    """one fused instruction that draws `shade` at a and lands on b, or None"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if dx == 0 and dy != 0 and dy % 4 == shade: return ('PUTY', dy & 255)
    if dy == 0 and dx != 0 and dx % 4 == shade: return ('PUTX', dx & 255)
    if dx == dy and dx != 0 and dx % 4 == shade: return ('PUTD', dx & 255)
    return None

def plan(order, start, end, sfx):
    """instructions that visit `order` (x, y, shade) from start and finish on end"""
    pos, out, k = start, [], 0
    order = list(order)
    i = 0
    while i < len(order):
        x, y, s = order[i]
        out += emit_move(pos, (x, y), sfx); pos = (x, y)
        nxt = order[i + 1][:2] if i + 1 < len(order) else end
        f = fuse_to(pos, nxt, s)
        if f: out.append((f[0] + sfx, f[1], 'plot')); pos = nxt
        else: out.append(('PUT' + sfx, s, 'plot'))
        i += 1
    out += emit_move(pos, end, sfx)
    return out

def move_cells(dx, dy):
    px, py = -dy, dx
    draw = [(2*dx, 2*dy, ARM), (dx, dy, BODY), (dx+px, dy+py, ARM), (dx-px, dy-py, ARM), (0, 0, ARM)]
    gone = [(-dx, -dy, 0), (px, py, 0), (-px, -py, 0)]
    return draw + gone

def best_move(dx, dy, sfx):
    cells = move_cells(dx, dy)
    best_o, best_n = None, 10 ** 9
    for o in itertools.permutations(cells):
        # the dark centre goes up before the old centre is turned grey, so there is always one dark pixel
        if o.index((dx, dy, BODY)) > o.index((0, 0, ARM)): continue
        n = len(plan(o, (0, 0), (dx, dy), sfx))
        if n < best_n: best_o, best_n = o, n
    return plan(best_o, (0, 0), (dx, dy), sfx)

def line(op, arg, note=''):
    return '        %-9s %s' % (op, arg) + ('' if not note else '    ; ' + note)

def frame_code():
    """small corner marks, 6 pixels long, drawn once at the start. Returns (lines, final position)"""
    lines, pos = [], (0, 0)
    def go(p):
        nonlocal pos
        for op, a, _ in emit_move(pos, p, ''):
            lines.append(line(op.replace('MOVX', 'ADDX').replace('MOVY', 'ADDY').replace('MOVD', 'ADDXY'), a))
        pos = p
    def arm(p, n, axis):
        nonlocal pos
        go(p)
        for _ in range(n): lines.append(line('PUTX' if axis == 'x' else 'PUTY', FRAME))
        pos = (p[0] + n, p[1]) if axis == 'x' else (p[0], p[1] + n)
    arm((0, 0), 6, 'x'); arm((0, 1), 5, 'y')                 # top left
    arm((58, 0), 6, 'x'); arm((63, 1), 5, 'y')               # top right
    arm((0, 58), 6, 'y'); arm((1, 63), 5, 'x')               # bottom left
    arm((58, 63), 6, 'x'); arm((63, 58), 5, 'y')             # bottom right
    return lines, pos

NAMES = {'MOVX': 'ADDX', 'MOVY': 'ADDY', 'MOVD': 'ADDXY'}
def name(op): return NAMES.get(op, op)

def asm_text():
    out = ["; console: a game computer built from logic parts. Edit, save, then Stop and Run.",
           "; Byte 1 of each instruction is the opcode (stored from 256), byte 2 the argument (from 0).",
           ".lanes 256 0", "",
           "; The opcode is one bit per job. Several bits in one opcode all happen together.",
           ";   bit 0 ADDX   X = X + argument     bit 4  only if RIGHT is held",
           ";   bit 1 ADDY   Y = Y + argument     bit 5  only if LEFT is held",
           ";   bit 2 PLOT   pixel at X,Y, colour = argument (0 light .. 3 dark)",
           ";   bit 3 JUMP   go to the argument   bit 6  only if DOWN is held",
           ";                                     bit 7  only if UP is held",
           "; With none of bits 4-7 set an instruction always runs. X and Y wrap at 64, like the screen.",
           ";",
           "; PLOT draws at the place X,Y has NOW, then the adds happen. So PUTX 1 means: draw here, then step",
           "; right. The one argument is both the step and the colour (its low two bits), which is why the",
           "; steps in this program are 1 (colour 1), 2 or -2 (colour 2), -1 or 3 (colour 3) and 4 (colour 0).",
           "; Numbers cannot be negative here: 255 is -1, 254 is -2, 253 is -3 and so on.",
           ".op_marker"]
    out[-1] = ops_text().replace('\n\n\n', '\n\n')
    out += ["", "; ---- start: corner marks, then the player in the middle ----"]
    fl, pos = frame_code()
    out += fl
    cells = [(32, 32, BODY), (31, 32, ARM), (33, 32, ARM), (32, 31, ARM), (32, 33, ARM)]
    best_o, best_n = None, 10 ** 9
    for o in itertools.permutations(cells):
        n = len(plan(o, pos, (32, 32), ''))
        if n < best_n: best_o, best_n = o, n
    for op, a, kind in plan(best_o, pos, (32, 32), ''):
        out.append(line(name(op), a))
    out += ["", "; ---- the game: one block per button. Each block turns the player one step, in 13 or 14 steps:",
            "; draw the new dark centre, the new grey arms and the grey old centre, then rub out the 3 pixels",
            "; the player has left. The dark centre always goes up before the old one turns grey, so the",
            "; player never flickers. ----", "loop:"]
    for n, c, dx, dy in DIRS:
        out.append("        ; %s" % {'R': 'right', 'L': 'left', 'D': 'down', 'U': 'up'}[n])
        for op, a, kind in best_move(dx, dy, '_' + n):
            out.append(line(op, a))
    out.append(line('JUMP', 'loop'))
    return '\n'.join(out) + '\n'

if __name__ == '__main__':
    t = asm_text()
    print(t)
    print(t.count('\n'), 'lines')
