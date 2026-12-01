"""Count the library cells of the synthesized netlist of a DC run by function, drive strength and threshold voltage.

Usage: python cell_usage.py [run ...]     (default tp0 tp1 tp2)
Reads outputs/*.function.sv (netlist written by DC) and reports/*qor_reference.rpt (unit areas). The netlist is
uniquified, so the sum over all module bodies is the leaf-cell count of the design; the script prints that sum next to
the leaf count of the QoR report as a check. Cell names of the M31 HSSC1200 library are <FUNCTION>X<DRIVE><VT><TRACK>,
for example NAND2X1AL12 = NAND2, drive X1, suffix AL12. Writes ../data/cell_usage_<run>.json. Exit code 0.
"""
import collections
import io
import json
import os
import re
import sys
import zipfile
sys.path.insert(0, '.')
import asic_lib as A

CELL = re.compile(r'^\s*([A-Z][A-Z0-9_]*?X\d+[A-Z]*AL12)\s+\\?\S+\s*\(')
NAME = re.compile(r'^([A-Z][A-Z0-9_]*?)X(\d+)([A-Z]*)AL12$')

FUNC = [  # (class, regex on the function part)
    ('flip-flop', r'^(S?DFF|DFF|SDFF|EDFF|SEDFF|DFQ|DFR|DFS|DRQ|SDR)'),
    ('latch', r'^(LAT|DLAT|TLAT|LH|LN|DLH|DLL)'),
    ('clock gating (ICG)', r'^(GCK|ICG|CLKGATE|PREICG)'),
    ('delay cell', r'^(DEL|DLY)'),
    ('buffer', r'^BUF'),
    ('inverter', r'^INV'),
    ('full/half adder', r'^(ADDF|ADDH|FA|HA|ADD|CMPR)'),
    ('XOR/XNOR', r'^(XOR|XNOR|XOR2|XNR)'),
    ('multiplexer', r'^(MUX|MXI|MX)'),
    ('AND-OR / OR-AND complex', r'^(AO|OA|AOI|OAI)'),
    ('NAND/NOR', r'^(NAND|NOR)'),
    ('AND/OR', r'^(AND|OR)'),
    ('tie', r'^TIE'),
]
FUNC_C = [(n, re.compile(r)) for n, r in FUNC]


def fclass(func):
    func = func[3:] if func.startswith('CLK') else func     # CLK* cells are classed by their logic function
    for n, r in FUNC_C:
        if r.search(func):
            return n
    return 'other'


def unit_areas(z):
    f = [x for x in z.namelist() if x.endswith('qor_reference.rpt')][0]
    ua = {}
    for l in z.read(f).decode(errors='replace').splitlines():
        p = l.split()
        if len(p) >= 5 and p[0].endswith('AL12'):
            try:
                ua[p[0]] = float(p[2])
            except ValueError:
                pass
    return ua


def qor_leaf(z):
    f = [x for x in z.namelist() if x.endswith('function.qor.rpt')][0]
    m = re.search(r'Leaf Cell Count:\s+(\d+)', z.read(f).decode(errors='replace'))
    return int(m.group(1)) if m else None


def main():
    for run in (sys.argv[1:] or ['tp0', 'tp1', 'tp2']):
        z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
        nl = [x for x in z.namelist() if x.endswith('.function.sv') and '/outputs/' in x][0]
        cnt = collections.Counter()
        with z.open(nl) as fh:
            for raw in io.TextIOWrapper(fh, encoding='utf-8', errors='replace'):
                m = CELL.match(raw)
                if m:
                    cnt[m.group(1)] += 1
        ua = unit_areas(z)
        total = sum(cnt.values())
        by_class = collections.Counter()
        by_class_area = collections.Counter()
        by_drive = collections.Counter()
        by_vt = collections.Counter()
        clk_family = collections.Counter()
        for cell, n in cnt.items():
            mm = NAME.match(cell)
            func, drive, vt = (mm.group(1), mm.group(2), mm.group(3)) if mm else (cell, '?', '?')
            c = fclass(func)
            by_class[c] += n
            by_class_area[c] += n * ua.get(cell, 0.0)
            by_drive['X' + drive] += n
            by_vt[(vt or '-') + 'L12'] += n
            if cell.startswith('CLK'):
                clk_family[cell] += n
        out = {'run': run, 'netlist_cells': total, 'qor_leaf_cells': qor_leaf(z), 'distinct_cells': len(cnt),
               'by_class': by_class.most_common(), 'by_class_area': {k: round(v, 1) for k, v in by_class_area.items()},
               'by_drive': by_drive.most_common(), 'clk_family': clk_family.most_common(), 'by_suffix': by_vt.most_common(), 'cells': cnt.most_common()}
        json.dump(out, open(f'../data/cell_usage_{run}.json', 'w'), indent=1)
        print(f'{run}: netlist cells {total}, QoR leaf cells {out["qor_leaf_cells"]}, distinct {len(cnt)}')
        for k, v in by_class.most_common():
            print(f'   {k:26s} {v:8d} {100.0 * v / total:5.1f}%  area {by_class_area[k]:12.0f}')
        print('   drive:', ', '.join(f'{k} {100.0 * v / total:.1f}%' for k, v in sorted(by_drive.items(), key=lambda kv: -kv[1])[:10]))
        print('   suffix:', by_vt.most_common())
        print('   CLK* cells:', sum(clk_family.values()), clk_family.most_common(8))


if __name__ == '__main__':
    main()
