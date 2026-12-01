import sys,re,glob,collections,statistics as st
fn=sys.argv[1]
paths=[];cur=None
pin=re.compile(r'^\s+(\S+)/(\S+) \((\S+)\)\s+(.*)$')
for line in open(fn,errors='ignore'):
    if line.startswith('  Startpoint:'):
        cur={'start':line.split()[1],'cells':[],'ckq':None};paths.append(cur);continue
    if cur is None: continue
    if line.startswith('  Endpoint:'): cur['end']=line.split()[1]
    elif 'library setup time' in line or 'clock gating setup time' in line:
        cur['setup']=float(line.split()[-2])
    elif line.strip().startswith('slack'):
        cur['slack']=float(line.split()[-1]); cur=None
    else:
        m=pin.match(line)
        if m and m.group(3) not in ('net',) and not m.group(3).startswith(('cva6','load_store','ex_stage')) :
            nums=m.group(4).split()
            try: incr=float(nums[-3]) if nums[-1] in 'rf' else None
            except: incr=None
            if incr is None: continue
            p=m.group(2)
            if p in ('Q','QN','O','ON','S','CO','Z','ZN','Y','QB') or re.match(r'^(O|S|CO|Q)\w*$',p):
                if cur['ckq'] is None and re.match(r'^(DFF|SDF|DFQ|LAT|EDF)',m.group(3)): cur['ckq']=incr
                else: cur['cells'].append((m.group(3),incr))
paths=[p for p in paths if 'slack' in p]
print('paths',len(paths))
n=[len(p['cells']) for p in paths]; d=[x[1] for p in paths for x in p['cells']]
ckq=[p['ckq'] for p in paths if p['ckq']]
print('cells/path median',st.median(n),'min',min(n),'max',max(n))
print('avg cell delay ps',round(1000*st.mean(d),1),'median',round(1000*st.median(d),1))
print('clk-to-Q ps',round(1000*st.mean(ckq),1),'setup ps',round(1000*st.mean([p.get('setup',0) for p in paths]),1))
ty=collections.Counter(); tyd=collections.defaultdict(float)
for p in paths:
    for c,x in p['cells']:
        t=re.sub(r'X\d+\w*$','',c); ty[t]+=1; tyd[t]+=x
print('top cell types:',[(t,v,round(1000*tyd[t]/v,1)) for t,v in ty.most_common(18)])
clk=sum(v for t,v in ty.items() if t.startswith('CLK')); dly=sum(v for t,v in ty.items() if t.startswith(('DLY','DEL')))
print('CLK* cells on paths',clk,'delay cells',dly,'of',sum(ty.values()))
def sh(p):
    p=re.sub(r'u_vlsit_riscv_cluster_core/u_vlsit_riscv_cpu_tile_array_gen_tile_\d+__gen_active_tile_u_vlsit_riscv_cpu_tile_u_dont_touch_cva6/','T/',p)
    p=re.sub(r'u_vlsit_riscv_cluster_core/u_vlsit_riscv_cpu_tile_array_u_vlsit_riscv_coh_tile_array_u_vlsit_riscv_coh_fabric/','FAB/',p)
    return re.sub(r'\d+','#',p)[-90:]
seen=collections.Counter()
for p in paths:
    k=(sh(p['start']),sh(p['end']))
    seen[k]+=1
    if seen[k]==1: print(p['slack'],len(p['cells']),k)
