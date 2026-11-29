import re, os, sys, json, statistics as _st, collections
class statistics:
    @staticmethod
    def median(it):
        l=list(it)
        return _st.median(l) if l else None
sys.path.insert(0,'.')
import asic_lib as A
ROOT='fpga/vlsit_multicore_riscv_cluster_v2/reports'
def norm(n):
    n=re.sub(r'gen_tile\[(\d)\]\.',r'gen_tile_\1__',n); n=n.replace('.','_'); return n
def short(n):
    n=norm(n); n=re.sub(r'gen_tile_\d__','',n)
    n=n.replace('u_vlsit_riscv_cluster_core/','').replace('u_vlsit_riscv_cpu_tile_array/','')
    n=re.sub(r'_?u_dont_touch_cva6/?','/',n); n=re.sub(r'\[\d+\]','',n); n=re.sub(r'\d+','#',n)
    return '/'.join(n.split('/')[-3:])[-70:]
def parse(path):
    t=open(path,encoding='utf-8',errors='replace').read()
    i=t.find('Max Delay Paths'); j=t.find('Min Delay Paths')
    sec=t[i:j if j>0 else None]
    paths=[]
    for blk in re.split(r'\n(?=Slack \()',sec):
        m=re.match(r'Slack \((\w+)\)\s*:\s*([-\d.]+)ns',blk)
        if not m: continue
        d={'slack':float(m.group(2))}
        for key,pat in (('src',r'Source:\s+(\S+)'),('dst',r'Destination:\s+(\S+)'),('req',r'Requirement:\s+([\d.]+)ns'),
                        ('delay',r'Data Path Delay:\s+([\d.]+)ns'),('logic',r'\(logic ([\d.]+)ns \(([\d.]+)%\)\s+route ([\d.]+)ns \(([\d.]+)%\)'),
                        ('levels',r'Logic Levels:\s+(\d+)'),('skew',r'Clock Path Skew:\s+([-\d.]+)ns'),
                        ('cnd_s',r'Clock Net Delay \(Source\):\s+([\d.]+)ns'),('cnd_d',r'Clock Net Delay \(Destination\):\s+([\d.]+)ns'),
                        ('unc',r'Clock Uncertainty:\s+([\d.]+)ns')):
            mm=re.search(pat,blk)
            if mm: d[key]=mm.groups() if len(mm.groups())>1 else mm.group(1)
        if 'logic' in d: d['logic_pct']=float(d['logic'][1]); d['route_pct']=float(d['logic'][3])
        d['levels']=int(d['levels']) if 'levels' in d else None
        paths.append(d)
    return paths
out={}
for run in ('2h_tile_cuts_100mhz','2h_tile_cuts_200mhz','2h_boundary_100mhz','2h_boundary_200mhz'):
    for st in ('post_synth','post_route'):
        ps=parse(f'{ROOT}/{run}/{st}_timing_summary.rpt')
        pairs=collections.Counter(); starts=collections.Counter()
        for p in ps:
            s=A.classify(norm(p['src']))[1]; e=A.classify(norm(p['dst']))[1]
            if p['src'].startswith('i_') or '/' not in p['src']: s='PORT '+p['src'].split('[')[0]
            pairs[(s,e)]+=1; starts[s]+=1
        out[f'{run}/{st}']={'n':len(ps),'worst':ps[0]['slack'] if ps else None,'last':ps[-1]['slack'] if ps else None,
            'levels':(min(p['levels'] for p in ps if p['levels']),statistics.median(p['levels'] for p in ps if p['levels']),max(p['levels'] for p in ps if p['levels'])) if ps else None,
            'route_pct_med':statistics.median(p['route_pct'] for p in ps if 'route_pct' in p) if ps else None,
            'delay_med':statistics.median(float(p['delay']) for p in ps if 'delay' in p) if ps else None,
            'skew_med':statistics.median(float(p['skew']) for p in ps if 'skew' in p) if ps else None,
            'cnd_med':statistics.median(float(p['cnd_s']) for p in ps if 'cnd_s' in p) if ps else None,
            'pairs':[(f'{a} -> {b}',c) for (a,b),c in pairs.most_common(6)],
            'detail':[(p['slack'],short(p['src']),short(p['dst']),p.get('levels'),p.get('route_pct')) for p in ps[:3]]}
json.dump(out,open('fpga_dist.json','w'),indent=1)
for k,v in out.items():
    print('==',k,'n',v['n'],'worst',v['worst'],'| levels min/med/max',v['levels'],'| route%',v['route_pct_med'],'| delay',v['delay_med'],'| skew',v['skew_med'],'| clkNetDelay',v['cnd_med'])
    for a,c in v['pairs'][:4]: print(f'     {c:2d} {a}')
