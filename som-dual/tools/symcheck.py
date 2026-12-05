#!/usr/bin/env python3
"""Checks libsomdual.so against what an Android device really has (playbook 08, "Symbol checks"):
- its NEEDED libraries are public NDK ones;
- every undefined symbol is exported by bionic (libc/libm/libdl map files, ~/src/bionic) or liblog, and from which API
  level (the manifest's minSdkVersion must be at least the highest);
- every native method in Native.java has its Java_ symbol, and nothing else is exported.
    python3 tools/symcheck.py SO NATIVE_JAVA
"""
import os, re, subprocess, sys
so, java = sys.argv[1], sys.argv[2]
B = os.path.expanduser('~/src/bionic')
API = {'LIBC': 1, 'LIBC_N': 24, 'LIBC_O': 26, 'LIBC_P': 28, 'LIBC_Q': 29, 'LIBC_R': 30, 'LIBC_S': 31, 'LIBC_T': 33,
       'LIBC_U': 34, 'LIBC_V': 35}
avail = {}
for mp in ('libc/libc.map.txt', 'libm/libm.map.txt', 'libdl/libdl.map.txt'):
    p = os.path.join(B, mp)
    if not os.path.exists(p):
        continue
    block = 'LIBC'
    for line in open(p):
        m = re.match(r'\s*(LIB\w+)\s*\{', line)
        if m:
            block = m.group(1); continue
        m = re.match(r'\s*([A-Za-z_]\w*)\s*;(.*)', line)
        if not m or m.group(1) in ('global', 'local'):
            continue
        name, rest = m.group(1), m.group(2)
        tags = re.sub(r'introduced-\w+=\d+', '', rest)          # "introduced-arm=21" gives arm32's level, not "arm only"
        if re.search(r'\b(arm|x86|x86_64|riscv64)\b', tags) and not re.search(r'\barm64\b', tags):
            continue                                              # only on other architectures
        intro = re.search(r'introduced-arm64=(\d+)', rest) or re.search(r'introduced=(\d+)', rest)
        lvl = int(intro.group(1)) if intro else API.get(re.sub(r'_PRIVATE|_PLATFORM', '', block), 1)
        if 'platform-only' in rest or block.endswith('PRIVATE') or block.endswith('PLATFORM'):
            continue
        avail[name] = min(avail.get(name, 99), lvl)
LOG = {'__android_log_write', '__android_log_print', '__android_log_vprint', '__android_log_buf_write', '__android_log_assert'}

def run(*a):
    return subprocess.run(a, capture_output=True, text=True).stdout

needed = re.findall(r'\(NEEDED\)\s+Shared library: \[(.+?)\]', run('llvm-readelf', '-d', so))
print('NEEDED:', ' '.join(needed))
bad = [n for n in needed if n not in ('libc.so', 'libm.so', 'libdl.so', 'liblog.so', 'libandroid.so')]
undef = sorted(set(l.split()[-1].split('@')[0] for l in run('llvm-nm', '-D', '--undefined-only', so).split('\n') if l.strip()))
missing, top = [], (0, '')
for s in undef:
    if s in LOG:
        continue
    if s not in avail:
        missing.append(s)
    elif avail[s] > top[0]:
        top = (avail[s], s)
print('undefined symbols: %d; newest API needed: %d (%s)' % (len(undef), top[0], top[1]))
defined = sorted(l.split()[-1] for l in run('llvm-nm', '-D', '--defined-only', so).split('\n') if l.strip())
natives = re.findall(r'native\s+[\w\[\]]+\s+(\w+)\s*\(', open(java).read())
jsyms = set(s for s in defined if s.startswith('Java_'))
want = set('Java_com_jack_somdual_Native_' + n for n in natives)
other = [s for s in defined if not s.startswith('Java_')]
ok = True
if bad:
    print('FAIL NEEDED not public:', bad); ok = False
if missing:
    print('FAIL not exported by bionic:', missing); ok = False
if want - jsyms:
    print('FAIL natives without a symbol:', sorted(want - jsyms)); ok = False
if jsyms - want:
    print('note: Java_ symbols with no native in Native.java:', sorted(jsyms - want))
if other:
    print('FAIL other exports:', other[:10]); ok = False
print('symcheck:', 'PASS' if ok else 'FAIL', '(%d natives)' % len(want))
sys.exit(0 if ok else 1)
