#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6, 2026-12-26). Proves the arbiter properties on three versions of hpdcache_fxarb.sv.
# Versions: original (third-party, before BUG-001b), bug001b (commit b3d0539), present (working tree).
# usage: python run_formal.py <work folder>   -> results.json next to this file
import json, os, re, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[5]; W = Path(sys.argv[1]); W.mkdir(parents=True, exist_ok=True)
T = Path(os.environ.get('VLSIT_OSS', 'C:/Tools/oss-cad-suite')); F = 'rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv'
TP = 'rtl/common/third_party/hpdcache_cva6_pinned/rtl/src/common/'
env = dict(os.environ); env['PATH'] = os.pathsep.join([str(T / 'bin'), str(T / 'lib')] + [x for x in env['PATH'].split(os.pathsep) if 'msys64' not in x.lower()])
src = {'original': (R / TP / 'hpdcache_fxarb.sv').read_bytes(), 'bug001b': subprocess.run(['git', '-C', str(R), 'show', 'b3d0539:' + F], capture_output=True, check=True).stdout, 'present': (R / F).read_bytes()}
out = {}
for N in (5, 2, 3):
    for v, s in src.items():
        for p in ('P_NO_PHANTOM', 'P_NO_STALL', 'P_ONEHOT', 'P_STABLE', 'C_WITHDRAW'):
            d = W / f'{v}_{p}_{N}'; d.mkdir(exist_ok=True); (d / 'fxarb.sv').write_bytes(s)
            sby = f'[options]\nmode {"cover" if p[0] == "C" else "prove"}\ndepth 12\n[engines]\n{"smtbmc" if p[0] == "C" else "abc pdr"}\n[script]\nread_verilog -sv -formal -DHPDCACHE_ASSERT_OFF -D{p} enc.sv fxarb.sv fv_fxarb.sv\nchparam -set N {N} fv_fxarb\nprep -top fv_fxarb\n[files]\nenc.sv {(R / TP / "hpdcache_prio_1hot_encoder.sv").as_posix()}\nfxarb.sv {(d / "fxarb.sv").as_posix()}\nfv_fxarb.sv {(H / "fv_fxarb.sv").as_posix()}\n'
            (d / 'x.sby').write_text(sby)
            r = subprocess.run([str(T / 'bin/sby.exe'), '-f', 'x.sby'], cwd=d, env=env, capture_output=True, text=True); t = r.stdout + r.stderr
            m = re.search(r'DONE \((\w+)', t); out[f'N={N} {v} {p}'] = m.group(1) if m else 'NO RESULT'
            print(f'N={N} {v:9} {p:13}', out[f'N={N} {v} {p}'] if m else t[-600:], flush=True)
(H / 'results.json').write_text(json.dumps(out, indent=1) + '\n', newline='\n')
