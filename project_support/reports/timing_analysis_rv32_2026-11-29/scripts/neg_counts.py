"""Count negative-slack paths per report group (so statements like 'all 2,000 paths violate' are exact)."""
import zipfile, os, sys
sys.path.insert(0, '.')
import asic_lib as A

for run in ('tp0', 'tp1', 'tp2'):
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    for suffix in ('synth_timing_reg2reg.rpt', 'synth_timing_in2reg.rpt', 'synth_timing_reg2out.rpt', 'synth_timing_in2out.rpt'):
        n = neg = 0
        w = 9.0
        for p in A.iter_paths(z, suffix):
            n += 1
            neg += 1 if p['slack'] < 0 else 0
            w = min(w, p['slack'])
        print('%s %-26s paths %5d  negative %5d  worst %.3f' % (run, suffix.split('.')[0], n, neg, w))
