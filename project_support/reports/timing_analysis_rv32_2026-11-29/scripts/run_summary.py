"""Collect the QoR summary of every DC run (timing, cell count, area, design rules) into ../data/run_summary.json.

Usage: python run_summary.py      Exit code 0.
"""
import json
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A

FIELDS = ['Levels of Logic', 'Critical Path Length', 'Critical Path Slack', 'Critical Path Clk Period',
          'Total Negative Slack', 'No. of Violating Paths', 'Worst Hold Violation', 'Total Hold Violation',
          'No. of Hold Violations', 'Leaf Cell Count', 'Buf/Inv Cell Count', 'Combinational Cell Count',
          'Sequential Cell Count', 'Combinational Area', 'Buf/Inv Area', 'Cell Area', 'Nets With Violations',
          'Max Trans Violations', 'Max Cap Violations', 'Max Fanout Violations', 'Overall Compile Wall Clock Time']
out = {}
for run in ('tp0', 'tp1', 'tp2'):
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    t = z.read([x for x in z.namelist() if x.endswith('function.qor.rpt')][0]).decode(errors='replace')
    d = {}
    for f in FIELDS:
        m = re.search(re.escape(f) + r':\s+(-?[\d.]+)', t)
        d[f] = float(m.group(1)) if m else None
    m = re.search(r'Noncombinational Area:\s+(-?[\d.]+)', t)
    d['Noncombinational Area'] = float(m.group(1)) if m else None
    m = re.search(r'Version:\s+(\S+)', t)
    d['version'] = m.group(1) if m else None
    out[run] = d
    print(run, {k: d[k] for k in ('Critical Path Slack', 'Levels of Logic', 'Total Negative Slack', 'No. of Violating Paths',
                                  'Leaf Cell Count', 'Cell Area', 'No. of Hold Violations', 'Max Fanout Violations')})
json.dump(out, open('../data/run_summary.json', 'w'), indent=1)
