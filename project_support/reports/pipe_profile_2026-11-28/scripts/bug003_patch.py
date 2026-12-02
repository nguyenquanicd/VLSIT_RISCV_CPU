"""Prototype of the combined fix (plan C.25 v2): writes patched copies to OUT (default: scratch proto dir).
Usage: python proto_patch.py [OUT_DIR]"""
import io
import sys

R = 'C:/HQuan/102_MyGithub/VLSIT_RISCV_CPU/'
P = (sys.argv[1] if len(sys.argv) > 1 else
     'C:/Users/PC/AppData/Local/Temp/claude/5bf4706331dddb42/50058722-0bf5-4908-b8ac-430db263d4c1/scratchpad/proto/')


def patch(src, dst, pairs):
    t = io.open(R + src, encoding='utf-8', newline='').read()
    crlf = '\r\n' in t
    t = t.replace('\r\n', '\n')
    for a, b in pairs:
        assert t.count(a) == 1, (src, a[:70], t.count(a))
        t = t.replace(a, b)
    io.open(P + dst, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)


# F1 (and the G11D-EQ skip): the data PMP check applies only to an access without an MMU exception
patch('rtl/pipe_profile/common/third_party/cva6/core/pmp/src/pmp_data_if.sv', 'pmp_data_if.sv', [
    ("""    if (lsu_valid_i && !data_allow &&
        !(lsu_exception_i.valid &&
          (lsu_exception_i.cause inside {riscv::LD_ADDR_MISALIGNED, riscv::ST_ADDR_MISALIGNED}))) begin""",
     """    if (lsu_valid_i && !data_allow && !lsu_exception_i.valid) begin"""),
    ("""    end else if ((VlsitG11d != 0) && rst_ni && lsu_valid_i &&
        !(lsu_exception_i.valid && (lsu_exception_i.cause inside {riscv::LD_ADDR_MISALIGNED, riscv::ST_ADDR_MISALIGNED}))) begin""",
     """    end else if ((VlsitG11d != 0) && rst_ni && lsu_valid_i && !lsu_exception_i.valid) begin""")])
# F2: walker PMP access fault of a store/AMO is a store/AMO access fault for every PtLevels
patch('rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv', 'cva6_mmu.sv', [
    ("if (lsu_is_store_q && !CVA6Cfg.RVH && CVA6Cfg.PtLevels == 3) begin", "if (lsu_is_store_q && !CVA6Cfg.RVH) begin")])
# F3: LR is a load for translation permissions, PMP and exception causes
patch('rtl/pipe_profile/common/modified/cva6/core/load_store_unit.sv', 'load_store_unit.sv', [
    ("        .lsu_is_store_i(st_translation_req),\n", "        .lsu_is_store_i(mmu_is_store),\n"),
    ("        pmp_is_store_q <= st_translation_req;\n", "        pmp_is_store_q <= mmu_is_store;\n"),
    ("  logic st_translation_req, cva6_st_translation_req, acc_st_translation_req;\n",
     "  logic st_translation_req, cva6_st_translation_req, acc_st_translation_req;\n"
     "  logic lsu_op_is_lr;  // the LSU request is an LR (a load for permissions and exception causes)\n"
     "  logic mmu_is_store;  // the translation request is a store or an AMO other than LR\n"
     "  assign lsu_op_is_lr = !CVA6Cfg.EnableAccelerator && (lsu_ctrl.fu == STORE) &&\n"
     "                        (lsu_ctrl.operation inside {AMO_LRW, AMO_LRD});\n"
     "  assign mmu_is_store = st_translation_req && !lsu_op_is_lr;\n"),
    ("        STORE: begin\n\n          cva6_misaligned_exception.cause = riscv::ST_ADDR_MISALIGNED;",
     "        STORE: begin\n\n          cva6_misaligned_exception.cause = lsu_op_is_lr ? riscv::LD_ADDR_MISALIGNED : riscv::ST_ADDR_MISALIGNED;"),
    ("""        STORE: begin
          cva6_misaligned_exception.cause = riscv::STORE_PAGE_FAULT;""",
     """        STORE: begin
          cva6_misaligned_exception.cause = lsu_op_is_lr ? riscv::LOAD_PAGE_FAULT : riscv::STORE_PAGE_FAULT;""")])

if len(sys.argv) == 1:
    fl = io.open(R + 'rtl/pipe_profile/filelists/cva6_rv32_pipe.Flist', encoding='utf-8').read()
    for a, b in [('rtl/pipe_profile/common/third_party/cva6/core/pmp/src/pmp_data_if.sv', 'pmp_data_if.sv'),
                 ('rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv', 'cva6_mmu.sv'),
                 ('rtl/pipe_profile/common/modified/cva6/core/load_store_unit.sv', 'load_store_unit.sv')]:
        k = R + a
        assert fl.count(k) == 1, a
        fl = fl.replace(k, P + b)
    io.open(P + 'cva6_rv32_pipe.Flist', 'w', encoding='utf-8').write(fl)
    top = io.open(R + 'rtl/pipe_profile/filelist_pipe_rv32.f', encoding='utf-8').read()
    k = R + 'rtl/pipe_profile/filelists/cva6_rv32_pipe.Flist'
    assert top.count(k) == 1
    io.open(P + 'filelist_pipe_rv32.f', 'w', encoding='utf-8').write(top.replace(k, P + 'cva6_rv32_pipe.Flist'))
print('ok')
