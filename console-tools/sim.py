# Check-model for the circuits in this folder: it re-implements the rules in src/sim/logic.oms
# (gates, blocks, clock edges, settle) so a generated chip can be run without the app.
# The circuit is flattened, ordered once (every gate after the gates that feed it) and turned into one
# straight-line Python function, so a settle costs about as much as the gate count.
#   NAND AND OR NOR XOR NOT, DFF, CLK, KEY, REG8 / CNT8 / ADD8 / MUX8 / HEXD (8, 16 or 32 bits wide), ROM32, SCREEN
import json, os, glob
ROOT = os.environ.get('CERQTS', '/home/claude/cerqts')
NAND, AND, OR, NOR, XOR, NOT, TRI, DFF, CLK = 18, 19, 20, 21, 22, 23, 24, 25, 26
REG8, ADD8, CNT8, MUX8, HEXD, ROM32, SCREEN, KEY, PIN, SUB = 30, 31, 32, 33, 34, 35, 37, 40, 16, 17
RAM32 = 36                  # kept between runs: `kept` maps a part's label to its 32 KB, as the app keeps it in projects/<n>.<label>.sav
GATES = (NAND, AND, OR, NOR, XOR, NOT)

def nameHash(s):
    h = 7
    for c in s: h = (h*31 + ord(c)) & 2147483647
    return h

def widthOf(kind, val):                      # Part.val holds the width of a register, adder, counter, mux, hex display
    return 16 if val == 16.0 else 32 if val == 32.0 else 8

class Sim:
    def __init__(self, omni, binfile, kept=None):
        self.kept = {} if kept is None else kept
        lib = {}
        for f in glob.glob(ROOT + '/chips/*.chip'):
            lib[nameHash(os.path.basename(f)[:-5])] = json.load(open(f))
        self.inst = []; self.uf = {}; self.subBase = {}
        def find(x):
            self.uf.setdefault(x, x)
            while self.uf[x] != x:
                self.uf[x] = self.uf[self.uf[x]]; x = self.uf[x]
            return x
        self.find = find
        def join(a, b): self.uf[find(a)] = find(b)
        def expand(circ, pinmap, top):
            ids = []
            for p in circ['parts']: ids.append(len(self.inst)); self.inst.append(p)
            pinno = 0
            for i, p in enumerate(circ['parts']):
                if p[0] == PIN:
                    if pinmap is not None and pinno in pinmap: join((ids[i], 0), pinmap[pinno])
                    pinno += 1
            for a, ap, b, bp in circ['wires']: join((ids[a], ap), (ids[b], bp))
            for i, p in enumerate(circ['parts']):
                if p[0] == SUB:
                    sub = lib[p[6]]
                    if top: self.subBase[i] = len(self.inst)
                    expand(sub, {n: (ids[i], n) for n in range(40)}, False)
            return ids
        self.topids = expand(omni, None, True)
        self.bin = open(binfile, 'rb').read()
        self.keys = {}
        self.writes = 0
        self.build()

    # ---- netlist ----
    def build(self):
        ids = {}
        def net(n, pin):
            r = self.find((n, pin))
            if r not in ids: ids[r] = len(ids)
            return ids[r]
        self.net = net
        gates, blocks, clks, keys, dffs = [], [], [], [], []
        for n, p in enumerate(self.inst):
            k = p[0]
            if k in GATES: gates.append((k, n))
            elif k == DFF: dffs.append(dict(n=n, q=0, last=0, d=net(n, 0), c=net(n, 1), o=net(n, 2)))
            elif k == CLK: clks.append(dict(n=n, o=net(n, 0), out=0, half=0.5 / p[4], acc=0.0))
            elif k == KEY: keys.append((net(n, 0), p[7]))
            elif k in (REG8, CNT8, ADD8, MUX8, HEXD, ROM32, SCREEN, RAM32):
                w = widthOf(k, p[4]); b = dict(k=k, n=n, w=w, state=0, last=0)
                if k == ROM32:
                    m = bytearray(32768); m[:len(self.bin)] = self.bin; b['mem'] = m
                if k == SCREEN: b['mem'] = bytearray(4096)
                if k == RAM32:
                    b['lbl'] = (p[7], p[8]); b['mem'] = bytearray(32768)
                    if b['lbl'] in self.kept: b['mem'][:] = self.kept[b['lbl']]
                blocks.append(b)
        self.dffs, self.clks, self.keyNets, self.blocks = dffs, clks, keys, blocks
        self.byInst = {b['n']: b for b in blocks}
        self.dffByInst = {d['n']: d for d in dffs}
        # nodes of the combinational part: (output nets, input nets, code)
        nodes = []
        N = lambda n, pins: [net(n, q) for q in pins]
        for k, n in gates:
            a, b = net(n, 0), net(n, 1)
            if k == NOT: nodes.append(([net(n, 1)], [a], 'v[%d]=1-v[%d]' % (net(n, 1), a)))
            else:
                o = net(n, 2)
                e = {NAND: '1-(v[%d]&v[%d])', AND: 'v[%d]&v[%d]', OR: 'v[%d]|v[%d]', NOR: '1-(v[%d]|v[%d])', XOR: 'v[%d]^v[%d]'}[k] % (a, b)
                nodes.append(([o], [a, b], 'v[%d]=%s' % (o, e)))
        bus = lambda ns: '|'.join('v[%d]<<%d' % (x, i) if i else 'v[%d]' % x for i, x in enumerate(ns))
        for b in blocks:
            k, n, w = b['k'], b['n'], b['w']
            if k == ADD8:
                A, B_ = N(n, range(0, w)), N(n, range(w, 2*w)); cin = net(n, 2*w)
                S = N(n, range(2*w+1, 3*w+1)); co = net(n, 3*w+1)
                code = 's=(%s)+(%s)+v[%d]\n' % (bus(A), bus(B_), cin)
                code += '\n'.join('v[%d]=(s>>%d)&1' % (x, i) for i, x in enumerate(S + [co]))
                nodes.append((S + [co], A + B_ + [cin], code))
            elif k == MUX8:
                A, B_ = N(n, range(0, w)), N(n, range(w, 2*w)); sel = net(n, 2*w)
                Y = N(n, range(2*w+1, 3*w+1))
                code = 's=(%s) if v[%d] else (%s)\n' % (bus(B_), sel, bus(A))
                code += '\n'.join('v[%d]=(s>>%d)&1' % (x, i) for i, x in enumerate(Y))
                nodes.append((Y, A + B_ + [sel], code))
            elif k in (ROM32, RAM32):
                A = N(n, range(0, 15)); Q = N(n, range(15, 23) if k == ROM32 else range(23, 31))
                code = 's=M%d[%s]\n' % (n, bus(A))
                code += '\n'.join('v[%d]=(s>>%d)&1' % (x, i) for i, x in enumerate(Q))
                nodes.append((Q, A, code))
        # state outputs (set after every edge): regs, counters, flip-flops, clocks
        self.src = []                       # (block or dff or clk, net list)
        for b in blocks:
            k, n, w = b['k'], b['n'], b['w']
            if k == REG8: b['qn'] = N(n, range(w + 2, 2*w + 2)); b['clk'] = net(n, w); b['hold'] = net(n, w + 1); b['dn'] = N(n, range(0, w))
            if k == CNT8: b['qn'] = N(n, range(w + 3, 2*w + 3)); b['clk'] = net(n, w); b['load'] = net(n, w + 1); b['rst'] = net(n, w + 2); b['dn'] = N(n, range(0, w))
            if k == SCREEN: b['clk'] = net(n, 14); b['xn'] = N(n, range(0, 6)); b['yn'] = N(n, range(6, 12)); b['sn'] = N(n, range(12, 14))
            if k == HEXD: b['dn'] = N(n, range(0, w))
            if k == RAM32: b['clk'] = net(n, 31); b['an'] = N(n, range(0, 15)); b['dn'] = N(n, range(15, 23))
        # order: a node runs after the nodes that drive its inputs
        drv = {}
        for i, (outs, ins, code) in enumerate(nodes):
            for o in outs:
                if o in drv: raise Exception('net driven twice: ' + str(o))
                drv[o] = i
        order, state, deps = [], [0] * len(nodes), [set(drv[x] for x in nodes[i][1] if x in drv) - {i} for i in range(len(nodes))]
        def visit(i, stack):
            if state[i] == 2: return
            if state[i] == 1: raise Exception('combinational loop through node %d' % i)
            state[i] = 1
            for d in deps[i]: visit(d, stack)
            state[i] = 2; order.append(i)
        import sys; sys.setrecursionlimit(10000)
        for i in range(len(nodes)): visit(i, [])
        src = 'def comb(v, ' + ', '.join('M%d' % b['n'] for b in blocks if b['k'] in (ROM32, RAM32)) + '):\n'
        for i in order: src += ''.join('    ' + l + '\n' for l in nodes[i][2].split('\n'))
        src += '    return v\n'
        env = {}
        exec(src, env)
        self.combf = env['comb']
        self.roms = [b['mem'] for b in blocks if b['k'] in (ROM32, RAM32)]
        self.nnets = len(ids)
        self.v = [0] * (self.nnets + 1)
        self.net = net
        self.nnets = len(ids)
        self.v = [0] * (len(ids) + 1)
        self.t = 0.0
        for c in clks: c['acc'] = 0.0
        self.settle()

    # ---- running ----
    def comb(self):
        v = self.v
        for nn, code in self.keyNets: v[nn] = 1 if self.keys.get(code) else 0
        for c in self.clks: v[c['o']] = c['out']
        for d in self.dffs: v[d['o']] = d['q']
        for b in self.blocks:
            if 'qn' in b:
                s = b['state']
                for i, x in enumerate(b['qn']): v[x] = (s >> i) & 1
        self.combf(v, *self.roms)
    def rdbus(self, ns):
        v = self.v; r = 0
        for i, x in enumerate(ns): r |= v[x] << i
        return r
    def edges(self):
        v = self.v; any_ = False
        for d in self.dffs:
            c = v[d['c']]; d['next'] = d['q']
            if c == 1 and d['last'] == 0: d['next'] = v[d['d']]
            d['last'] = c
        for b in self.blocks:
            if 'clk' not in b: continue
            k = b['k']; w = b['w']; b['next'] = b['state']
            c = v[b['clk']]
            if c == 1 and b['last'] == 0:
                if k == REG8 and v[b['hold']] == 0: b['next'] = self.rdbus(b['dn'])
                if k == CNT8:
                    b['next'] = (b['state'] + 1) & ((1 << w) - 1)
                    if v[b['load']]: b['next'] = self.rdbus(b['dn'])
                    if v[b['rst']]: b['next'] = 0
                if k == RAM32:
                    b['mem'][self.rdbus(b['an'])] = self.rdbus(b['dn']); b['dirty'] = True
                if k == SCREEN:
                    b['mem'][self.rdbus(b['yn']) * 64 + self.rdbus(b['xn'])] = self.rdbus(b['sn']); self.writes += 1
            b['last'] = c
        for b in self.blocks:
            if 'clk' in b and b['next'] != b['state']: b['state'] = b['next']; any_ = True
        for d in self.dffs:
            if d['next'] != d['q']: d['q'] = d['next']; any_ = True
        return any_
    def settle(self):
        self.comb()
        n = 0
        while n < 8 and self.edges(): self.comb(); n += 1
    def step(self, dt):
        for c in self.clks: c['acc'] += dt
        more = True
        while more:
            more = False
            for c in self.clks:
                if c['acc'] >= c['half']:
                    c['acc'] -= c['half']; c['out'] = 1 - c['out']; more = True
            if more: self.settle()
    def run(self, seconds, dt=0.0005):
        for _ in range(int(seconds / dt)): self.step(dt)
    def tick(self, n=1):                      # n whole clock cycles of the first clock (two toggles each)
        c = self.clks[0]
        for _ in range(2 * n): c['out'] = 1 - c['out']; self.settle()
    # ---- looking at it ----
    def keep(self):                           # what the app does after every run slice: write the RAM32 parts that changed to their files
        for b in self.blocks:
            if b['k'] == RAM32 and b.get('dirty'): self.kept[b['lbl']] = bytes(b['mem']); b['dirty'] = False
    def screen(self): return [b for b in self.blocks if b['k'] == SCREEN][0]['mem']
    def reg(self, which):                     # hex displays in chip order
        h = [b for b in self.blocks if b['k'] == HEXD]
        return self.rdbus(h[which]['dn'])
    def dots(self):
        m = self.screen(); return [(i % 64, i // 64, m[i]) for i in range(4096) if m[i]]
    def state(self, top, local):              # value held by the register / counter / flip-flop `local` inside chip number `top`
        n = self.subBase[top] + local
        return self.byInst[n]['state'] if n in self.byInst else self.dffByInst[n]['q']
    def netval(self, top, local, pin):
        return self.v[self.net(self.subBase[top] + local, pin)]
