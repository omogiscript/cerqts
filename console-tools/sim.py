# Re-implementation of the rules in src/sim/logic.oms (gates, blocks, edges, settle) to check generated circuits.
import json, sys
import os
ROOT = os.environ.get('CERQTS', '/home/claude/cerqts')
NAND, AND, OR, NOR, XOR, NOT, TRI, DFF, CLK = 18, 19, 20, 21, 22, 23, 24, 25, 26
REG8, ADD8, CNT8, MUX8, HEXD, ROM32, SCREEN, KEY, PIN, SUB = 30, 31, 32, 33, 34, 35, 37, 40, 16, 17
def nameHash(s):
    h = 7
    for c in s: h = (h*31 + ord(c)) & 2147483647
    return h

class Sim:
    def __init__(self, omni, binfile):
        lib = {}
        import glob, os
        for f in glob.glob(ROOT + '/chips/*.chip'):
            lib[nameHash(os.path.basename(f)[:-5])] = json.load(open(f))
        self.inst = []                     # (kind, params)
        self.uf = {}
        def find(x):
            self.uf.setdefault(x, x)
            while self.uf[x] != x:
                self.uf[x] = self.uf[self.uf[x]]; x = self.uf[x]
            return x
        self.find = find
        def join(a, b): self.uf[find(a)] = find(b)
        self.top = []                      # per top-level part: list of pin keys
        def expand(circ, pinmap):
            # returns local index -> instance id ; pinmap: chip pin number -> outer pin key
            ids = []
            for i, p in enumerate(circ['parts']):
                ids.append(len(self.inst)); self.inst.append(p)
            pinno = 0
            for i, p in enumerate(circ['parts']):
                if p[0] == PIN:
                    if pinmap is not None and pinno in pinmap: join((ids[i], 0), pinmap[pinno])
                    pinno += 1
            for a, ap, b, bp in circ['wires']: join((ids[a], ap), (ids[b], bp))
            for i, p in enumerate(circ['parts']):
                if p[0] == SUB:
                    sub = lib[p[6]]
                    expand(sub, {n: (ids[i], n) for n in range(40)})
            return ids
        self.topids = expand(omni, None)
        self.bin = open(binfile, 'rb').read()
        self.gates = []; self.blocks = []
        for n, p in enumerate(self.inst):
            k = p[0]
            if k in (NAND, AND, OR, NOR, XOR, NOT): self.gates.append(dict(k=k, n=n, out=0))
            elif k == DFF: self.gates.append(dict(k=k, n=n, out=0, last=0))
            elif k == CLK: self.gates.append(dict(k=k, n=n, out=0, half=0.5/p[4]))
            elif k == KEY: self.gates.append(dict(k=k, n=n, out=0, code=p[7]))
            elif k in (REG8, CNT8, ADD8, ROM32, SCREEN, HEXD):
                b = dict(k=k, n=n, state=0, last=0, mem=bytearray(32768 if k != SCREEN else 4096))
                if k == ROM32: b['mem'][:len(self.bin)] = self.bin
                self.blocks.append(b)
        self.keys = {}
        self.t = 0.0
        self.clk = [g for g in self.gates if g['k'] == CLK]
        for c in self.clk: c['acc'] = 0.0
        self.settle()
    def net(self, n, pin): return self.find((n, pin))
    def rd(self, n, pin):
        # net level: whichever driver pin is high. drivers: gate outputs / block outputs, stored in self.level by net root
        return self.level.get(self.find((n, pin)), 0)
    def bus(self, b, frm, cnt):
        return sum(self.rd(b['n'], frm + i) << i for i in range(cnt))
    def outputs(self):
        lv = {}
        def drive(n, pin, v):
            r = self.find((n, pin)); lv[r] = lv.get(r, 0) | v
        for g in self.gates: drive(g['n'], 2 if g['k'] not in (NOT, CLK, KEY) else (1 if g['k'] == NOT else 0), g['out'])
        for b in self.blocks:
            k = b['k']
            if k == REG8 or k == CNT8:
                base = 10 if k == REG8 else 11
                for i in range(8): drive(b['n'], base + i, (b['state'] >> i) & 1)
            elif k == ADD8:
                s = self.bus(b, 0, 8) + self.bus(b, 8, 8) + self.rd(b['n'], 16)
                for i in range(8): drive(b['n'], 17 + i, (s >> i) & 1)
                drive(b['n'], 25, (s >> 8) & 1)
            elif k == ROM32:
                v = b['mem'][self.bus(b, 0, 15)]
                for i in range(8): drive(b['n'], 15 + i, (v >> i) & 1)
        return lv
    def comb(self):
        # iterate to a fixed point (levels from previous iteration feed gates)
        for _ in range(200):
            self.level = self.level if hasattr(self, 'level') else {}
            for g in self.gates:
                if g['k'] == KEY: g['out'] = 1 if self.keys.get(g['code']) else 0
            lv = self.outputs()
            for g in self.gates:
                k = g['k']
                if k in (CLK, KEY, DFF): continue
                a = lv.get(self.find((g['n'], 0)), 0) if False else self.level.get(self.find((g['n'], 0)), 0)
                b = self.level.get(self.find((g['n'], 1)), 0)
                y = {NAND: 1-(a&b), AND: a&b, OR: a|b, NOR: 1-(a|b), XOR: a^b, NOT: 1-a}[k]
                g['out'] = y
            lv2 = self.outputs()
            if lv2 == self.level and lv == lv2: break
            self.level = lv2
        self.level = self.outputs()
    def edges(self):
        any_ = False
        for g in self.gates:
            if g['k'] == DFF:
                c = self.rd(g['n'], 1); g['next'] = g['out']
                if c == 1 and g['last'] == 0: g['next'] = self.rd(g['n'], 0)
                g['last'] = c
        for b in self.blocks:
            k = b['k']; b['next'] = b['state']
            cp = {REG8: 8, CNT8: 8, SCREEN: 14}.get(k)
            if cp is None: continue
            c = self.rd(b['n'], cp)
            if c == 1 and b['last'] == 0:
                if k == REG8 and self.rd(b['n'], 9) == 0: b['next'] = self.bus(b, 0, 8)
                if k == CNT8:
                    b['next'] = (b['state'] + 1) & 255
                    if self.rd(b['n'], 9): b['next'] = self.bus(b, 0, 8)
                    if self.rd(b['n'], 10): b['next'] = 0
                if k == SCREEN: b['mem'][self.bus(b, 6, 6)*64 + self.bus(b, 0, 6)] = self.bus(b, 12, 2); self.writes = getattr(self, 'writes', 0) + 1
            b['last'] = c
        for b in self.blocks:
            if b['next'] != b['state']: b['state'] = b['next']; any_ = True
        for g in self.gates:
            if g['k'] == DFF and g['next'] != g['out']: g['out'] = g['next']; any_ = True
        return any_
    def settle(self):
        self.level = {}
        self.comb()
        n = 0
        while n < 8 and self.edges(): self.comb(); n += 1
    def run(self, seconds, dt=0.0005):
        for _ in range(int(seconds/dt)): self.step(dt)
    def step(self, dt):
        for c in self.clk: c['acc'] += dt
        more = True
        while more:
            more = False
            for c in self.clk:
                if c['acc'] >= c['half']:
                    c['acc'] -= c['half']; c['out'] = 1 - c['out']; more = True
            if more: self.settle()
    def screen(self):
        return [b for b in self.blocks if b['k'] == SCREEN][0]['mem']
    def reg(self, which):   # X/Y hex displays in chip order
        h = [b for b in self.blocks if b['k'] == HEXD]
        return self.bus(h[which], 0, 8)
    def dots(self):
        m = self.screen(); return [(i % 64, i // 64, m[i]) for i in range(4096) if m[i]]
