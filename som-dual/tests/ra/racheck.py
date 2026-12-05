#!/usr/bin/env python3
"""Checks tests/ra/ra.sh's run (OUT/A, OUT/B): what RetroAchievements would see from the Dual, against the mock set.

    python3 -I tests/ra/racheck.py ~/som-work/ra/test
"""
import os
import re
import sys

HASH = '10a894199a9adc50ff88815fd9853e19'
WANT = {900001, 900002, 900003, 900004, 900005, 900101}   # 900006 reads past the battery RAM: never
WARN = {101000001, 101000002}   # 0.34: RA's warning entries (made up in mock/): their unlocks sent, no event, not counted
BADGE = {900001: '90001', 900002: '90002', 900003: '../x', 900004: '90004', 900005: '90005', 900101: '90101'}

fails = []


def check(ok, what):
    print(('ok    ' if ok else 'FAIL  ') + what)
    if not ok:
        fails.append(what)


def main(o):
    a = os.path.join(o, 'A')
    out = open(os.path.join(a, 'out.txt')).read()
    err = open(os.path.join(a, 'err.txt')).read()
    reqs = open(os.path.join(a, 'mock', 'requests.log')).read().splitlines()

    check(re.search(r'^ra game 400\|MOCK SET \(not RA\'s\)\|0\|6\|' + HASH, out, re.M) is not None,
          'the set loads by rcheevos\' own hash of the ROM (%s, RA game 400)' % HASH)
    check('Set 2: 1/1 achievements active' in err, 'the bonus subset loads with the core set')
    check('Disabled achievement 900006. Invalid address 022000' in err,
          'an address past the 8 KB battery RAM is refused, as RetroArch would')
    got = {int(m) for m in re.findall(r'^raev 1 (\d+) ', out, re.M)}
    check(got == WANT, 'unlocked: %s (want %s; no event for RA\'s warning entries)' % (sorted(got), sorted(WANT)))
    badges = {int(i): b for i, b in re.findall(r'^raev 1 (\d+) .* badge (\S+)$', out, re.M)}
    check(badges == BADGE, '0.34: each unlock\'s event names its badge: %s' % badges)
    awards = [r for r in reqs if 'r=awardachievement' in r]
    ids = sorted(int(m) for r in awards for m in re.findall(r'[&?]a=(\d+)', r))
    check(ids == sorted(WANT | WARN) and all('&h=0&' in r for r in awards) and not any('&h=1' in r for r in reqs),
          'every award softcore (h=0), the warning entries\' too, as rc_client sends them: %s' % ids)
    check(re.search(r'^ra game 400\|[^|]*\|\d+\|6\|', out, re.M) is not None, '0.34: the set counts 6, not 8 (the warning entries left out)')
    check(any('r=startsession' in r and '&h=0&' in r for r in reqs), 'the session is softcore (h=0)')

    # progress with a state: the count restored, and the unlock exactly where the restored count says
    rest = out.split('=MARK restored', 1)[1] if '=MARK restored' in out else ''
    m = re.search(r'^raev 7 900004 \d+ TEST 600 FRAMES \| (\d+)/600 \(ra frame (\d+)\)', rest, re.M)
    u = re.search(r'^raev 1 900004 .*\(ra frame (\d+)\)', rest, re.M)
    saved = re.search(r'^=saved, progress (\d+) bytes', out, re.M)
    check(saved is not None, 'progress saved beside the state (%s bytes)' % (saved.group(1) if saved else '-'))
    if m and u:
        count, at, un = int(m.group(1)), int(m.group(2)), int(u.group(1))
        check(un == at + (600 - count), 'restored at %d/600 (frame %d), unlocked at frame %d (want %d)'
              % (count, at, un, at + 600 - count))
    else:
        check(False, 'the restored count and its unlock')
    check(re.search(r'^=1 120$', out, re.M) is not None, 'REWIND 120 steps with RA looking at every frame')
    t = re.search(r'som_run mean ([\d.]+) us worst ([\d.]+); som_ra_frame mean ([\d.]+) us worst ([\d.]+)', out)
    check(t is not None and float(t.group(3)) < 50,
          'the cost of a frame: %s' % (t.group(0) if t else 'not measured'))
    check(re.search(r'^ra game 400\|[^|]*\|5\|6\|', out, re.M) is not None, 'the summary: 5 of the core set\'s 6')

    # B (0.33): a state loaded before its set came (CONTINUE), then the ACHIEVEMENTS page's list
    b = os.path.join(o, 'B')
    if not os.path.exists(os.path.join(b, 'out.txt')):
        check(False, 'B ran')
    else:
        bout = open(os.path.join(b, 'out.txt')).read()
        berr = open(os.path.join(b, 'err.txt')).read()
        early = bout.split('=MARK early', 1)[0]
        check('=loaded, progress restored (1)' in early, 'B: a state loaded before the set came keeps its progress')
        check(re.search(r'progress from before the set: \d+ bytes, put in', berr) is not None,
              'B: put in when the set loads')
        m = re.search(r'^raev 7 900004 \d+ TEST 600 FRAMES \| (\d+)/600 \(ra frame (\d+)\)', bout, re.M)
        u = re.search(r'^raev 1 900004 .*\(ra frame (\d+)\)', bout, re.M)
        if m and u:
            count, at, un = int(m.group(1)), int(m.group(2)), int(u.group(1))
            check(count > 100 and un == at + (600 - count),
                  'B: counted on from %d/600 (frame %d), unlocked at frame %d (want %d)' % (count, at, un, at + 600 - count))
        else:
            check(False, 'B: the count from before the set and its unlock')
        lst = bout.split('\nra list\n', 1)[1].split('\nra list end', 1)[0].splitlines() if '\nra list\n' in bout else []
        check(bool(lst) and re.match(r'^MOCK SET \(not RA\'s\)\|1\|6\|5\|30\|1\|90000$', lst[0]) is not None,
              'B: the list\'s header (title, 1 of 6, 5 of 30 points, 1 unsupported, the icon 90000): %s' % (lst[0] if lst else '-'))
        recs = {int(f[1]): f for f in (l.split('|') for l in lst[1:]) if len(f) == 11}
        check(set(recs) == {900001, 900002, 900003, 900004, 900005, 900006, 900101} and len(lst) == 8,
              'B: every achievement listed, the bonus set\'s too, RA\'s warning entries not (%d)' % len(recs))
        r4, r6 = recs.get(900004), recs.get(900006)
        check(r4 is not None and r4[0] in ('2', '5') and int(r4[7]) > 0, 'B: the unlocked one with its time: %s' % (r4,))
        check(r6 is not None and r6[0] == '3', 'B: the one past the battery RAM as unsupported')
        check(all(recs[i][10] == (BADGE.get(i) or '90006') for i in recs), 'B: each with its badge\'s name')
        check(len(re.findall(r'r=awardachievement[^\n]*&a=10100000[12]', open(os.path.join(b, 'mock', 'requests.log')).read())) == 2,
              'B: the warning entries unlocked (sent) but not counted (1 of 6)')

    # C (0.36): a state loaded before the set and saved at once (the Duo's CONTINUE then pause on 0.35 lost its .ra),
    # then a failed fetch and the retry's unload: the waiting bytes kept and written, put in when the set comes
    c = os.path.join(o, 'C')
    if not os.path.exists(os.path.join(c, 'out.txt')):
        check(False, 'C ran')
    else:
        cout = open(os.path.join(c, 'out.txt')).read()
        cerr = open(os.path.join(c, 'err.txt')).read()
        want = open(os.path.join(a, 's2.st.ra'), 'rb').read() if os.path.exists(os.path.join(a, 's2.st.ra')) else None

        def side(name):
            p = os.path.join(c, name + '.ra')
            return open(p, 'rb').read() if os.path.exists(p) else None
        early = cout.split('=MARK saved-early', 1)[0]
        check(re.search(r'^=saved, progress \d+ bytes', early, re.M) is not None and want is not None and side('s3.st') == want,
              'C: a state saved before the set came carries the loaded state\'s progress, byte for byte (%s)'
              % (len(side('s3.st')) if side('s3.st') else 'no .ra'))
        failed = cout.split('=MARK failed', 1)[1].split('=MARK saved-after-unload', 1)[0] if '=MARK failed' in cout else ''
        check('ra game 400' not in cout.split('=MARK setloaded', 1)[0] and re.search(r'^raev 101 [1-9]', failed, re.M) is not None,
              'C: the set\'s fetch failed offline (a load event with an error)')
        check(re.search(r'^=saved, progress \d+ bytes', failed, re.M) is not None and side('s4.st') == want,
              'C: after the retry\'s unload a save still carries it (%s)' % (len(side('s4.st')) if side('s4.st') else 'no .ra'))
        check(len(re.findall(r'progress from before the set: \d+ bytes, put in', cerr)) == 1,
              'C: put in once when the set loads on the retry')
        m = re.search(r'^raev 7 900004 \d+ TEST 600 FRAMES \| (\d+)/600 \(ra frame (\d+)\)', cout, re.M)
        u = re.search(r'^raev 1 900004 .*\(ra frame (\d+)\)', cout, re.M)
        if m and u:
            count, at, un = int(m.group(1)), int(m.group(2)), int(u.group(1))
            check(count > 100 and un == at + (600 - count),
                  'C: counted on from %d/600 (frame %d), unlocked at frame %d (want %d)' % (count, at, un, at + 600 - count))
        else:
            check(False, 'C: the count from before the set and its unlock')
    print('RACHECK %s' % ('PASS' if not fails else 'FAIL (%d)' % len(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/som-work/ra/test')))
