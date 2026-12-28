#!/usr/bin/env python3
"""hint_steps.py - the story hint's table (som-link/page/hints.js) and its rules, in Python, for the tools and the tests.

The page's own are hint.js step(), done() and goal(); hints.js's header says what each field means. A row of `or`, `if` or
`via` is [flag, lowest, highest, more flags so .., and in a via its maps], in hex; all of a row's flags must be in range.
Until Dual 0.66 a step was only a flag and the value it must reach, and each tool had that rule written out for itself.

    import hint_steps as HS
    HS.step_of(flags)        the step at these 256 flags ($7E:CF00), or None: a dict as in hints.js
    HS.goal(step, flags)     (flag, maps) to go for now: a via's, else the step's own
    HS.table(page)           the table of another copy of the page
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, '..', '..', '..', 'som-link', 'page')


def table(page=PAGE):
    js = open(os.path.join(page, 'hints.js'), encoding='utf-8').read()
    return json.loads(re.search(r'/\*JSON\*/(.*?)/\*END\*/', js, re.S).group(1))


STEPS = table()


def rows(l):
    """[(ranges [(flag, lowest, highest), ..], maps or None), ..]"""
    out = []
    for r in l or []:
        h = [int(x, 16) for x in r if isinstance(x, str)]
        out.append(([tuple(h[i:i + 3]) for i in range(0, len(h), 3)], r[-1] if isinstance(r[-1], list) else None))
    return out


def on(ranges, flags):
    return all(lo <= flags[f] & 15 <= hi for f, lo, hi in ranges)


def done(s, flags):
    if int(s['v'], 16) <= flags[int(s['f'], 16)] & 15 <= int(s.get('hi', 'F'), 16):
        return True
    if any(on(c, flags) for c, _ in rows(s.get('or'))):
        return True
    need = rows(s.get('if'))
    return bool(need) and not any(on(c, flags) for c, _ in need)


def step_of(flags, steps=None):
    return next((s for s in (STEPS if steps is None else steps) if not done(s, flags)), None)


def goal(s, flags):
    for c, to in rows(s.get('via')):
        if on(c, flags):
            return c[0][0], to
    return int(s['f'], 16), s['to']


def key(s):
    """The page's name for a step in its preferences."""
    return s['f'] + ':' + s['v']


if __name__ == '__main__':
    print('%d steps, the longest line %d letters' % (len(STEPS), max(len(s['line']) for s in STEPS)))
