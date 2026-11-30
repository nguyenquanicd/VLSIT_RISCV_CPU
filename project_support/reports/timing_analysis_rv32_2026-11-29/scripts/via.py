import sys,os,zipfile,re,collections
sys.path.insert(0,os.getcwd())
import asic_lib as A
z=zipfile.ZipFile(os.path.join(A.BASE,A.RUNS['tp2']))
best={}
for rep in ('synth_timing_reg2reg.rpt','synth_timing_violate.rpt'):
    for p in A.iter_paths(z,rep):
        e=p['end']
        if e not in best or p['slack']<best[e]['slack']: best[e]=p
keys={'flush_unissued':r'flush_unissued','resolved_branch':r'resolved_branch','wbdata->fwd':r'wbdata_i.*\n?|i_issue_read_operands/fwd_i','alu_result':r'alu_wrapper_i/result_o|alu_result\['}
cnt=collections.Counter(); ends=collections.defaultdict(collections.Counter)
for e,p in best.items():
    t=' '.join(c[0] for c in p['cells'])
    tags=[k for k,r in keys.items() if re.search(r,t)]
    if 'resolved_branch' in tags:
        g=re.sub(r'\d+','#',e.split('u_dont_touch_cva6/')[-1])[:70]
        ends['resolved_branch'][g]+=1
    if 'wbdata->fwd' in tags and 'alu_result' in tags:
        ends['alu->fwd'][re.sub(r'\d+','#',e.split('u_dont_touch_cva6/')[-1])[:70]]+=1
    for k in tags: cnt[k]+=1
print(len(best), dict(cnt))
for k,v in ends.items():
    print('##',k, sum(v.values()))
    for g,n in v.most_common(10): print('   ',n,g)
