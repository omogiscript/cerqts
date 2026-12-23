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
RAM32 = 36
BUZZ, GND = 8, 3
HZ = 3000                  # the clock of the examples: level 6 counts tenths of a second as HZ / 10 clocks
q_is_pin = lambda q: q[0] == PIN
def chipname(level): return 'console%d.gamecpu' % level

def chip(level=2, counts=None, probe=None):
    chase = level >= 3
    hud = level >= 6                         # level 6: the time and a menu drawn on the screen by the chip itself
    snd = level >= 8                         # level 8: event sounds on a buzzer (a sound clock in, a tone out)
    rules = level >= 7                       # level 7: chasers that speed up with the time, and Pinky aims ahead of the player
    sb = level >= 5                          # level 5: a table of the ten longest runs, kept in two RAM32 parts (a file each)
    big = level >= 4                         # level 4: five sprites (3-bit select), NEAR / RANDOM conditions, frame counter
    if big and counts is None:               # first pass: count the gates of each group; second pass: place the groups
        first = chip(level, counts={})[1]
        return chip(level, counts=first.counts, probe=first)
    c = B()
    c.counts = {}
    grids = c.counts
    # Everything inside must stay within the face: x -1180..1830, y -440..1880 (checked at the end of chip()). A gate is 56 x 44,
    # so a pitch of 80 x 60 leaves a lane for wires. Datapath on the left, logic to its right, flags along the bottom.
    GRID = {'inv': (480, -400, 4, 80, 60), 'hit': (480, -130, 6, 80, 60), 'chs': (480, 130, 8, 80, 60),
            'run': (480, 400, 8, 80, 60), 'misc': (480, 650, 8, 80, 60), 'dec': (480, 850, 8, 80, 60),
            'flag': (-880, 1090, 16, 80, 60)}
    CL, DXG, DYG, GAPG = (16, 70, 56, 30) if sb else (14, 80, 60, 40)     # level 5 has more gates: 70 x 56 apart (a gate is 56 x 44)
    if hud: pass
    elif big and counts:      # the right of the datapath, group under group (rows of 14 gates, 80 x 60 apart)
        y = -400; GRID = {}
        for g in ('inv', 'hit', 'chs', 'run', 'misc', 'dec', 'flag', 'sb'):
            GRID[g] = (650, y, CL, DXG, DYG); y += DYG * ((counts.get(g, 0) + CL - 1) // CL) + GAPG
        GY = y                                   # the first free y under the gate groups
    elif big: GRID = {g: (0, 0, 1, 1, 1) for g in ('inv', 'hit', 'chs', 'run', 'misc', 'dec', 'flag', 'sb')}; GY = 0
    PACK = None
    if hud and counts:                       # level 6: every free cell of a 64 x 52 grid, the right side first, group after group
        CW, CH, OX, OY = 64, 52, -1180, -440
        def hb(q):
            if q[0] == PIN: return None
            if q[0] < REG8 or q[0] > SCREEN:  # gates and flip-flops: 56 x 44, kind 26 (a clock) is not used here
                return (q[1] - 28, q[1] + 28, q[2] - 22, q[2] + 22)
            w_ = 16 if q[4] == 16 else 32 if q[4] == 32 else 8
            rows_ = {REG8: w_ + 2, ADD8: 2 * w_ + 1, CNT8: w_ + 3, MUX8: 2 * w_ + 1, HEXD: w_, ROM32: 15, SCREEN: 15, RAM32: 24}[q[0]]
            return (q[1] - 44, q[1] + 44, q[2] - max(10 + 6 * rows_, 100 if q[0] == SCREEN else 0), q[2] + max(10 + 6 * rows_, 100 if q[0] == SCREEN else 0))
        fixed = [hb(q) for q in probe.parts if hb(q) and (q[1], q[2]) != (0, 0)]         # (0, 0): a gate or flip-flop that the packer places
        cells = []
        for j in range(44):
            for i in range(47):
                cx, cy = OX + 32 + CW * i, OY + 26 + CH * j
                if cy + 22 > (2040 if snd else 1880): continue
                if any(cx - 28 - 8 < b[1] and b[0] < cx + 28 + 8 and cy - 22 - 8 < b[3] and b[2] < cy + 22 + 8 for b in fixed): continue
                cells.append((0 if cx >= 600 else 1, j, i, cx, cy))
        cells.sort(); cells = [(x, y) for _, _, _, x, y in cells]
        PACK = {}; at = 0
        for g in ('inv', 'hit', 'chs', 'run', 'misc', 'dec', 'flag', 'sb', 'bcd', 'bl', 'rl', 'sn'):
            n = counts.get(g, 0); PACK[g] = cells[at:at + n]; at += n
            assert len(PACK[g]) == n, 'no room for the gates of group %s' % g
        for g in PACK: PACK[g].reverse()
    def spot(g):
        n = grids.get(g, 0); grids[g] = n + 1
        if PACK is not None: return PACK[g].pop()
        if g not in GRID: return 0, 0
        x0, y0, cols, dx, dy = GRID[g]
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
    ins  = ['CLK', 'R', 'L', 'D', 'U'] + (['SCLK'] if snd else [])
    outs = ['X%d' % i for i in range(6)] + ['Y%d' % i for i in range(6)] + ['C0', 'C1', 'WE'] + (['SND'] if snd else [])
    for i, n in enumerate(ins):  c.add('in_' + n,  PIN, INX, CY + 256 * (i - 2), 0, 0, *pack(n))
    for i, n in enumerate(outs): c.add('out_' + n, PIN, OUTX, CY - 280 + 160 * (i - 7) + 280, 0, 0, *pack(n))
    CLKr = ('in_CLK', 0)

    # ---- fetch: 16-bit counter, four ROM lanes (13 address bits from the counter, 2 lane bits) ----
    c.add('pc', CNT8, -1000, -300, 16); c.add('hexPC', HEXD, -1000, -30, 16)
    for n, y in (('romE', -330), ('romO', -100), ('romA', 130), ('romC', 360)): c.add(n, ROM32, -760, y)
    c.add('one', NOT, -1000, 130)                         # unwired input: constant 1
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
    c.add('selr', REG8, -1000, 260)
    wire(CLKr, ('selr', 8))
    for i in range(8): wire(arg(i), ('selr', i))
    s0, s1 = ('selr', 10), ('selr', 11)
    dec = dec4(s0, s1, 'dec')
    if big:                                  # slots 0..3 need the third select bit low, slot 4 needs it high
        s2 = ('selr', 12); ns2 = gate(NOT, s2, g='dec')
        d4 = dec
        dec = [gate(AND, d_, ns2, g='dec') for d_ in d4] + [gate(AND, d4[0], s2, g='dec')]
        if hud: dec.append(gate(AND, d4[1], s2, g='dec'))      # sprite 5 has no registers: its flags read signals (see below)
        if rules: dec.append(gate(AND, d4[2], s2, g='dec'))    # and so has sprite 6: its flags 0 and 1 say 'skip this frame' for the two pairs of chasers
    ax = ex(4); nax = gate(NOT, ax, g='dec')
    sg = ex(2); nsg = gate(NOT, sg, g='dec')

    # ---- datapath: four X registers, four Y registers, one adder each ----
    BY = 850 if big else 700
    NS = 5 if big else 4                     # sprite registers per axis
    DX = 150 if big else 0                   # the blocks after the final mux sit one column further right on level 4
    for a, oy in (('X', 0), ('Y', BY)):
        for e in range(NS): c.add('reg%s%d' % (a, e), REG8, -560, -350 + oy + 170*e)
        c.add('mx%s01' % a, MUX8, -410, -265 + oy); c.add('mx%s23' % a, MUX8, -410, 75 + oy)
        if big:
            c.add('mxA' + a, MUX8, -260, -95 + oy); c.add('mx%s' % a, MUX8, -110, 85 + oy)
            c.add('mxL' + a, MUX8, 40, 85 + oy); c.add('add' + a, ADD8, 190, 85 + oy)
        else:
            c.add('mx%s' % a, MUX8, -260, -95 + oy)
            c.add('mxL' + a, MUX8, -110, -95 + oy); c.add('add' + a, ADD8, 40, -95 + oy)
        for e in range(NS):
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
    HY = 85 if big else -95
    c.add('hexX', HEXD, 190 + DX, HY); c.add('hexY', HEXD, 190 + DX, HY + BY)
    for i in range(8): wire(('regX0', 10 + i), ('hexX', i)); wire(('regY0', 10 + i), ('hexY', i))
    if not hud:
        for i in range(6): wire(('mxX', 17 + i), ('out_X%d' % i, 0)); wire(('mxY', 17 + i), ('out_Y%d' % i, 0))
        wire(ex(0), ('out_C0', 0)); wire(ex(1), ('out_C1', 0))

    # ---- button latches (copied once per loop, when a LATCH instruction is reached) ----
    for i, n in enumerate('RLDU'):
        c.add('l' + n, DFF, -1000, 444 + 256*i)
        wire(('in_' + n, 0), ('l' + n, 0)); wire(op(6), ('l' + n, 1))

    # ---- hit detector: |player - selected| <= 2 on both axes (mod 64) ----
    c.add('hitX', ADD8, 340 + DX, HY); c.add('hitY', ADD8, 340 + DX, HY + BY)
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
            c.add(flags[(m, k)], DFF, -880 + 80 * (4 * (m - 1) + k), 1330 if big else 1000)
    if hud: c.add('mt', CNT8, 380, 1740, 0); c.add('pdone', DFF, 720, 1260)          # signals that sprite 5's flags read
    if rules:
        for nm in ('skAb', 'skBb'):                           # buffers for the signals that sprite 6's flags read (wired when the signals exist)
            x_, y_ = spot('flag'); c.add(nm, OR, x_, y_)
        c.add('ldX', ADD8, 1740, -200); c.add('ldY', ADD8, 1740, 60)      # difference to the player plus the lead (see the level 7 block)
    flag = tree(OR, [gate(AND, gate(AND, dec[m], cdec[k], g='flag'), (flags[(m, k)], 2), g='flag')
                     for m in MOBS for k in range(4)]
                    + ([gate(AND, gate(AND, dec[5], cdec[0], g='flag'), ('mt', 16), g='flag'),         # sprite 5, flag 0: the menu time is up
                        gate(AND, gate(AND, dec[5], cdec[1], g='flag'), ('pdone', 2), g='flag')] if hud else [])
                    + ([gate(AND, gate(AND, dec[6], cdec[0], g='flag'), ('skAb', 2), g='flag'),         # sprite 6, flag 0: Blinky and Pinky skip this frame
                        gate(AND, gate(AND, dec[6], cdec[1], g='flag'), ('skBb', 2), g='flag')] if rules else []), 'flag')
    if big:         # the player's flag 0 is not a direction flag: it restarts the frame counter (see below)
        flags[(0, 0)] = 'dead'; c.add('dead', DFF, 400, 1330)
        if sb: flags[(0, 1)] = 'go'; c.add('go', DFF, 480, 1330)      # player flag 1 starts the table insert (the hit routine sets it, the loop clears it)
        if hud:        # player flags 2 and 3: the menu is on, and the table cells are being wiped
            flags[(0, 2)] = 'menu'; c.add('menu', DFF, 560, 1260); flags[(0, 3)] = 'wipe'; c.add('wipe', DFF, 640, 1260)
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
            d = [(('ld' if rules else 'hit') + a, 17 + i) for i in range(6)]      # level 7: player + lead - mob, else player - mob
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
        if not hud: c.add('tmr', CNT8, -1000, 1500, 16)
        c.add('hexT', HEXD, -1000, 1760, 16)
        if not hud:
            wire(op(6), ('tmr', 16)); wire(('dead', 2), ('tmr', 18))
            for i in range(16): wire(('tmr', 19 + i), ('hexT', i))


    # ---- level 5: the table of the ten longest runs ----
    # Two RAM32 parts (high and low byte of each score, entries at addresses 1..10, best first) that the simulator keeps in files.
    # When the player's flag 1 ('go') is set, the frame counter's value is put into the register S and a small sequencer walks the
    # table: for every entry T, if S > T then T and S swap. Each entry takes two clocks: first T is read into a register, then
    # (while the clock is low) S is written to the entry if S > T, and at the next edge S takes T's old value. So S ends as the
    # score that fell off the end. While nothing is being inserted the address counts 1..10 slowly, and the face shows rank and score.
    if sb and not hud:
        yr = GY + 210
        c.add('sbH', RAM32, 700, yr, 0, 0, *pack('scorehi')); c.add('sbL', RAM32, 840, yr, 0, 0, *pack('scorelo'))
        c.add('dmux', MUX8, 980, yr, 16); c.add('cmp', ADD8, 1120, yr, 16)
        c.add('sreg', REG8, 1260, yr, 16); c.add('told', REG8, 1400, yr, 16)
        for k, (n, kind, v) in enumerate((('amx', MUX8, 0), ('slowA', CNT8, 0), ('slowB', CNT8, 0), ('rank', CNT8, 0), ('hexR', HEXD, 0), ('hexS', HEXD, 16))):
            c.add(n, kind, -850 + 150 * k, 1760, v)
        for k, n in enumerate(('si0', 'si1', 'si2', 'si3', 'ph')): c.add(n, DFF, -200 + 80 * k, 1600)
        go = ('go', 2); ph = ('ph', 2); si = [('si%d' % k, 2) for k in range(4)]
        sg_ = lambda *a: gate(*a, g='sb')
        ngo = sg_(NOT, go)
        done = sg_(AND, sg_(AND, si[0], si[1]), sg_(AND, sg_(NOT, si[2]), si[3]))              # i = 11: the last entry (10) is finished
        busy = sg_(AND, go, sg_(NOT, done))
        bph = sg_(AND, busy, ph)                                                              # the second clock of an entry
        nph = sg_(NOT, ph)
        wire(sg_(AND, nph, busy), ('ph', 0)); wire(CLKr, ('ph', 1))                            # ph toggles while busy
        inc = bph                                                                             # i counts up at the end of that second clock
        cy = inc; nxt = []
        for k in range(4):
            nxt.append(sg_(XOR, si[k], cy)); cy = sg_(AND, si[k], cy)
        wire(sg_(OR, ngo, nxt[0]), ('si0', 0))
        for k in (1, 2, 3): wire(sg_(AND, go, nxt[k]), ('si%d' % k, 0))
        for k in range(4): wire(CLKr, ('si%d' % k, 1))
        # address: the entry being worked on, or the one on show
        for k in range(4):
            wire(('rank', 11 + k), ('amx', k)); wire(si[k], ('amx', 8 + k))
            for r in ('sbH', 'sbL'): wire(('amx', 17 + k), (r, k))
        wire(busy, ('amx', 16))
        # T (the entry just read) and S (the score being inserted)
        for i in range(8): wire(('sbL', 23 + i), ('told', i)); wire(('sbH', 23 + i), ('told', 8 + i))
        wire(CLKr, ('told', 16))
        for i in range(16):
            wire(('tmr', 19 + i), ('dmux', i)); wire(('told', 18 + i), ('dmux', 16 + i)); wire(('dmux', 33 + i), ('sreg', i))
            wire(('told', 18 + i), ('cmp', i)); wire(sg_(NOT, ('sreg', 18 + i)), ('cmp', 16 + i))
        wire(go, ('dmux', 32)); wire(one, ('cmp', 32))
        gt = sg_(NOT, ('cmp', 49))                                                             # T + not S + 1 has no carry out exactly when S > T
        sw = sg_(AND, bph, gt)
        wire(CLKr, ('sreg', 16)); wire(sg_(NOT, sg_(OR, ngo, sw)), ('sreg', 17))               # S follows the counter until 'go', then only swaps
        we = sg_(AND, sw, nclk)
        for r in ('sbH', 'sbL'): wire(we, (r, 31))
        for i in range(8): wire(('sreg', 18 + i), ('sbL', 15 + i)); wire(('sreg', 26 + i), ('sbH', 15 + i))
        # what is on show: rank and score
        for i in range(8): wire(('sbL', 23 + i), ('hexS', i)); wire(('sbH', 23 + i), ('hexS', 8 + i)); wire(('amx', 17 + i), ('hexR', i))
        # the slow clock for the rank counter: about 1.4 s at 3000 Hz
        wire(CLKr, ('slowA', 8)); wire(('slowA', 18), ('slowB', 8)); wire(('slowB', 14), ('rank', 8))
        wire(one, ('rank', 0))
        b = [('rank', 11 + k) for k in range(4)]
        wire(sg_(AND, sg_(AND, sg_(NOT, b[0]), b[1]), sg_(AND, sg_(NOT, b[2]), b[3])), ('rank', 9))   # after 10 comes 1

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
    if hud:
        # ================= level 6: the time and the table drawn on the screen by the chip itself =================
        dead_q, menu_q, wipe_q, go, ph, pdone_q = ('dead', 2), ('menu', 2), ('wipe', 2), ('go', 2), ('ph', 2), ('pdone', 2)
        def dff(name, g):
            x, y = spot(g); c.add(name, DFF, x, y)
        # ---- the time: tenths of a second as four decimal digits (BCD). A divider counts HZ / 10 clocks; frozen while the menu is up, zero while 'dead' ----
        TK = HZ // 10
        c.add('div', CNT8, 230, 1740, 16)
        wire(CLKr, ('div', 16))
        lit_t = [('div', 19 + i) if (TK - 1) >> i & 1 else gate(NOT, ('div', 19 + i), g='bcd') for i in range(max(1, (TK - 1).bit_length()))]
        tick = tree(AND, lit_t, 'bcd')                                       # high during the last clock of a tenth
        wire(gate(OR, tick, dead_q, g='bcd'), ('div', 18))
        nmenu, rstn = gate(NOT, menu_q, g='bcd'), gate(NOT, dead_q, g='bcd')
        for d in range(4):
            for b in range(4): dff('bd%d%d' % (d, b), 'bcd')
        bq = lambda d, b: ('bd%d%d' % (d, b), 2)
        cin = gate(AND, tick, nmenu, g='bcd')
        for d in range(4):
            co = gate(AND, cin, gate(AND, bq(d, 0), bq(d, 3), g='bcd'), g='bcd')     # a digit is 9 and gets a carry: back to 0
            keep = gate(AND, gate(NOT, co, g='bcd'), rstn, g='bcd')
            carry = cin
            for b in range(4):
                wire(gate(AND, keep, gate(XOR, bq(d, b), carry, g='bcd'), g='bcd'), ('bd%d%d' % (d, b), 0)); wire(CLKr, ('bd%d%d' % (d, b), 1))
                if b < 3: carry = gate(AND, bq(d, b), carry, g='bcd')
            cin = co
        bcd = [bq(d, b) for d in range(4) for b in range(4)]
        for i in range(16): wire(bcd[i], ('hexT', i))
        if rules:
            # ---- level 7 ----
            rl = lambda *a: gate(*a, g='rl')
            # a frame counter of 2 bits (one step for each LATCH): the chasers that are slower than the player skip some frames
            dff('fp0', 'rl'); dff('fp1', 'rl'); fp0, fp1 = ('fp0', 2), ('fp1', 2)
            wire(rl(NOT, fp0), ('fp0', 0)); wire(rl(XOR, fp1, fp0), ('fp1', 0)); wire(op(6), ('fp0', 1)); wire(op(6), ('fp1', 1))
            # how long the run has lasted: 15, 30 and 60 seconds (digits of the time: bcd[12:16] hundreds, [8:12] tens, [4:8] ones)
            any3 = tree(OR, bcd[12:16], 'rl')
            b0, b1, b2, b3 = bcd[8:12]; c0, c1, c2, c3 = bcd[4:8]
            o32 = rl(OR, b3, b2)
            ge2 = rl(OR, o32, b1)                                          # tens >= 2
            eq1 = rl(AND, rl(NOT, ge2), b0)                                # tens == 1
            ge5 = rl(OR, c3, rl(AND, c2, rl(OR, c1, c0)))                  # ones >= 5
            t15 = rl(OR, any3, rl(OR, ge2, rl(AND, eq1, ge5)))
            t30 = rl(OR, any3, rl(OR, o32, rl(AND, b1, b0)))               # tens >= 3
            t60 = rl(OR, any3, rl(OR, b3, rl(AND, b2, b1)))                # tens >= 6
            nf0, f10 = rl(NOT, fp0), rl(AND, fp1, fp0)
            def skip(ta, tb):       # moves every other frame until ta, then 3 of 4 frames until tb, then every frame
                return rl(OR, rl(AND, rl(NOT, ta), nf0), rl(AND, rl(AND, ta, rl(NOT, tb)), f10))
            for nm, sg in (('skAb', skip(t15, t30)), ('skBb', skip(t30, t60))): wire(sg, (nm, 0)); wire(sg, (nm, 1))
            # the lead: Pinky (sprite 2) aims 8 pixels ahead of the direction that is held, while the player is not near. ld = (player - mob) + lead
            lead_en = rl(AND, dec[2], rl(NOT, near))
            pR, pL, pD, pU = [('l' + n, 2) for n in 'RLDU']
            for a, plus, minus in (('X', pR, pL), ('Y', pD, pU)):
                for i in range(8): wire(('hit' + a, 17 + i), ('ld' + a, i))
                wire(rl(AND, lead_en, rl(OR, plus, minus)), ('ld' + a, 8 + 3))      # +8 is 00001000, -8 is 11111000
                m_ = rl(AND, lead_en, minus)
                for i in (4, 5, 6, 7): wire(m_, ('ld' + a, 8 + i))
        # the menu lasts about 3 seconds: a counter of tenths that is held at 0 while there is no menu
        wire(tick, ('mt', 8)); wire(gate(NOT, menu_q, g='bcd'), ('mt', 10))
        # ---- the table (as in level 5, but the score is the time) ----
        c.add('sbH', RAM32, 700, 1500, 0, 0, *pack('timehi')); c.add('sbL', RAM32, 840, 1500, 0, 0, *pack('timelo'))      # own files: console5's are in frames
        c.add('dmux', MUX8, 980, 1500, 16); c.add('cmp', ADD8, 1120, 1500, 16); c.add('sreg', REG8, 1260, 1500, 16); c.add('told', REG8, 1400, 1500, 16)
        c.add('amx', MUX8, -400, 1765, 0)
        for k, n in enumerate(('si0', 'si1', 'si2', 'si3', 'ph')): c.add(n, DFF, -200 + 80 * k, 1600)
        si = [('si%d' % k, 2) for k in range(4)]
        sg_ = lambda *a: gate(*a, g='sb')
        ngo = sg_(NOT, go)
        done = sg_(AND, sg_(AND, si[0], si[1]), sg_(AND, sg_(NOT, si[2]), si[3]))
        busy = sg_(AND, go, sg_(NOT, done)); bph = sg_(AND, busy, ph)
        wire(sg_(AND, sg_(NOT, ph), busy), ('ph', 0)); wire(CLKr, ('ph', 1))
        cy = bph; nxt = []
        for k in range(4):
            nxt.append(sg_(XOR, si[k], cy)); cy = sg_(AND, si[k], cy)
        wire(sg_(OR, ngo, nxt[0]), ('si0', 0))
        for k in (1, 2, 3): wire(sg_(AND, go, nxt[k]), ('si%d' % k, 0))
        for k in range(4): wire(CLKr, ('si%d' % k, 1))
        for i in range(8): wire(('sbL', 23 + i), ('told', i)); wire(('sbH', 23 + i), ('told', 8 + i))
        wire(CLKr, ('told', 16))
        for i in range(16):
            wire(bcd[i], ('dmux', i)); wire(('told', 18 + i), ('dmux', 16 + i)); wire(('dmux', 33 + i), ('sreg', i))
            wire(('told', 18 + i), ('cmp', i)); wire(sg_(NOT, ('sreg', 18 + i)), ('cmp', 16 + i))
        wire(go, ('dmux', 32)); wire(one, ('cmp', 32))
        sw = sg_(AND, bph, sg_(NOT, ('cmp', 49)))
        wire(CLKr, ('sreg', 16)); wire(sg_(NOT, sg_(OR, ngo, sw)), ('sreg', 17))
        we = sg_(AND, sw, nclk)
        for r in ('sbH', 'sbL'): wire(we, (r, 31))
        for i in range(8): wire(('sreg', 18 + i), ('sbL', 15 + i)); wire(('sreg', 26 + i), ('sbH', 15 + i))
        if snd:
            # ---- level 8: sounds. Four events (the game starts, a chaser tier is reached, you are caught, you are in the table) each start a
            # pattern of up to 8 steps (divisor, length) read from the .bin; the tone is a square wave from a counter that is reset when it
            # equals the divisor, so it is SND_HZ / (2 * (divisor + 1)). Everything here is clocked by the sound clock (SCLK, which must not
            # be slower than CLK: the events are levels of the game's clock). ----
            from program2 import SND_SU, SND_BASE
            sn = lambda *a: gate(*a, g='sn')
            SC = ('in_SCLK', 0)
            c.add('sdv', CNT8, 520, 1850, 16); c.add('tcn', CNT8, 660, 1850, 0); c.add('rsd', ROM32, 800, 1850); c.add('rsl', ROM32, 940, 1850)
            names_ = ('act', 'id0', 'id1', 'st0', 'st1', 'st2', 'lc0', 'lc1', 'lc2', 'lc3', 'sq', 'pd', 'pb', 'pc0', 'pc1', 'made')
            for nm in names_: dff(nm, 'sn')
            q = lambda nm: (nm, 2)
            act, sq, made_q = q('act'), q('sq'), q('made')
            idq = [q('id0'), q('id1')]; stq = [q('st%d' % k) for k in range(3)]; lcq = [q('lc%d' % k) for k in range(4)]
            # a tick every 1/16 second
            wire(SC, ('sdv', 16))
            tk = tree(AND, [('sdv', 19 + i) if (SND_SU - 1) >> i & 1 else sn(NOT, ('sdv', 19 + i)) for i in range(max(1, (SND_SU - 1).bit_length()))], 'sn')
            # the events: a new game (the restart flag rises), a run is over and its time is not 0 (the table insert has just finished),
            # the tier of the chasers goes up (a 2 bit count of the 15, 30 and 60 second signals), and whether the run is in the table
            wire(dead_q, ('pd', 0)); wire(busy, ('pb', 0))
            e_start = sn(AND, dead_q, sn(NOT, q('pd')))
            e_res = sn(AND, sn(AND, sn(NOT, busy), q('pb')), tree(OR, bcd, 'sn'))
            tc1, tc0 = t30, sn(XOR, sn(XOR, t15, t30), t60)
            wire(tc0, ('pc0', 0)); wire(tc1, ('pc1', 0))
            e_tier = sn(AND, sn(OR, tc1, tc0), sn(OR, sn(XOR, tc1, q('pc1')), sn(XOR, tc0, q('pc0'))))
            wire(sn(AND, sn(NOT, dead_q), sn(OR, made_q, sw)), ('made', 0)); wire(CLKr, ('made', 1))      # a write into the table: this run is in it
            newev = sn(OR, sn(OR, e_start, e_tier), e_res)
            idn = [sn(OR, e_tier, sn(AND, e_res, made_q)), e_res]                                         # 0 start, 1 tier, 2 caught, 3 in the table
            wire(sn(OR, tk, newev), ('sdv', 18))                                                            # the units start counting again with each event
            # the current step of the current pattern
            for r, base in (('rsd', SND_BASE), ('rsl', SND_BASE + 64)):
                for k in range(3): wire(stq[k], (r, k))
                for k in range(2): wire(idq[k], (r, 3 + k))
                for b in range(15):
                    if base >> b & 1: wire(one, (r, b))
            div = [('rsd', 15 + i) for i in range(8)]; ln = [('rsl', 15 + i) for i in range(4)]
            # the tone
            tq = [('tcn', 11 + i) for i in range(8)]
            match = sn(NOT, tree(OR, [sn(XOR, tq[i], div[i]) for i in range(8)], 'sn'))
            rest = sn(NOT, tree(OR, div, 'sn'))
            wire(SC, ('tcn', 8))
            wire(sn(AND, sn(AND, act, sn(NOT, rest)), sn(XOR, sq, match)), ('sq', 0))
            # the sequence: every tick adds to the length counter; when it reaches the step's length the next step starts; a length of 15 ends
            eqlc = sn(NOT, tree(OR, [sn(XOR, lcq[i], ln[i]) for i in range(4)], 'sn'))
            adv = sn(AND, sn(AND, act, tk), eqlc)
            stop = sn(OR, tree(AND, ln, 'sn'), sn(AND, adv, tree(AND, stq, 'sn')))
            wire(sn(OR, sn(OR, sn(OR, match, sn(NOT, act)), newev), adv), ('tcn', 10))                          # the tone counter starts again at each new step
            wire(sn(OR, newev, sn(AND, act, sn(NOT, stop))), ('act', 0))
            nclr, carry = sn(NOT, sn(OR, newev, adv)), sn(AND, act, tk)
            for k in range(4):
                wire(sn(AND, nclr, sn(XOR, lcq[k], carry)), ('lc%d' % k, 0))
                if k < 3: carry = sn(AND, lcq[k], carry)
            nnew, carry = sn(NOT, newev), adv
            for k in range(3):
                wire(sn(AND, nnew, sn(XOR, stq[k], carry)), ('st%d' % k, 0))
                if k < 2: carry = sn(AND, stq[k], carry)
            for k in range(2): wire(sn(OR, sn(AND, newev, idn[k]), sn(AND, nnew, idq[k])), ('id%d' % k, 0))
            for nm in names_:
                if nm != 'made': wire(SC, (nm, 1))
            wire(sq, ('out_SND', 0))
        # ---- the blitter: draws 4 x 8 pixel cells, one pixel in every clock that the program is not plotting ----
        from program2 import HUD_BASE, FONT_BASE, HUD_CELLS
        for i in range(5): dff('bp%d' % i, 'bl')
        for i in range(7): dff('bk%d' % i, 'bl')
        pq = [('bp%d' % i, 2) for i in range(5)]; kq = [('bk%d' % i, 2) for i in range(7)]
        bl = lambda *a: gate(*a, g='bl')
        bdo = bl(NOT, pl)                                                      # the program is not plotting: the blitter may
        cy = bdo; pn = []
        for i in range(5):
            pn.append(bl(XOR, pq[i], cy)); cy = bl(AND, pq[i], cy)
        nk = [bl(NOT, k) for k in kq]
        lim_all = bl(OR, menu_q, wipe_q)                                       # menu or wipe: all cells; otherwise only the live time (cells 0 to 4)
        eqn = lambda n: tree(AND, [kq[i] if n >> i & 1 else nk[i] for i in range(7)], 'bl')
        klast = bl(OR, bl(AND, lim_all, eqn(HUD_CELLS - 1)), bl(AND, bl(NOT, lim_all), eqn(4)))
        wrapk = bl(AND, cy, klast)
        nwrap = bl(NOT, wrapk); kc = cy; kn = []
        for i in range(7):
            kn.append(bl(XOR, kq[i], kc))
            if i < 6: kc = bl(AND, kq[i], kc)
        for i in range(5): wire(pn[i], ('bp%d' % i, 0)); wire(CLKr, ('bp%d' % i, 1))
        for i in range(7): wire(bl(AND, nwrap, kn[i]), ('bk%d' % i, 0)); wire(CLKr, ('bk%d' % i, 1))
        dff('w1', 'bl'); w1 = ('w1', 2)                                                 # the pass that was running when the wipe began ends ...
        wire(bl(AND, wipe_q, bl(OR, w1, wrapk)), ('w1', 0)); wire(CLKr, ('w1', 1))
        wire(bl(AND, wipe_q, bl(OR, pdone_q, bl(AND, w1, wrapk))), ('pdone', 0)); wire(CLKr, ('pdone', 1))   # ... and then one whole pass of wiping
        # the cell: position and source from the layout, the glyph from the font
        c.add('rlp', ROM32, -850, 1765); c.add('rls', ROM32, -700, 1765); c.add('rfn', ROM32, -550, 1765)
        for i in range(7): wire(kq[i], ('rlp', 2 + i)); wire(kq[i], ('rls', 2 + i))
        wire(one, ('rlp', 9)); wire(one, ('rls', 9)); wire(one, ('rls', 0))              # HUD_BASE = 512, the source byte is the second of the 4
        assert HUD_BASE == 512 and FONT_BASE == 1024
        pos = [('rlp', 15 + i) for i in range(8)]; src = [('rls', 15 + i) for i in range(8)]
        # the table: which entry is wanted, and which byte / nibble of it
        for k in range(4): wire(src[2 + k], ('amx', k)); wire(si[k], ('amx', 8 + k)); [wire(('amx', 17 + k), (r, k)) for r in ('sbH', 'sbL')]
        wire(busy, ('amx', 16))
        c.add('tbm', MUX8, -100, 1765); c.add('dtm', MUX8, -250, 1765)
        for i in range(8):
            wire(('sbL', 23 + i), ('tbm', i)); wire(('sbH', 23 + i), ('tbm', 8 + i)); wire(bcd[i], ('dtm', i)); wire(bcd[8 + i], ('dtm', 8 + i))
        wire(src[1], ('tbm', 16)); wire(src[1], ('dtm', 16))
        nj0 = bl(NOT, src[0])
        nibble = lambda m: [bl(OR, bl(AND, (m, 17 + k), nj0), bl(AND, (m, 21 + k), src[0])) for k in range(4)]
        tnib, dnib = nibble('tbm'), nibble('dtm')
        nks = [bl(NOT, x) for x in (src[6], src[7])]
        is_const, is_time, is_tab = bl(AND, nks[0], nks[1]), bl(AND, nks[1], src[6]), bl(AND, src[7], nks[0])
        const = [bl(NOT, src[0]), bl(NOT, src[1]), src[2], bl(NOT, src[3])]               # a constant is stored xor 11 (a record of zeros is a blank)
        raw = [bl(OR, bl(OR, bl(AND, is_const, const[k]), bl(AND, is_time, dnib[k])), bl(AND, is_tab, tnib[k])) for k in range(4)]
        kge5 = bl(OR, bl(OR, bl(OR, kq[3], kq[4]), bl(OR, kq[5], kq[6])), bl(AND, kq[2], bl(OR, kq[1], kq[0])))
        blank = bl(AND, kge5, bl(NOT, menu_q))                                             # not the menu: the table cells are blank
        nblank = bl(NOT, blank)
        code = [bl(OR, blank, bl(AND, nblank, raw[0])), bl(OR, blank, bl(AND, nblank, raw[1])), bl(AND, nblank, raw[2]), bl(OR, blank, bl(AND, nblank, raw[3]))]
        for i in range(3): wire(pq[2 + i], ('rfn', i))
        for k in range(4): wire(code[k], ('rfn', 3 + k))
        wire(one, ('rfn', 10))
        q3 = [('rfn', 15 + k) for k in range(3)]
        nc0, nc1 = bl(NOT, pq[0]), bl(NOT, pq[1])
        lit = bl(OR, bl(OR, bl(AND, q3[0], bl(AND, nc0, nc1)), bl(AND, q3[1], bl(AND, pq[0], nc1))), bl(AND, q3[2], bl(AND, nc0, pq[1])))
        # ---- the pins: the program's pixel, or the blitter's, and a write in every clock ----
        c.add('omux', MUX8, 1560, 1400, 16)
        for i in range(6): wire(('mxX', 17 + i), ('omux', i)); wire(('mxY', 17 + i), ('omux', 6 + i))
        wire(ex(0), ('omux', 12)); wire(ex(1), ('omux', 13))
        blitpix = [pq[0], pq[1], pos[0], pos[1], pos[2], pos[3], pq[2], pq[3], pq[4], pos[4], pos[5], pos[6], lit, lit]
        for i, sgn in enumerate(blitpix): wire(sgn, ('omux', 16 + i))
        wire(bdo, ('omux', 32))
        for i, nm in enumerate(['X%d' % i for i in range(6)] + ['Y%d' % i for i in range(6)] + ['C0', 'C1']): wire(('omux', 33 + i), ('out_' + nm, 0))
        # only the glyph's own 3 x 5 pixels are written: the blank column and rows of a cell are left alone (a ring that passes under the time is not wiped)
        skip = bl(OR, bl(AND, pq[0], pq[1]), bl(AND, pq[4], bl(OR, pq[2], pq[3])))
        wire(bl(AND, nclk, bl(NOT, bl(AND, bdo, skip))), ('out_WE', 0))
    else:
        wire(gate(AND, nclk, pl, g='misc'), ('out_WE', 0))
    wbase = gate(AND, nclk, gate(AND, op(4), run, g='misc'), g='misc')        # SETF: a flag is written while the clock is low
    for (m, k), f in flags.items():
        wire(gate(AND, wbase, gate(AND, dec[m], wdec[k], g='flag'), g='flag'), (f, 1))
    c.refs = {'hit': hit, 'eq': eq, 'flag': flag, 'run': run}
    if chase: c.refs['chase'] = chs

    # ---- fit check: every part inside the face, no two parts touching (sizes as in src/board/widgets.oms baseHalfW / baseHalfH) ----
    def half(q):
        k = q[0]
        if k == PIN: return 14, 14
        if k < REG8 or k > SCREEN: return 28, 22                       # gates, DFF
        w = 16 if q[4] == 16 else 32 if q[4] == 32 else 8
        rows = {REG8: w + 2, ADD8: 2 * w + 1, CNT8: w + 3, MUX8: 2 * w + 1, HEXD: w, ROM32: 15, SCREEN: 15, RAM32: 24}[k]
        return 44, max(10 + 6 * rows, 100 if k == SCREEN else 0)
    FX0, FX1, FY0, FY1 = -1180, 1830, -440, (2040 if snd else 1880)
    boxes = [(q[1] - half(q)[0], q[1] + half(q)[0], q[2] - half(q)[1], q[2] + half(q)[1]) for q in c.parts]
    for i, (l, r, t, b) in enumerate(boxes):
        if big and not counts: break          # first pass: every gate is at one spot, nothing to check
        if q_is_pin(c.parts[i]): continue
        assert FX0 <= l and r <= FX1 and FY0 <= t and b <= FY1, 'part %d (kind %d) is outside the face: %s' % (i, c.parts[i][0], boxes[i])
        for j in range(i):
            if q_is_pin(c.parts[j]): continue
            m = boxes[j]
            assert r + 6 <= m[0] or m[1] + 6 <= l or b + 6 <= m[2] or m[3] + 6 <= t, 'parts %d and %d touch' % (j, i)
    # ---- face: pins on the left and right edges, outline round the pins (the circuit itself is much bigger) ----
    pinp = [q for q in c.parts if q[0] == PIN]
    x0, x1 = min(q[1] for q in pinp), max(q[1] for q in pinp)
    y0, y1 = min(q[2] for q in pinp) - 160, max(q[2] for q in pinp) + 160
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    near2 = min((p[1]-q[1])**2 + (p[2]-q[2])**2 for i, p in enumerate(pinp) for q in pinp[i+1:])
    s = 24.0 / near2 ** 0.5 if near2 > 256 else 1.0                          # closest pins 24 apart on the face (160 inside)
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
    if sb and not hud:                                                    # the table on show: its rank (R) and score (S), side by side under T
        for nm, lab, px in (('hexR', 'R', 30), ('hexS', 'S', 149.25)):
            spot_face.append((px, 160)); spot_parts.append(c.names[nm])
            art_shapes.append([3, fx(px - 36), fy(160), 0, 0, pack(lab)[0], 0, 5, 0, 0])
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
    if level >= 8: e.add('bz', BUZZ, 300, 200); e.add('gnd', GND, 380, 260)       # the sound: a buzzer on the SND pin
    for i, (n, code) in enumerate((('R', 262), ('L', 263), ('D', 264), ('U', 265))):
        e.add('k' + n, KEY, -400, -60 + 60*i, 0, 0, code)
    e.w('clk', 0, 'cpu', 0)
    for i, n in enumerate('RLDU'): e.w('k' + n, 0, 'cpu', 1 + i)
    if level >= 8: e.w('clk', 0, 'cpu', 5)                                          # the sound clock: the same clock (use a faster one for true notes and set SND_HZ)
    for i in range(15): e.w('cpu', (6 if level >= 8 else 5) + i, 'scr', i)
    if level >= 8: e.w('cpu', 21, 'bz', 0); e.w('bz', 1, 'gnd', 0)
    return {'version': 3, 'panX': 640, 'panY': 380, 'zoom': 0.9, 'parts': e.parts, 'wires': e.wires}

if __name__ == '__main__':
    from program2 import asm_text, assemble
    for level in (2, 3, 4, 5, 6, 7, 8):
        c, cb = chip(level)
        path = ROOT + '/chips/' + chipname(level) + '.chip'
        if '--chip' in sys.argv or not os.path.exists(path):   # the chip in the repo may have been edited in the app: only rewrite it when asked
            if os.path.exists(path) and level < 4:          # keep the face and its art as they are in the repo (they were scaled and adjusted by hand); only the circuit is laid out again
                old = json.load(open(path)); c['face'] = old['face']; c['art'] = old['art']
            json.dump(c, open(path, 'w'), separators=(',', ':'))
        asm = asm_text(level)
        binary, labels, n = assemble(asm)
        assert max(labels.values()) < 256, 'a jump target does not fit in the argument byte'
        json.dump(example(level, 3000), open(ROOT + '/examples/console%d.omni' % level, 'w'), separators=(',', ':'))
        open(ROOT + '/examples/console%d.asm' % level, 'w').write(asm)
        open(ROOT + '/examples/console%d.bin' % level, 'wb').write(binary)
        print('console%d: ok' % level, len(c['parts']), 'parts', len(c['wires']), 'wires,', n, 'instructions', labels)
