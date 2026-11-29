import zipfile, os, sys, re, json, collections, statistics
sys.path.insert(0,'.')
import asic_lib as A
def short(name):
    n=re.sub(r'gen_tile_\d__','',name)
    n=n.replace('u_vlsit_riscv_cluster_core/','').replace('u_vlsit_riscv_cpu_tile_array_','')
    n=re.sub(r'_?u_dont_touch_cva\d*_?','/',n)
    n=re.sub(r'\[\d+\]','',n); n=re.sub(r'_\d+_?(?=/|$| )','_#',n); n=re.sub(r'(?<=_)\d+(?=_|/)','#',n)
    parts=n.split('/')
    # drop pin
    if parts[-1] in ('D','E','CK','Q','RB') or parts[-1].startswith(('D','Q')) and len(parts[-1])<=2: parts=parts[:-1]
    return '/'.join(parts[-3:])[-78:]
out={}
for run,zn in A.RUNS.items():
    z=zipfile.ZipFile(os.path.join(A.BASE,zn)); r={}
    for suffix,key in (('synth_timing_reg2reg.rpt','reg2reg'),('synth_timing_in2reg.rpt','in2reg')):
        pairs=collections.defaultdict(lambda:{'n':0,'worst':9,'lv':[]})
        for p in A.iter_paths(z,suffix):
            s=short(p['start']); e=short(p['end'])
            k=f'{s}  ->  {e}'
            d=pairs[k]; d['n']+=1; d['worst']=min(d['worst'],p['slack']); d['lv'].append(A.path_stats(p)[0])
        top=sorted(pairs.items(),key=lambda kv:-kv[1]['n'])[:10]
        r[key]=[(k,v['n'],round(v['worst'],3),int(statistics.median(v['lv']))) for k,v in top]
    out[run]=r
json.dump(out,open('../data/asic_regpairs.json','w'),indent=1)
for run in ('tp0','tp1','tp2'):
    for key in ('reg2reg','in2reg'):
        print('=====',run,key)
        for k,n,w,lv in out[run][key][:7]: print(f'  {n:4d} worst {w:6.3f} lv~{lv:2d}  {k}')
