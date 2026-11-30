import sys,os,zipfile,re
sys.path.insert(0,os.getcwd())
import asic_lib as A
z=zipfile.ZipFile(os.path.join(A.BASE,A.RUNS[sys.argv[3] if len(sys.argv)>3 else 'tp2']))
rx=re.compile(sys.argv[1]); inc=re.compile(sys.argv[2].split('!')[0]); exc=re.compile(sys.argv[2].split('!')[1]) if '!' in sys.argv[2] else None
res=[]
for rep in ('synth_timing_reg2reg.rpt','synth_timing_violate.rpt'):
    for p in A.iter_paths(z,rep):
        t=' '.join(c[0] for c in p['cells'])
        if rx.search(p['end']) and inc.search(t) and not (exc and exc.search(t)): res.append(p)
res.sort(key=lambda p:p['slack'])
print('paths',len(res))
for p in res[:int(sys.argv[4]) if len(sys.argv)>4 else 1]:
    print('slack',p['slack'],'S',p['start'].split('/')[-1][-50:],'E',p['end'].split('/')[-1][-50:])
    k=0; prev=None; t=0.0
    for c in p['cells']:
        nm=c[0]
        if c[1]!='net':
            if re.search(r'/(O|Q|QB|CO|S|ZN)$',nm): k+=1
            continue
        leaf=nm.split('/')[-1]
        if re.match(r'(n|N)\d+$',leaf): continue
        s=re.sub(r'.*u_dont_touch_cva6/','',nm)
        if s!=prev: print('   [%2d] %s'%(k,s[-95:])); prev=s
