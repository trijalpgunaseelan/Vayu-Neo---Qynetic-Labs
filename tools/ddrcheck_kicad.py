#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""RK3588 LPDDR5 length check using KiCad's own length engine (ported from Vayu One scripts/kicad/ddrcheck_kicad.py).

usage: ddrcheck_kicad.py board.kicad_pcb [--rules tools/data/rk3588_lpddr5_rules.json] [--json out.json]
       ddrcheck_kicad.py --selftest
The length engine is unchanged from Vayu One: copy the board, add a rule that forces a length violation on every
DDR net, run kicad-cli DRC, read each net's length from the violation text. The groups follow the Vayu Neo net
names DDR_CH<c>_<sig><n>_<sub> (c 0..1, sub A..D, two byte lanes per sub-channel). Limits come from the rules
file; a null limit makes that check 'blocked', never 'passed'.
"""
import json, os, re, shutil, subprocess, sys, tempfile, pathlib

KC = os.environ.get('KICAD_CLI', 'kicad-cli')
REPO = pathlib.Path(__file__).resolve().parent.parent


def kicad_lengths(board):
    src = os.path.abspath(board); base = os.path.splitext(src)[0]
    tmp = tempfile.mkdtemp(prefix='ddrlen'); name = os.path.basename(base)
    for ext in ('.kicad_pcb', '.kicad_pro', '.kicad_dru'):
        if os.path.exists(base + ext): shutil.copy(base + ext, os.path.join(tmp, name + ext))
    with open(os.path.join(tmp, name + '.kicad_dru'), 'a') as f:
        f.write('\n(rule "zz_measure_ddr"\n\t(condition "A.NetName == \'DDR_CH*\'")\n\t(constraint length (max 0.001mm)))\n')
    out = os.path.join(tmp, 'drc.json')
    subprocess.run([KC, 'pcb', 'drc', '--format', 'json', '-o', out, os.path.join(tmp, name + '.kicad_pcb')],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    L = {}
    for v in json.load(open(out)).get('violations', []):
        if v['type'] != 'length_out_of_range': continue
        m = re.search(r'actual ([\d.]+) mm', v['description'])
        nm = re.search(r'\[(DDR_CH[^\]]+)\]', ' '.join(i['description'] for i in v['items']))
        if m and nm: L[nm.group(1)] = float(m.group(1))
    shutil.rmtree(tmp, ignore_errors=True)
    return L


def checks(L, R):
    """Yield (status, name, value, limit, detail); status passed / failed / blocked / missing."""
    res = []
    def chk(name, val, lim, det):
        if val is None: res.append(('missing', name, None, lim, det))
        elif lim is None: res.append(('blocked', name, val, None, det))
        else: res.append(('passed' if val <= lim else 'failed', name, val, lim, det))
    g = lambda n: L.get(n)
    avg = lambda a, b: None if g(a) is None or g(b) is None else (g(a) + g(b)) / 2
    dif = lambda a, b: None if a is None or b is None else abs(a - b)
    for c in (0, 1):
        for s in 'ABCD':
            p = f'DDR_CH{c}_'; q = f'_{s}'
            ck = avg(p + 'CK' + q, p + 'CKB' + q)
            chk(f'CH{c}{s} CK pair', dif(g(p + 'CK' + q), g(p + 'CKB' + q)), R['pair_skew_max']['CK'], '')
            for b in (0, 1):
                dqs = avg(f'{p}DQS{b}P{q}', f'{p}DQS{b}N{q}')
                wck = avg(f'{p}WCK{b}P{q}', f'{p}WCK{b}N{q}')
                chk(f'CH{c}{s} DQS{b} pair', dif(g(f'{p}DQS{b}P{q}'), g(f'{p}DQS{b}N{q}')), R['pair_skew_max']['DQS'], '')
                chk(f'CH{c}{s} WCK{b} pair', dif(g(f'{p}WCK{b}P{q}'), g(f'{p}WCK{b}N{q}')), R['pair_skew_max']['WCK'], '')
                chk(f'CH{c}{s} WCK{b}-CK', dif(wck, ck), R['wck_to_ck_max'], '')
                for i in range(8):
                    chk(f'CH{c}{s} DQ{b * 8 + i}-DQS{b}', dif(g(f'{p}DQ{b * 8 + i}{q}'), dqs), R['dq_to_dqs_max'], '')
                chk(f'CH{c}{s} DM{b}-DQS{b}', dif(g(f'{p}DM{b}{q}'), dqs), R['dm_to_dqs_max'], '')
            for a in range(7):
                chk(f'CH{c}{s} A{a}-CK', dif(g(f'{p}A{a}{q}'), ck), R['ca_to_ck_max'], '')
            for cs in (0, 1):
                chk(f'CH{c}{s} CS{cs}-CK', dif(g(f'{p}CS{cs}{q}'), ck), R['cs_to_ck_max'], '')
    return res


def report(res, nets, out=None):
    n = {k: sum(r[0] == k for r in res) for k in ('passed', 'failed', 'blocked', 'missing')}
    status = 'failed' if n['failed'] or n['missing'] else ('blocked' if n['blocked'] else 'passed')
    print(f"{status}  ddrcheck  {len(res)} checks, {nets} DDR nets measured: {n['passed']} passed, {n['failed']} failed, "
          f"{n['blocked']} blocked (no limit), {n['missing']} not routed")
    for r in res:
        if r[0] == 'failed': print(f"failed  ddrcheck  {r[1]} {r[2]:.3f} > {r[3]:.3f} mm")
    if out:
        json.dump(dict(status=status, counts=n, nets_measured=nets,
                       results=[dict(status=r[0], check=r[1], value=r[2], limit=r[3]) for r in res]),
                  open(out, 'w'), indent=1)
    return status


def selftest():
    R = json.load(open(REPO / 'tools/data/rk3588_lpddr5_rules.json'))
    R = json.loads(json.dumps(R)); R['pair_skew_max'] = dict(DQS=0.1, WCK=0.1, CK=0.1)
    for k in ('dq_to_dqs_max', 'dm_to_dqs_max', 'wck_to_ck_max', 'ca_to_ck_max', 'cs_to_ck_max'): R[k] = 1.0
    L = {}
    for c in (0, 1):
        for s in 'ABCD':
            p, q = f'DDR_CH{c}_', f'_{s}'
            for n in ['CK', 'CKB'] + [f'A{a}' for a in range(7)] + ['CS0', 'CS1']: L[p + n + q] = 20.0
            for b in (0, 1):
                for n in [f'DQS{b}P', f'DQS{b}N', f'WCK{b}P', f'WCK{b}N', f'DM{b}'] + [f'DQ{b * 8 + i}' for i in range(8)]:
                    L[p + n + q] = 20.0
    ok = all(r[0] == 'passed' for r in checks(L, R))
    L['DDR_CH1_DQ3_C'] = 22.0; L['DDR_CH0_CKB_A'] = 20.5
    bad = {r[1] for r in checks(L, R) if r[0] == 'failed'}
    caught = {'CH1C DQ3-DQS0', 'CH0A CK pair'} <= bad
    blocked = all(r[0] == 'blocked' for r in checks({k: 20.0 for k in L}, json.load(open(REPO / 'tools/data/rk3588_lpddr5_rules.json'))))
    good = ok and caught and blocked
    print(f"{'passed' if good else 'failed'}  ddrcheck  selftest: clean board passes, 2 injected faults caught, null limits report blocked")
    return good


if __name__ == '__main__':
    if '--selftest' in sys.argv: sys.exit(0 if selftest() else 1)
    rules = sys.argv[sys.argv.index('--rules') + 1] if '--rules' in sys.argv else REPO / 'tools/data/rk3588_lpddr5_rules.json'
    L = kicad_lengths(sys.argv[1])
    st = report(checks(L, json.load(open(rules))), len(L),
                sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None)
    sys.exit({'passed': 0, 'blocked': 3}.get(st, 1))
