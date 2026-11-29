import zipfile, os, sys, json, collections, statistics
sys.path.insert(0,'.')
import asic_lib as A
out={}
for run,zn in A.RUNS.items():
    z=zipfile.ZipFile(os.path.join(A.BASE,zn))
    r={}
    # 1) endpoint distribution (worst 10000 endpoints)
    ep=A.parse_endpoints(z)
    byblk=collections.Counter(); byblk_ws={}
    celltype=collections.Counter(); bytile=collections.Counter()
    for name,cell,arr,req,sl in ep:
        t,b=A.classify(name)
        byblk[b]+=1; byblk_ws[b]=min(byblk_ws.get(b,9),sl); bytile[t]+=1
        celltype['ICG latch' if cell.startswith('GCK') else 'flop' if cell.startswith('DFF') or cell.startswith('SDF') else 'other:'+cell[:6]]+=1
    r['ep_block']={b:(c,byblk_ws[b]) for b,c in byblk.most_common()}
    r['ep_tile']=dict(bytile); r['ep_celltype']=dict(celltype)
    r['ep_slack_range']=(ep[0][4],ep[-1][4])
    # 2) full paths per group
    for suffix,key in (('synth_timing_reg2reg.rpt','reg2reg'),('synth_timing_in2reg.rpt','in2reg'),('synth_timing_reg2out.rpt','reg2out'),('synth_timing_in2out.rpt','in2out'),('synth_timing_violate.rpt','violate')):
        pairs=collections.Counter(); lv=[]; bi=[]; sl=[]; n=0; ends=collections.Counter(); starts=collections.Counter()
        for p in A.iter_paths(z,suffix):
            n+=1; sl.append(p['slack'])
            s=A.classify(p['start'])[1]; e=A.classify(p['end'])[1]
            if p['start'].split('/')[0].startswith(('i_','u_vlsit_riscv_cluster_core/i_')) and '/' not in p['start']: s='PORT '+p['start'].split('[')[0]
            pairs[(s,e)]+=1; starts[s]+=1; ends[e]+=1
            nlev,nb,cd=A.path_stats(p); lv.append(nlev); bi.append(nb/nlev if nlev else 0)
        r[key]={'n':n,'worst':min(sl) if sl else None,'median':statistics.median(sl) if sl else None,
                'levels_med':statistics.median(lv) if lv else None,'levels_max':max(lv) if lv else None,
                'bufinv_share':round(statistics.mean(bi),3) if bi else None,
                'top_pairs':[(f'{a} -> {b}',c) for (a,b),c in pairs.most_common(12)],
                'starts':starts.most_common(6),'ends':ends.most_common(6)}
    out[run]=r
    print('done',run,flush=True)
json.dump(out,open('../data/asic_dist.json','w'),indent=1)
