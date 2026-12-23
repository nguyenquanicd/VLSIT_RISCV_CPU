#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.5, 2026-12-23) - candidate artifact (R-117, R-231).
# Static checkers of plan Section 5.3 (verification_plan.md:366): chk_port_audit,
# chk_cfg_audit, chk_lint. Pure functions: they take data that a runner extracted
# with a tool (Verilator JSON tree, probe output, lint log) and the specification
# references, and return a list of error strings (empty = pass). No tool is run
# here, so the checkers are qualified by scripts/static/selftest_static.py with
# known answers and injected faults (R-241).
# References: REF-001 rev 0.39 Section 6.2 port table (tb/generated/dut_ports.json),
# RV32 HDS rev 0.4 Section 8.2 (package fields), plan CK-ELB-01..07, CK-LNT-01..05.
# -----------------------------------------------------------------------------
import re

# --------------------------------------------------------------- port audit


def spec_width(text, params):
    """Width of a REF-001 6.2 range text such as '', '[63:0]', '[PARA_CPU_NUM-1:0]'."""
    t = text.strip()
    if not t:
        return 1
    m = re.fullmatch(r'\[(.+):(.+)\]', t)
    if not m:
        raise ValueError('unparsable width %r' % text)
    expr = lambda s: int(eval(re.sub(r'[A-Z_][A-Z0-9_]*', lambda k: str(params[k.group(0)]), s), {'__builtins__': {}}))
    hi, lo = expr(m.group(1).replace('/', '//')), expr(m.group(2))
    return abs(hi - lo) + 1


def ports_from_tree(tree, top):
    """[(name, 'input'/'output'/'inout', width or None)] of the top module of a Verilator --json-only tree."""
    types = {}

    def walk(n):
        if isinstance(n, dict):
            if 'addr' in n:
                types[n['addr']] = n
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(tree.get('typeTablep', []))
    walk(tree.get('miscsp', []))
    mods = [m for m in tree['modulesp'] if m.get('origName') == top or m.get('name') == top]
    if not mods:
        raise ValueError('top %s not in tree' % top)
    out = []
    for s in mods[0].get('stmtsp', []):
        if s.get('type') != 'VAR' or not s.get('isPrimaryIO'):
            continue
        t, w = types.get(s.get('dtypep')), None
        if t is not None and t.get('type') == 'BASICDTYPE':
            r = t.get('range')
            if r is None:
                w = 1
            else:
                hi, lo = (int(x) for x in r.split(':'))
                w = abs(hi - lo) + 1
        out.append((s['name'], s['direction'].lower(), w))
    return out


def port_table_equal(actual, spec_ports, params):
    """CK-ELB-01: names, directions and widths equal the REF-001 6.2 table, in both directions."""
    errs, act = [], {n: (d, w) for n, d, w in actual}
    for p in spec_ports:
        n = p['name']
        if n not in act:
            errs.append('missing port %s' % n)
            continue
        d, w = act[n]
        if d != p['dir']:
            errs.append('%s direction %s, table %s' % (n, d, p['dir']))
        ew = spec_width(p['width'], params)
        if w != ew:
            errs.append('%s width %s, table %d (%s)' % (n, w, ew, p['width'] or '1 bit'))
    names = {p['name'] for p in spec_ports}
    errs += ['extra port %s' % n for n, _, _ in actual if n not in names]
    return errs


def vector_widths(actual, groups):
    """CK-ELB-02: every port of each group has the given width. groups: {width: [port names]}."""
    act, errs = {n: w for n, _, w in actual}, []
    for width, names in groups.items():
        for n in names:
            if n not in act:
                errs.append('missing port %s' % n)
            elif act[n] != width:
                errs.append('%s width %s, expected %d' % (n, act[n], width))
    return errs


def no_port_matching(actual, pattern):
    """CK-ELB-03: no port name contains the pattern (case-insensitive)."""
    return ['port %s matches %r' % (n, pattern) for n, _, _ in actual if pattern.lower() in n.lower()]


def ports_present_absent(actual, present, absent_prefix):
    """CK-ELB-06: listed ports present, no port with a listed prefix."""
    names = [n for n, _, _ in actual]
    errs = ['missing port %s' % p for p in present if p not in names]
    errs += ['port %s has forbidden prefix %s' % (n, p) for n in names for p in absent_prefix if n.startswith(p)]
    return errs

USER_RE = re.compile(r'^%(?:Warning|Error)-(USERERROR|USERFATAL)\b|^%Error(?:-[A-Z]+)?: (?!Exiting)')


def elab_rejections(exit_code, log_text):
    """Reasons a configuration was rejected at elaboration: a nonzero exit, or an elaboration-time
    $error/$fatal of the design, which Verilator reports as USERERROR/USERFATAL (a warning under -Wno-fatal)."""
    msgs = [ln[:300] for ln in log_text.splitlines() if USER_RE.match(ln)]
    return msgs + (['exit %d' % exit_code] if exit_code else [])


def elab_rejected(control, illegal):
    """CK-ELB-05: control = (tag, exit, log) of a legal configuration, which must not be rejected;
    illegal = [(tag, exit, log)], each of which must be rejected."""
    errs = []
    why = elab_rejections(control[1], control[2])
    if why:
        errs.append('control: legal configuration %s rejected: %s' % (control[0], why[0]))
    for tag, rc, log in illegal:
        if not elab_rejections(rc, log):
            errs.append('%s accepted at elaboration (exit %d, no USERERROR/USERFATAL or error)' % (tag, rc))
    return errs

# ------------------------------------------------------------ package audit


def spec_package_table(md_text, section='### 8.2'):
    """[(field, rv32_value_text)] from the 'Field | 64-bit value | RV32 value | ...' table of HDS Section 8.2."""
    start = md_text.index(section)
    end = md_text.index('\n### ', start + 1)
    rows = []
    for ln in md_text[start:end].splitlines():
        c = [x.strip() for x in ln.strip().strip('|').split('|')]
        if len(c) >= 4 and c[0] not in ('Field', 'Localparam') and not set(c[0]) <= set('-') and c[3] in ('Changed', 'Same', 'Pinned'):
            rows.append((c[0], c[2]))
    return rows


def probe_lines(rows, const='cva6_config_pkg::cva6_cfg'):
    """Elaboration-time $info lines of the package probe: one 'CFG <field> <equal> <value>' per row."""
    return ['  $info("CFG %s %%0d %%0h", (%s.%s == %s), %s.%s);' % (f, const, f, v, const, f) for f, v in rows]


def probe_absent(log_text):
    """Fields the tool reports as not members of the configuration structure."""
    return set(re.findall(r"Member '(\w+)' not found in structure", log_text))


def package_fields_equal(rows, probe_out, absent=()):
    """CK-ELB-04: every table field present and equal. probe_out: tool log with 'CFG <field> <eq> <value>' lines."""
    got = {}
    for ln in probe_out.splitlines():
        m = re.search(r'\bCFG (\S+) (\d+) (\S+)', ln)
        if m and not ln.lstrip()[:1].isdigit():
            got[m.group(1)] = (m.group(2) == '1', m.group(3))
    errs = []
    for f, v in rows:
        if f in absent:
            errs.append('%s: not a field of the package configuration (probe compile error)' % f)
        elif f not in got:
            errs.append('%s: no probe output' % f)
        elif not got[f][0]:
            errs.append('%s = 0x%s, HDS 8.2 RV32 value %s' % (f, got[f][1], v))
    return errs

# ----------------------------------------------------------------- lint


LINT_RE = re.compile(r'^%(Warning|Error)(?:-([A-Z0-9_]+))?: (.*?)(?::(\d+):\d+:)?\s')


def lint_summary(log_text):
    """(errors, warnings, {rule: count}) of a Verilator log; the final 'Exiting due to' line is not counted."""
    errors = warnings = 0
    rules = {}
    for ln in log_text.splitlines():
        m = LINT_RE.match(ln)
        if not m or ln.startswith('%Error: Exiting due to'):
            continue
        kind, rule = m.group(1), m.group(2) or 'GENERIC'
        if kind == 'Error':
            errors += 1
        else:
            warnings += 1
        rules['%s-%s' % (kind, rule)] = rules.get('%s-%s' % (kind, rule), 0) + 1
    return errors, warnings, rules


def lint_clean(exit_code, log_text):
    """CK-LNT-01..04: exit 0, no error and no warning left after the approved waivers."""
    e, w, rules = lint_summary(log_text)
    if exit_code == 0 and e == 0 and w == 0:
        return []
    top = ', '.join('%s %d' % kv for kv in sorted(rules.items(), key=lambda kv: -kv[1])[:8])
    return ['exit %d, %d error(s), %d warning(s): %s' % (exit_code, e, w, top)]


def waivers_reviewed(vlt_text, md_text, review):
    """CK-LNT-05: every lint_off line has a justification row (rule, file, line) and a recorded human review.
    review: {'reviewer': str, 'date': str, 'waivers': [index, ...]} or None."""
    waivers = re.findall(r'lint_off\s+-rule\s+(\S+)\s+-file\s+"\*?([^"]+)"\s+-lines\s+(\d+)', vlt_text)
    just = set()
    for ln in md_text.splitlines():
        c = [x.strip() for x in ln.strip().strip('|').split('|')]
        if len(c) >= 5 and c[0].isdigit() and c[4]:
            just.add((c[1], c[2].split('/')[-1], c[3]))
    errs = []
    for i, (rule, f, line) in enumerate(waivers, 1):
        if (rule, f.split('/')[-1], line) not in just:
            errs.append('waiver %d (%s %s:%s) has no justification row' % (i, rule, f, line))
    if not review or not review.get('reviewer') or not review.get('date'):
        errs.append('%d waiver(s): no human review recorded (reviewer, date) - R-113, pending engineer' % len(waivers))
    else:
        missing = sorted(set(range(1, len(waivers) + 1)) - set(review.get('waivers', [])))
        if missing:
            errs.append('waivers not covered by the review record: %s' % missing[:20])
    if not waivers:
        errs.append('no waiver parsed from the waiver file')
    return errs
