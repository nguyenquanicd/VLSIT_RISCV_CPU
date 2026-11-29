# S9 (optional, default off): keep the sharer directory and the CVA6 performance counters out of the automatic
# clock gating of `compile_ultra -gate_clock`.
#
# Status: UNTESTED. Design Compiler is not installed in this environment, so the commands below were not run.
# Effect to expect (timing report 5.3, S9): only the clock-gate endpoints of these registers disappear. The deep
# enable logic does not shorten; it becomes a multiplexer in front of the flip-flops, so a violation moves instead of
# being removed. The dynamic power of the directory rises. Use it only after the lookup stage (PIPE_SAFE and above)
# has shortened the enable cone, and compare the power report.
#
# Usage: in the synthesis script, before compile_ultra:
#   if {[info exists ::env(SYN_EXCLUDE_DIR_GATING)] && $::env(SYN_EXCLUDE_DIR_GATING) == 1} {
#     source verification/pipe_profile/dc/s9_exclude_directory_clock_gating.tcl
#   }
set dir_regs  [get_cells -hierarchical -filter "is_sequential==true" *sharer_directory*]
set perf_regs [get_cells -hierarchical -filter "is_sequential==true" *perf_counters_i*]
if {[sizeof_collection $dir_regs] > 0} {
  set_clock_gating_registers -exclude_instances $dir_regs
}
if {[sizeof_collection $perf_regs] > 0} {
  set_clock_gating_registers -exclude_instances $perf_regs
}
