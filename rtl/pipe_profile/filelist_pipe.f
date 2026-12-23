// Pipeline-profile build (64-bit cluster): PARA_TIMING_PIPE selects PIPE_NONE/SAFE/PMP/FULL.
// The 20 edited copies under pipe_profile replace the originals; all other sources are the existing ones.
-f ${VLSIT_RISCV_ROOT}/rtl/pipe_profile/filelists/cva6_pipe.Flist
-f ${VLSIT_RISCV_ROOT}/rtl/non_coherence_cluster/filelists/full_integration/filelist_llc_unique.f
-f ${VLSIT_RISCV_ROOT}/rtl/pipe_profile/filelists/filelist_vlsit_cluster_pipe.f
