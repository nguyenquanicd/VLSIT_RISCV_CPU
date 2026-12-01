import sys,re,glob,collections
f=glob.glob(sys.argv[1]+'/*/reports/all_violations.tsv')[0]
R=[('PMP precompute (napot cache)',r'pmp_napot_cache',None),
   ('TLB fill from PMP (pmpaddr -> TLB)',r'tlb_(content|tags)',r'pmpaddr_q'),
   ('LSU addr -> DTLB/ITLB, bypass, load pipe',r'(tlb_|lsu_bypass|i_pipe_reg_load|load_unit|ldbuf|misaligned|vaddr_to_be_flushed|cmo_fault)',None),
   ('Sharer directory / fabric',r'(sharer_directory|coh_fabric|coh_bank_arb|probe_scheduler)',None),
   ('Tile coherence adapter, line locks',r'tile_coh_adapter',None),
   ('HPDcache',r'(i_dcache|hpdcache)',None),
   ('LLC and AXI routing',r'(axi_llc|axi_route|axi_mem_mux|axi_demux)',None),
   ('FPU div/sqrt',r'vfdsu',None),('FPU FMA/cast',r'fpnew|fpu_gen',None),
   ('Multiplier/divider',r'i_mult',None),('AES result',r'aes_result',None),
   ('instret / perf counters',r'(instret|cycle_q|perf|mhpm)',None),
   ('Scoreboard',r'i_scoreboard',None),('Frontend / I-cache / BTB / npc',r'(i_frontend|icache)',None),
   ('Issue / ID',r'(issue_stage|id_stage)',None),('CSR regfile other',r'csr_regfile',None),
   ('Cluster CSR / other',r'.',None)]
C=collections.Counter();W={};T=collections.Counter();icg=collections.Counter()
for l in open(f):
    s,a,b=l.rstrip('\n').split('\t')[:3]; s=float(s)
    for name,ep,sp in R:
        if re.search(ep,b) and (sp is None or re.search(sp,a)):
            C[name]+=1;W[name]=min(W.get(name,0),s);T[name]+=s
            if b.endswith('latch/E'): icg[name]+=1
            break
for name,_,_ in R: print(f"{C[name]:5d} {round(W.get(name,0)*1000):4d}ps TNS {T[name]:8.2f} ICG {icg[name]:4d}  {name}")
