import sys,re,glob,collections
f=glob.glob(sys.argv[1]+'/*/reports/all_violations.tsv')[0]
def base(p):
    p=re.sub(r'u_vlsit_riscv_cluster_core/u_vlsit_riscv_cpu_tile_array_gen_tile_\d+__gen_active_tile_u_vlsit_riscv_cpu_tile_u_dont_touch_cva6/','T/',p)
    p=re.sub(r'u_vlsit_riscv_cluster_core/','C/',p)
    p=re.sub(r'/(CK|D|E|SE|SI|RB|SB|latch/E|CKN)$','',p)
    p=re.sub(r'_\d+_','_*_',p); p=re.sub(r'\d+','#',p)
    return p
E=collections.Counter(); Ew=collections.defaultdict(float); S=collections.Counter()
for l in open(f):
    s,a,b=l.rstrip('\n').split('\t')[:3]; s=float(s)
    k=base(b); E[k]+=1; Ew[k]=min(Ew[k],s); S[base(a)]+=1
print('== endpoint families'); 
for k,v in E.most_common(45): print(v,round(Ew[k]*1000),k[-150:])
print('== startpoint families')
for k,v in S.most_common(25): print(v,k[-150:])
