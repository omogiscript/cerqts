import sys, json, random; sys.path.insert(0, '/home/claude/build')
from sim import Sim, ROOT
random.seed(7)
s = Sim(json.load(open(ROOT + '/examples/console.omni')), ROOT + '/examples/console.bin')
s.run(0.1)
bad = 0; zero_during = 0; samples = 0
for trial in range(40):
    keys = {}
    for _ in range(random.randint(1, 4)):
        keys[random.choice((262, 263, 264, 265))] = 1
    s.keys = keys
    for _ in range(random.randint(30, 900)):
        s.step(0.001); samples += 1
        if not s.dots(): zero_during += 1
    s.keys = {}
    s.run(0.2, 0.001)
    d = s.dots(); X, Y = s.reg(0) % 64, s.reg(1) % 64
    ok = d == [(X, Y, 3)]
    bad += not ok
    if not ok: print('trial', trial, 'MISMATCH regs', (X, Y), 'dots', d)
print('trials 40, bad', bad, '| samples with no dot while running:', zero_during, 'of', samples)
