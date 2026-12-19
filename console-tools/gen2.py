# Generates chips/console<N>.gamecpu.chip and examples/console<N>.* for cerqts, levels 2 (dodge), 3 (chase) and 4 (four chasers)
#   python3 console-tools/gen2.py            writes the examples and programs (and a chip that is missing)
#   python3 console-tools/gen2.py --chip     also rewrites the chips
# Each chip is a modified clone of gamecpu (see gen.py): same pins, same screen, but it has
#   - a 16-bit program counter and a 4-byte instruction (ext, opcode, argument, condition)
#   - four sprites (player + three mobs) that share one X adder and one Y adder
#   - a hit detector, four direction flags per mob and a compare-with-constant (the patrol limits)
#   - level 3 only: chase comparators (which way is the player?) and a flag toggle
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import B, pack, nameHash, ROOT, PIN, SUB, NAND, AND, OR, NOR, XOR, NOT, DFF, CLK, REG8, ADD8, CNT8, HEXD, ROM32, SCREEN, KEY
MUX8 = 33
def chipname(level): return 'console%d.gamecpu' % level

def chip(level=2, counts=None):
    chase = level >= 3
    big = level >= 4                         # level 4: five sprites (3-bit select), NEAR / RANDOM conditions, frame counter
    if big and counts is None:               # first pass: count the gates of each group; second pass: place the groups
        return chip(level, counts=chip(level, counts={})[1].counts)
    c = B()
    grids = {}
    GRID = {'run': (-1100, 1900, 10, 110, 90), 'dec': (100, 1900, 6, 110, 90), 'hit': (-1100, 2700, 10, 110, 90),
            'flag': (100, 2700, 6, 110, 90), 'inv': (-1100, 3500, 10, 110, 90), 'misc': (1000, 1900, 6, 110, 90),
            'chs': (-1100, 4100, 10, 110, 90)}
    def spot(g):
        x0, y0, cols, dx, dy = GRID[g]; n = grids.get(g, 0); grids[g] = n + 1
        return x0 + dx * (n % cols), y0 + dy * (n // cols)
    def wire(src, dst): c.w(src[0], src[1], dst[0], dst[1])
    def gate(kind, *ins, g='run'):
        n = 'g%d' % len(c.parts); x, y = spot(g)
        c.add(n, kind, x, y)
        for p, s in enumerate(ins): wire(s, (n, p))
        return (n, 1 if kind == NOT else 2)
    def tree(kind, refs, g):
        refs = list(refs)
        while len(refs) > 1:
            nxt = [gate(kind, refs[i], refs[i+1], g=g) for i in range(0, len(refs) - 1, 2)]
            if len(refs) % 2: nxt.append(refs[-1])
            refs = nxt
        return refs[0]
    def dec4(b0, b1, g):
        n0, n1 = gate(NOT, b0, g=g), gate(NOT, b1, g=g)
        return [gate(AND, n0, n1, g=g), gate(AND, b0, n1, g=g), gate(AND, n0, b1, g=g), gate(AND, b0, b1, g=g)]
    # pins: inputs on the left, outputs on the right. They are spaced so that the face comes out small (closest pins 160 apart
    # inside = 16 on the face, scale 0.1), and the outline is drawn round the pins only, not round the whole circuit
    INX, OUTX, CY = -1250, 1900, 700
    ins  = ['CLK', 'R', 'L', 'D', 'U']
    outs = ['X%d' % i for i in range(6)] + ['Y%d' % i for i in range(6)] + ['C0', 'C1', 'WE']
    for i, n in enumerate(ins):  c.add('in_' + n,  PIN, INX, CY + 256 * (i - 2), 0, 0, *pack(n))
    for i, n in enumerate(outs): c.add('out_' + n, PIN, OUTX, CY - 280 + 160 * (i - 7) + 280, 0, 0, *pack(n))
    CLKr = ('in_CLK', 0)

    # ---- fetch: 16-bit counter, four ROM lanes (13 address bits from the counter, 2 lane bits) ----
    c.add('pc', CNT8, -900, -700, 16); c.add('hexPC', HEXD, -900, -250, 16)
    for n, y in (('romE', -900), ('romO', -560), ('romA', -220), ('romC', 120)): c.add(n, ROM32, -500, y)
    c.add('one', NOT, -900, 120)                         # unwired input: constant 1
    wire(CLKr, ('pc', 16))
    for i in range(16): wire(('pc', 19 + i), ('hexPC', i))
    for r in ('romE', 'romO', 'romA', 'romC'):
        for i in range(13): wire(('pc', 19 + i), (r, i))
    one = ('one', 1)
    wire(one, ('romA', 13)); wire(one, ('romC', 14)); wire(one, ('romE', 13)); wire(one, ('romE', 14))
    for i in range(8): wire(('romA', 15 + i), ('pc', i))       # jump target: the argument, low 8 bits
    op  = lambda b: ('romO', 15 + b)       # ADDX ADDY PLOT JUMP SETF LD LATCH SEL
    arg = lambda b: ('romA', 15 + b)
    cb  = lambda b: ('romC', 15 + b)       # BTN HIT FLAG EQ FEQ CHASE
    ex  = lambda b: ('romE', 15 + b)       # SHADE0 SHADE1 VAL/SIGN NOT AXIS IDX0 IDX1 TOGGLE
    nclk = gate(NOT, CLKr, g='misc')

    # ---- sprite select register and decoder ----
    c.add('selr', REG8, -100, -900)
    wire(CLKr, ('selr', 8))
    for i in range(8): wire(arg(i), ('selr', i))
    s0, s1 = ('selr', 10), ('selr', 11)
    dec = dec4(s0, s1, 'dec')
    if big:                                  # slots 0..3 need the third select bit low, slot 4 needs it high
        s2 = ('selr', 12); ns2 = gate(NOT, s2, g='dec')
        dec = [gate(AND, d_, ns2, g='dec') for d_ in dec] + [gate(AND, dec[0], s2, g='dec')]
    ax = ex(4); nax = gate(NOT, ax, g='dec')
    sg = ex(2); nsg = gate(NOT, sg, g='dec')

    # ---- datapath: four X registers, four Y registers, one adder each ----
    BY = 1000
    for a, oy in (('X', 0), ('Y', BY)):
        for e in range(4): c.add('reg%s%d' % (a, e), REG8, 300, -900 + oy + 340*e)
        c.add('mx%s01' % a, MUX8, 700, -900 + oy); c.add('mx%s23' % a, MUX8, 700, -560 + oy); c.add('mx%s' % a, MUX8, 1050, -730 + oy)
        c.add('mxL' + a, MUX8, 1350, -730 + oy); c.add('add' + a, ADD8, 1650, -730 + oy)
        for e in range(4):
            wire(CLKr, ('reg%s%d' % (a, e), 8))
            for i in range(8): wire(('add' + a, 17 + i), ('reg%s%d' % (a, e), i))
        for i in range(8):
            wire(('reg%s0' % a, 10 + i), ('mx%s01' % a, i)); wire(('reg%s1' % a, 10 + i), ('mx%s01' % a, 8 + i))
            wire(('reg%s2' % a, 10 + i), ('mx%s23' % a, i)); wire(('reg%s3' % a, 10 + i), ('mx%s23' % a, 8 + i))
            if big:       # slots 0..3 through mxA (select bit 1), then slot 4 against that (select bit 2)
                wire(('mx%s01' % a, 17 + i), ('mxA' + a, i)); wire(('mx%s23' % a, 17 + i), ('mxA' + a, 8 + i))
                wire(('mxA' + a, 17 + i), ('mx%s' % a, i)); wire(('reg%s4' % a, 10 + i), ('mx%s' % a, 8 + i))
            else:
                wire(('mx%s01' % a, 17 + i), ('mx%s' % a, i)); wire(('mx%s23' % a, 17 + i), ('mx%s' % a, 8 + i))
            wire(('mx%s' % a, 17 + i), ('mxL' + a, i))              # B stays unwired = 0, so LD gives 0 + argument
            wire(('mxL' + a, 17 + i), ('add' + a, i)); wire(arg(i), ('add' + a, 8 + i))
        wire(s0, ('mx%s01' % a, 16)); wire(s0, ('mx%s23' % a, 16))
        if big: wire(s1, ('mxA' + a, 16)); wire(s2, ('mx%s' % a, 16))
        else: wire(s1, ('mx%s' % a, 16))
        wire(op(5), ('mxL' + a, 16))
    c.add('hexX', HEXD, 1650, -300); c.add('hexY', HEXD, 1650, -300 + BY)
    for i in range(8): wire(('regX0', 10 + i), ('hexX', i)); wire(('regY0', 10 + i), ('hexY', i))
    for i in range(6): wire(('mxX', 17 + i), ('out_X%d' % i, 0)); wire(('mxY', 17 + i), ('out_Y%d' % i, 0))
    wire(ex(0), ('out_C0', 0)); wire(ex(1), ('out_C1', 0))

    # ---- button latches (copied once per loop, when a LATCH instruction is reached) ----
    for i, n in enumerate('RLDU'):
        c.add('l' + n, DFF, -1000 + 110*i, 1500)
        wire(('in_' + n, 0), ('l' + n, 0)); wire(op(6), ('l' + n, 1))

    # ---- hit detector: |player - selected| <= 2 on both axes (mod 64) ----
    c.add('hitX', ADD8, 300, 2100); c.add('hitY', ADD8, 700, 2100)
    hit_in = []
    for a, own, mx in (('X', 'regX0', 'mxX'), ('Y', 'regY0', 'mxY')):
        for i in range(8):
            wire((own, 10 + i), ('hit' + a, i))
            wire(gate(NOT, (mx, 17 + i), g='inv'), ('hit' + a, 8 + i))
        wire(one, ('hit' + a, 16))
        d = [('hit' + a, 17 + i) for i in range(6)]
        near0 = gate(NOT, tree(OR, d[2:6], 'hit'), g='hit')                       # bits 2..5 all 0
        near1 = tree(AND, d[2:6], 'hit')                                           # bits 2..5 all 1
        up = gate(AND, near0, gate(NAND, d[1], d[0], g='hit'), g='hit')           # 0, 1, 2
        dn = gate(AND, near1, d[1], g='hit')                                       # 62, 63
        hit_in.append(gate(OR, up, dn, g='hit'))
    hit = gate(AND, hit_in[0], hit_in[1], g='hit')

    # ---- compare with a constant: (selected X or Y + argument) low 6 bits == 0 ----
    zx = gate(NOT, tree(OR, [('addX', 17 + i) for i in range(6)], 'flag'), g='flag')
    zy = gate(NOT, tree(OR, [('addY', 17 + i) for i in range(6)], 'flag'), g='flag')
    eq = gate(OR, gate(AND, ax, zy, g='flag'), gate(AND, nax, zx, g='flag'), g='flag')

    # ---- flags: four per mob (k = 0..3), so a mob can be in one of four states (moving right, down, left, up) ----
    # a flag is chosen by the IDX bits of ext, except in a FEQ instruction, where the argument's top two bits choose the
    # flag to test and IDX chooses the flag to write
    wdec = dec4(ex(5), ex(6), 'flag')
    nfeq = gate(NOT, cb(4), g='flag')
    cidx = [gate(OR, gate(AND, ex(5 + b), nfeq, g='flag'), gate(AND, arg(6 + b), cb(4), g='flag'), g='flag') for b in (0, 1)]
    cdec = dec4(cidx[0], cidx[1], 'flag')
    flags = {}
    MOBS = (1, 2, 3, 4) if big else (1, 2, 3)
    for m in MOBS:
        for k in range(4):
            flags[(m, k)] = 'f%d%d' % (m, k)
            c.add(flags[(m, k)], DFF, 100 + 110 * (4 * (m - 1) + k), 3300)
    flag = tree(OR, [gate(AND, gate(AND, dec[m], cdec[k], g='flag'), (flags[(m, k)], 2), g='flag')
                     for m in MOBS for k in range(4)], 'flag')
    if big:         # the player's flag 0 is not a direction flag: it restarts the frame counter (see below)
        flags[(0, 0)] = 'dead'; c.add('dead', DFF, 400, 1330)
    feq = gate(AND, flag, eq, g='flag')
    if chase:      # toggle: write the opposite of the flag that is tested (the same one, since this is not FEQ)
        val = gate(XOR, ex(2), gate(AND, ex(7), flag, g='flag'), g='flag')
    else:
        val = ex(2)
    for f in flags.values(): wire(val, (f, 0))

    # ---- chase (level 3): which way is the player, one axis at a time ----
    chs = None
    if big:        # level 4: ext bit 5 (yf) picks which gap is closed first: X first as before, or Y first
        def sidedness(a):
            d = [('hit' + a, 17 + i) for i in range(6)]
            return gate(NOT, tree(OR, d, 'chs'), g='chs'), d[5]
        zxx, nx = sidedness('X'); zyy, ny = sidedness('Y')
        notzx, notzy = gate(NOT, zxx, g='chs'), gate(NOT, zyy, g='chs')
        yf = ex(5)
        enH = gate(NOT, gate(AND, yf, notzy, g='chs'), g='chs')          # sideways only when not (Y first and not yet lined up in Y)
        enV = gate(OR, yf, zxx, g='chs')                                  # vertical when Y first, or when lined up in X
        hp = gate(AND, gate(AND, notzx, gate(NOT, nx, g='chs'), g='chs'), enH, g='chs'); hm = gate(AND, gate(AND, notzx, nx, g='chs'), enH, g='chs')
        vp = gate(AND, gate(AND, notzy, gate(NOT, ny, g='chs'), g='chs'), enV, g='chs'); vm = gate(AND, gate(AND, notzy, ny, g='chs'), enV, g='chs')
        cx_ = gate(OR, gate(AND, nsg, hp, g='chs'), gate(AND, sg, hm, g='chs'), g='chs')
        cy_ = gate(OR, gate(AND, nsg, vp, g='chs'), gate(AND, sg, vm, g='chs'), g='chs')
        chs = gate(OR, gate(AND, nax, cx_, g='chs'), gate(AND, ax, cy_, g='chs'), g='chs')
    elif chase:
        def sidedness(a):
            d = [('hit' + a, 17 + i) for i in range(6)]
            same = gate(NOT, tree(OR, d, 'chs'), g='chs')                # 0: lined up on this axis
            return same, d[5]                                             # bit 5 of (player - mob) set: the player is on the lower side
        zxx, nx = sidedness('X'); zyy, ny = sidedness('Y')
        notzx, notzy = gate(NOT, zxx, g='chs'), gate(NOT, zyy, g='chs')
        pxp = gate(AND, notzx, gate(NOT, nx, g='chs'), g='chs'); pxm = gate(AND, notzx, nx, g='chs')            # player right / left
        ylined = gate(AND, zxx, notzy, g='chs')                                                                   # only when X is lined up
        pyp = gate(AND, ylined, gate(NOT, ny, g='chs'), g='chs'); pym = gate(AND, ylined, ny, g='chs')            # player down / up
        cx_ = gate(OR, gate(AND, nsg, pxp, g='chs'), gate(AND, sg, pxm, g='chs'), g='chs')
        cy_ = gate(OR, gate(AND, nsg, pyp, g='chs'), gate(AND, sg, pym, g='chs'), g='chs')
        chs = gate(OR, gate(AND, nax, cx_, g='chs'), gate(AND, ax, cy_, g='chs'), g='chs')

    # ---- level 4: NEAR (within 8 of the player on both axes), a random direction, and the frame counter ----
    near = rnd = None
    if big:
        def eight(a):                       # |player - mob| < 8 on this axis: bits 5, 4, 3 of the difference all equal
            d3 = [('hit' + a, 17 + i) for i in (3, 4, 5)]
            return gate(OR, gate(NOT, tree(OR, d3, 'chs'), g='chs'), tree(AND, d3, 'chs'), g='chs')
        near = gate(AND, eight('X'), eight('Y'), g='chs')
        # eight flip-flops that shift once per frame (on LATCH); the feedback is an XNOR of bits 7, 5, 4, 3, so all zeros is not a dead state.
        # The random direction is the two lowest bits: ext sign / axis say which of the four directions this instruction is for
        for i in range(8): c.add('lf%d' % i, DFF, -850 + 80 * i, 1560)
        lf = [('lf%d' % i, 2) for i in range(8)]
        wire(gate(NOT, gate(XOR, gate(XOR, lf[7], lf[5], g='run'), gate(XOR, lf[4], lf[3], g='run'), g='run'), g='run'), ('lf0', 0))
        for i in range(1, 8): wire(lf[i - 1], ('lf%d' % i, 0))
        for i in range(8): wire(op(6), ('lf%d' % i, 1))
        rnd = gate(AND, gate(NOT, gate(XOR, lf[0], sg, g='run'), g='run'), gate(NOT, gate(XOR, lf[1], ax, g='run'), g='run'), g='run')
        # frame counter: counts LATCH (once per loop), and is reset by the player's flag 0 ('dead'), which the hit routine sets
        c.add('tmr', CNT8, -1000, 1500, 16); c.add('hexT', HEXD, -1000, 1760, 16)
        wire(op(6), ('tmr', 16)); wire(('dead', 2), ('tmr', 18))
        for i in range(16): wire(('tmr', 19 + i), ('hexT', i))

    # ---- should this instruction run? ----
    lat = {n: ('l' + n, 2) for n in 'RLDU'}
    bx = gate(OR, gate(AND, nsg, lat['R'], g='run'), gate(AND, sg, lat['L'], g='run'), g='run')
    by = gate(OR, gate(AND, nsg, lat['D'], g='run'), gate(AND, sg, lat['U'], g='run'), g='run')
    btn = gate(OR, gate(AND, nax, bx, g='run'), gate(AND, ax, by, g='run'), g='run')
    srcs = [btn, hit, flag, eq, feq] + ([chs] if chase else []) + ([near, rnd] if big else [])
    conds = [gate(AND, cb(i), s_, g='run') for i, s_ in enumerate(srcs)]
    none = gate(NOT, tree(OR, [cb(i) for i in range(len(srcs))], 'run'), g='run')
    run = gate(XOR, gate(OR, none, tree(OR, conds, 'run'), g='run'), ex(3), g='run')

    # ---- what an instruction that runs does ----
    enX, enY = gate(AND, op(0), run, g='misc'), gate(AND, op(1), run, g='misc')
    for e in range(NS):
        wire(gate(NAND, enX, dec[e], g='misc'), ('regX%d' % e, 9)); wire(gate(NAND, enY, dec[e], g='misc'), ('regY%d' % e, 9))
    wire(gate(AND, op(3), run, g='misc'), ('pc', 17))                        # JUMP
    wire(gate(NAND, op(7), run, g='misc'), ('selr', 9))                       # SEL
    pl = gate(AND, op(2), run, g='misc')                                      # PLOT: pixel written while the clock is low
    wire(gate(AND, nclk, pl, g='misc'), ('out_WE', 0))
    wbase = gate(AND, nclk, gate(AND, op(4), run, g='misc'), g='misc')        # SETF: a flag is written while the clock is low
    for (m, k), f in flags.items():
        wire(gate(AND, wbase, gate(AND, dec[m], wdec[k], g='flag'), g='flag'), (f, 1))
    c.refs = {'hit': hit, 'eq': eq, 'flag': flag, 'run': run}
    if chase: c.refs['chase'] = chs

    # ---- face: pins on the left and right edges, outline round the pins (the circuit itself is much bigger) ----
    pinp = [q for q in c.parts if q[0] == PIN]
    x0, x1 = min(q[1] for q in pinp), max(q[1] for q in pinp)
    y0, y1 = min(q[2] for q in pinp) - 160, max(q[2] for q in pinp) + 160
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    near2 = min((p[1]-q[1])**2 + (p[2]-q[2])**2 for i, p in enumerate(pinp) for q in pinp[i+1:])
    s = 16.0 / near2 ** 0.5 if near2 > 256 else 1.0
    fw, fh = (x1 - x0) / 2 * s, (y1 - y0) / 2 * s                          # half size of the face
    # face coordinates of the title, the two number displays and their labels; the art keeps the same things in circuit units
    fx = lambda v: cx + v / s
    fy = lambda v: cy + v / s
    a, b = pack('gamecpu%d' % level)
    xa, _ = pack('X'); ya, _ = pack('Y')
    spot_face = [(fw - 87, -fh + 24), (fw - 87, -fh + 151.5)]            # 1.5 times the first layout: the face was scaled by hand
    hx, hy = c.names['hexX'], c.names['hexY']
    art_shapes = [[0, x0, y0, x1 - x0, y1 - y0, 0, 0, 3, 0, 0], [3, cx, fy(-fh + 16.5), 0, 0, a, b, 4, 0, 0],
                  [3, fx(spot_face[0][0] - 36), fy(spot_face[0][1]), 0, 0, xa, 0, 5, 0, 0],
                  [3, fx(spot_face[1][0] - 36), fy(spot_face[1][1]), 0, 0, ya, 0, 5, 0, 0]]
    spot_parts = [hx, hy]
    if big:                                                               # the frame counter, as a third readout under X and Y
        spot_face.append((fw - 87, -fh + 279)); spot_parts.append(c.names['hexT'])
        art_shapes.append([3, fx(spot_face[2][0] - 36), fy(spot_face[2][1]), 0, 0, pack('T')[0], 0, 5, 0, 0])
    art = {'w': 44, 'h': 40, 'pins': [], 'shapes': art_shapes, 'spots': [[i, 0, 0] for i in spot_parts]}
    shapes = []
    for sh in art_shapes:
        q = list(sh); q[1] = (q[1] - cx) * s; q[2] = (q[2] - cy) * s
        if q[0] != 3: q[3] *= s; q[4] *= s
        shapes.append(q)
    face = {'placed': 1, 'ox': cx, 'oy': cy, 'k': s, 'w': fw, 'h': fh,
            'pins': [[(q[1] - cx) * s, (q[2] - cy) * s] for q in pinp], 'shapes': shapes,
            'spots': [[i, sp[0], sp[1]] for i, sp in zip(spot_parts, spot_face)]}
    return {'version': 3, 'panX': 500, 'panY': 420, 'zoom': 0.2, 'parts': c.parts, 'wires': c.wires, 'face': face, 'art': art}, c

def example(level, hz=3000):
    e = B()
    e.add('clk', CLK, -400, -160, hz)
    e.add('cpu', SUB, -100, 0, 0, nameHash(chipname(level)))
    e.add('scr', SCREEN, 300, 0)
    for i, (n, code) in enumerate((('R', 262), ('L', 263), ('D', 264), ('U', 265))):
        e.add('k' + n, KEY, -400, -60 + 60*i, 0, 0, code)
    e.w('clk', 0, 'cpu', 0)
    for i, n in enumerate('RLDU'): e.w('k' + n, 0, 'cpu', 1 + i)
    for i in range(15): e.w('cpu', 5 + i, 'scr', i)
    return {'version': 3, 'panX': 640, 'panY': 380, 'zoom': 0.9, 'parts': e.parts, 'wires': e.wires}

if __name__ == '__main__':
    from program2 import asm_text, assemble
    for level in (2, 3, 4):
        c, cb = chip(level)
        path = ROOT + '/chips/' + chipname(level) + '.chip'
        if '--chip' in sys.argv or not os.path.exists(path):   # the chip in the repo may have been edited in the app: only rewrite it when asked
            json.dump(c, open(path, 'w'), separators=(',', ':'))
        asm = asm_text(level)
        binary, labels, n = assemble(asm)
        assert max(labels.values()) < 256, 'a jump target does not fit in the argument byte'
        json.dump(example(level, 3000), open(ROOT + '/examples/console%d.omni' % level, 'w'), separators=(',', ':'))
        open(ROOT + '/examples/console%d.asm' % level, 'w').write(asm)
        open(ROOT + '/examples/console%d.bin' % level, 'wb').write(binary)
        print('console%d: ok' % level, len(c['parts']), 'parts', len(c['wires']), 'wires,', n, 'instructions', labels)
