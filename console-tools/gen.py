# Generates chips/console.gamecpu.chip and examples/console.* for cerqts
import json, os, sys
import os
ROOT = os.environ.get('CERQTS', '/home/claude/cerqts')

def pack(s):                      # up to 8 chars -> (lbl0, lbl1), little endian like the app
    b = [ord(c) for c in s] + [0]*8
    w = lambda o: b[o] | b[o+1] << 8 | b[o+2] << 16 | b[o+3] << 24
    return w(0), w(4)
CHIP = 'console.gamecpu'          # a tab of the console project: chips/console.gamecpu.chip
def nameHash(s):
    h = 7
    for c in s: h = (h*31 + ord(c)) & 2147483647
    return h

# kinds
PIN, SUB, NAND, AND, OR, NOR, XOR, NOT = 16, 17, 18, 19, 20, 21, 22, 23
DFF, CLK, REG8, ADD8, CNT8, HEXD, ROM32, SCREEN, KEY = 25, 26, 30, 31, 32, 34, 35, 37, 40

class B:
    def __init__(s): s.parts = []; s.wires = []; s.names = {}
    def add(s, name, kind, x, y, val=0, cid=0, l0=0, l1=0):
        s.names[name] = len(s.parts)
        s.parts.append([kind, x, y, 0, val, 0.5, cid, l0, l1]); return name
    def w(s, a, ap, b, bp): s.wires.append([s.names[a], ap, s.names[b], bp])

def chip():
    c = B()
    ins  = ['CLK', 'R', 'L', 'D', 'U']
    outs = ['X%d' % i for i in range(6)] + ['Y%d' % i for i in range(6)] + ['C0', 'C1', 'WE']
    c.add('pc', CNT8, -360, -100)
    c.add('one', NOT, -360, 100)             # unwired input: constant 1, selects the opcode half of the ROM
    c.add('romA', ROM32, -140, -240)         # argument byte
    c.add('romO', ROM32, -140, 140)          # opcode byte, stored from 256
    c.add('addX', ADD8, 140, -440); c.add('regX', REG8, 400, -440); c.add('hexX', HEXD, 640, -440)
    c.add('addY', ADD8, 140, -120); c.add('regY', REG8, 400, -120); c.add('hexY', HEXD, 640, -120)
    gx = lambda i: 140 + 110*(i % 5); gy = lambda i: 200 + 90*(i//5)
    gates = [('or45', OR), ('or67', OR), ('any', OR), ('none', NOT),
             ('a4', AND), ('a5', AND), ('a6', AND), ('a7', AND),
             ('b1', OR), ('b2', OR), ('b3', OR), ('run', OR),
             ('holdX', NAND), ('holdY', NAND), ('jmp', AND), ('pl', AND),
             ('nclk', NOT), ('we', AND)]
    for i, (n, k) in enumerate(gates): c.add(n, k, gx(i), gy(i))
    for i, n in enumerate('RLDU'): c.add('l'+n, DFF, -140 + 0, 520 + 0, 0) if False else c.add('l'+n, DFF, 140 + 110*i, 560)
    for i, n in enumerate(ins):  c.add('in_'+n,  PIN, -560, -300 + 96*i, 0, 0, *pack(n))
    for i, n in enumerate(outs): c.add('out_'+n, PIN, 900, -420 + 60*i, 0, 0, *pack(n))
    w = c.w
    for i in range(8):
        w('pc', 11+i, 'romA', i); w('pc', 11+i, 'romO', i)
        w('romA', 15+i, 'pc', i); w('romA', 15+i, 'addX', 8+i); w('romA', 15+i, 'addY', 8+i)
        w('regX', 10+i, 'addX', i); w('addX', 17+i, 'regX', i); w('regX', 10+i, 'hexX', i)
        w('regY', 10+i, 'addY', i); w('addY', 17+i, 'regY', i); w('regY', 10+i, 'hexY', i)
    w('one', 1, 'romO', 8)
    # clock
    for t, p in (('pc', 8), ('regX', 8), ('regY', 8), ('nclk', 0), ('in_CLK', 0)): w('in_CLK', 0, t, p) if t != 'in_CLK' else None
    # opcode bits  0 ADDX 1 ADDY 2 PLOT 3 JUMP 4 IF-R 5 IF-L 6 IF-D 7 IF-U
    q = lambda b: ('romO', 15+b)
    def wq(b, g, p): w('romO', 15+b, g, p)
    w('or45', 2, 'any', 0) ; w('or67', 2, 'any', 1) ; w('any', 2, 'none', 0)
    wq(4, 'or45', 0); wq(5, 'or45', 1); wq(6, 'or67', 0); wq(7, 'or67', 1)
    # the buttons are copied into four flip-flops each time a JUMP opcode is reached (once per loop),
    # so every instruction in a loop sees the same buttons
    for n, b in zip('RLDU', (4, 5, 6, 7)):
        w('in_'+n, 0, 'l'+n, 0); wq(3, 'l'+n, 1)
        wq(b, 'a'+str(b), 0); w('l'+n, 2, 'a'+str(b), 1)
    w('a4', 2, 'b1', 0); w('a5', 2, 'b1', 1); w('a6', 2, 'b2', 0); w('a7', 2, 'b2', 1)
    w('b1', 2, 'b3', 0); w('b2', 2, 'b3', 1)
    w('none', 1, 'run', 0); w('b3', 2, 'run', 1)
    wq(0, 'holdX', 0); w('run', 2, 'holdX', 1); w('holdX', 2, 'regX', 9)
    wq(1, 'holdY', 0); w('run', 2, 'holdY', 1); w('holdY', 2, 'regY', 9)
    wq(3, 'jmp', 0);   w('run', 2, 'jmp', 1);   w('jmp', 2, 'pc', 9)
    wq(2, 'pl', 0);    w('run', 2, 'pl', 1)
    w('nclk', 1, 'we', 1); w('pl', 2, 'we', 0)
    # outputs
    for i in range(6):
        w('regX', 10+i, 'out_X%d' % i, 0); w('regY', 10+i, 'out_Y%d' % i, 0)
    w('romA', 15, 'out_C0', 0); w('romA', 16, 'out_C1', 0)
    w('we', 2, 'out_WE', 0)
    # face: drawn on the workspace as an outline round the circuit (the app's \"art\"), then derived from it exactly
    # as Board.faceFromArt does, so the Chip pin parts ARE the face pins and see-through needs no second set
    pinp = [q for q in c.parts if q[0] == PIN]
    x0, x1 = min(q[1] for q in pinp), max(q[1] for q in pinp)       # pins sit on the left and right edges
    y0, y1 = min(q[2] for q in c.parts) - 60, max(q[2] for q in c.parts) + 60
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    near2 = min((p[1]-q[1])**2 + (p[2]-q[2])**2 for i, p in enumerate(pinp) for q in pinp[i+1:] if p != q)
    s = 16.0 / near2 ** 0.5 if near2 > 256 else 1.0                  # closest pins end up 2.54 mm apart
    a, b = pack('gamecpu')
    xa, _ = pack('X'); ya, _ = pack('Y')
    hx, hy = c.parts[c.names['hexX']], c.parts[c.names['hexY']]
    art_shapes = [[0, x0, y0, x1 - x0, y1 - y0, 0, 0, 3, 0, 0], [3, cx, y0 + 40, 0, 0, a, b, 4, 0, 0],
                  [3, hx[1] - 90, hx[2], 0, 0, xa, 0, 5, 0, 0], [3, hy[1] - 90, hy[2], 0, 0, ya, 0, 5, 0, 0]]
    spot_parts = [c.names['hexX'], c.names['hexY']]
    art = {'w': 44, 'h': 40, 'pins': [], 'shapes': art_shapes, 'spots': [[i, 0, 0] for i in spot_parts]}
    shapes = []
    for sh in art_shapes:
        q = list(sh); q[1] = (q[1] - cx) * s; q[2] = (q[2] - cy) * s
        if q[0] != 3: q[3] *= s; q[4] *= s
        shapes.append(q)
    face = {'placed': 1, 'ox': cx, 'oy': cy, 'k': s, 'w': (x1 - x0) / 2 * s, 'h': (y1 - y0) / 2 * s,
            'pins': [[(q[1] - cx) * s, (q[2] - cy) * s] for q in pinp], 'shapes': shapes,
            'spots': [[i, (c.parts[i][1] - cx) * s, (c.parts[i][2] - cy) * s] for i in spot_parts]}
    return {'version': 3, 'panX': 500, 'panY': 420, 'zoom': 0.5, 'parts': c.parts, 'wires': c.wires, 'face': face, 'art': art}, c

def example():
    e = B()
    e.add('clk', CLK, -400, -160, 600)
    e.add('cpu', SUB, -100, 0, 0, nameHash(CHIP))
    e.add('scr', SCREEN, 300, 0)
    for i, (n, code) in enumerate((('R', 262), ('L', 263), ('D', 264), ('U', 265))):
        e.add('k'+n, KEY, -400, -60 + 60*i, 0, 0, code)
    e.w('clk', 0, 'cpu', 0)
    for i, n in enumerate('RLDU'): e.w('k'+n, 0, 'cpu', 1+i)
    for i in range(15): e.w('cpu', 5+i, 'scr', i)
    return {'version': 3, 'panX': 640, 'panY': 380, 'zoom': 0.9, 'parts': e.parts, 'wires': e.wires}

ASM = """; console: a game computer built from logic parts. Edit, save, then Stop and Run.
; Byte 1 of each instruction is the opcode (stored from 256), byte 2 the argument (from 0).
.lanes 256 0

; The opcode is one bit per job. Several bits in one opcode all happen together.
;   bit 0 ADDX   X = X + argument     bit 4  only if RIGHT is held
;   bit 1 ADDY   Y = Y + argument     bit 5  only if LEFT is held
;   bit 2 PLOT   pixel at X,Y, colour = argument (0 light .. 3 dark)
;   bit 3 JUMP   go to the argument   bit 6  only if DOWN is held
;                                     bit 7  only if UP is held
; With none of bits 4-7 set an instruction always runs. X and Y wrap at 64, like the screen.
.op ADDX  00000001 nnnnnnnn
.op ADDY  00000010 nnnnnnnn
.op PLOT  00000100 000000cc
.op JUMP  00001000 nnnnnnnn

; shortcuts for this game: STEP moves one pixel, BACK undoes it, ERASE rubs out the pixel under the dot.
; The _R, _L, _D, _U on the end means the instruction only runs while that button is held.
.op DRAW    00000100 00000011
.op STEP_R  00010001 00000001
.op BACK_R  00010001 11111111
.op ERASE_R 00010100 00000000
.op STEP_L  00100001 11111111
.op BACK_L  00100001 00000001
.op ERASE_L 00100100 00000000
.op STEP_D  01000010 00000001
.op BACK_D  01000010 11111111
.op ERASE_D 01000100 00000000
.op STEP_U  10000010 11111111
.op BACK_U  10000010 00000001
.op ERASE_U 10000100 00000000

        ADDX 32          ; start in the middle
        ADDY 32
        DRAW

; For each button: step, draw the new dot, step back, rub out the old dot, step again.
; The new dot is drawn before the old one goes, so the dot never blinks.
loop:   STEP_R
        DRAW
        BACK_R
        ERASE_R
        STEP_R
        STEP_L
        DRAW
        BACK_L
        ERASE_L
        STEP_L
        STEP_D
        DRAW
        BACK_D
        ERASE_D
        STEP_D
        STEP_U
        DRAW
        BACK_U
        ERASE_U
        STEP_U
        JUMP loop
"""

def assemble(src):
    ops, lanes, labels, items = {}, [256, 0], {}, []
    pc = 0
    for raw in src.split('\n'):
        line = raw.split(';')[0].replace(',', ' ').split()
        if not line: continue
        if line[0].endswith(':'): labels[line[0][:-1]] = pc; line = line[1:]
        if not line: continue
        if line[0] == '.lanes': lanes = [int(t) for t in line[1:]]; continue
        if line[0] == '.op': ops[line[1]] = ''.join(line[2:]); continue
        items.append((pc, line)); pc += 1
    out = {}
    for pc, (name, *args) in items:
        bits = ops[name]; vals = {}; order = []
        for ch in bits:
            if ch not in '01' and ch not in order: order.append(ch)
        for ch, a in zip(order, args):
            vals[ch] = int(a, 0) if a[0].isdigit() else labels[a]
        byte = []
        for i in range(0, len(bits), 8):
            v = 0
            for ch in bits[i:i+8]:
                if ch in '01': v = v*2 + int(ch)
                else:
                    w = bits.count(ch); left = bits[:bits.index(ch)].count(ch)  # not used for multi-bit slice order below
                    v = v*2 + 0
            byte.append(v)
        # proper operand bit extraction
        res = []
        for i in range(0, len(bits), 8):
            v = 0
            for j, ch in enumerate(bits[i:i+8]):
                idx = i + j
                if ch in '01': b = int(ch)
                else:
                    width = bits.count(ch); seen = bits[:idx].count(ch)
                    b = (vals[ch] >> (width - 1 - seen)) & 1
                v = v*2 + b
            res.append(v)
        for lane, v in zip(lanes, res): out[lane + pc] = v
    top = max(out) + 1
    return bytes(out.get(i, 0) for i in range(top))

if __name__ == '__main__':
    c, _ = chip()
    json.dump(c, open(ROOT + '/chips/' + CHIP + '.chip', 'w'), separators=(',', ':'))
    json.dump(example(), open(ROOT + '/examples/console.omni', 'w'), separators=(',', ':'))
    open(ROOT + '/examples/console.asm', 'w').write(ASM)
    open(ROOT + '/examples/console.bin', 'wb').write(assemble(ASM))
    print('ok', len(c['parts']), 'parts', len(c['wires']), 'wires')
