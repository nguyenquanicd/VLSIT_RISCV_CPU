"""Measure the per-gate delay, the flip-flop overhead and the logic depth of the reported paths of a DC run.

Usage: python gate_depth.py [run]      (default tp2; reads synth_timing_reg2reg.rpt and synth_timing_violate.rpt)
For every full path: clock-to-Q of the launch flip-flop, number of combinational cells (one per output pin "/O",
"/CO", "/S", "/ZN"... after the launch flip-flop), their summed delay, the setup time and the clock uncertainty. Prints
the averages and the logic depth that fits a given clock period. Exit code 0.
"""
import os
import re
import statistics as st
import sys
import zipfile
sys.path.insert(0, '.')
import asic_lib as A

run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
NUM = re.compile(r'(-?\d+\.\d+)')


def paths(name):
    t = z.read([x for x in z.namelist() if x.endswith(name)][0]).decode(errors='replace').splitlines()
    cur = None
    for l in t:
        s = l.strip()
        if s.startswith('Startpoint:'):
            cur = {'pins': [], 'stage': 'launch'}
        elif cur is None:
            continue
        elif s.startswith('data arrival time'):
            cur['arrival'] = float(NUM.findall(s)[-1]); cur['stage'] = 'capture'
        elif s.startswith('clock period') or (s.startswith('clock clk_cluster (rise edge)') and cur['stage'] == 'capture'):
            cur['period'] = float(NUM.findall(s)[-2]) if len(NUM.findall(s)) >= 2 else float(NUM.findall(s)[-1])
        elif s.startswith('clock uncertainty'):
            cur['unc'] = float(NUM.findall(s)[-2])
        elif s.startswith('library setup time'):
            cur['setup'] = float(NUM.findall(s)[-2])
        elif s.startswith('slack'):
            cur['slack'] = float(NUM.findall(s)[-1])
            yield cur
            cur = None
        elif cur['stage'] == 'launch' and '(' in s and ')' in s:
            m = re.match(r'(\S+)\s+\((\S+)\)\s+(.*)', s)
            if m:
                nums = NUM.findall(m.group(3))
                if len(nums) >= 2:
                    cur['pins'].append((m.group(1), m.group(2), float(nums[-2])))


rows = []
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt'):
    for p in paths(rep):
        pins = p['pins']
        if len(pins) < 3 or 'setup' not in p:
            continue
        k = next((i for i, x in enumerate(pins) if re.search(r'/(Q|QN)$', x[0])), None)
        if k is None:
            continue
        ff = pins[k]                        # launch flip-flop output pin: increment = clock-to-Q
        comb = [x for x in pins[k + 1:] if not x[1].startswith('net')]
        outs = [x for x in comb if re.search(r'/(O|CO|S|ZN|Z|Y|Q|QN)$', x[0])]
        if not outs:
            continue
        cell_delay = sum(x[2] for x in comb)          # input pin and output pin increments (wire + cell)
        rows.append((ff[2], len(outs), cell_delay, p['setup'], p.get('unc', 0.0), p['arrival'], p['slack'], p.get('period')))
print(run, 'paths', len(rows))
ckq = [r[0] for r in rows]
n = [r[1] for r in rows]
per = [r[2] / r[1] for r in rows]
setup = [r[3] for r in rows]
unc = [r[4] for r in rows]
print('clock-to-Q      mean %.3f  median %.3f ns' % (st.mean(ckq), st.median(ckq)))
print('setup           mean %.3f  median %.3f ns' % (st.mean(setup), st.median(setup)))
print('uncertainty     %s' % sorted(set(round(u, 3) for u in unc)))
print('period seen     %s' % sorted(set(r[7] for r in rows if r[7]))[:5])
print('cells per path  mean %.1f  median %.0f  min %d  max %d' % (st.mean(n), st.median(n), min(n), max(n)))
print('delay per cell  mean %.4f  median %.4f ns (cell + wire, launch FF excluded)' % (st.mean(per), st.median(per)))
q = sorted(per)
print('delay per cell  p10 %.4f  p90 %.4f ns' % (q[len(q) // 10], q[9 * len(q) // 10]))
