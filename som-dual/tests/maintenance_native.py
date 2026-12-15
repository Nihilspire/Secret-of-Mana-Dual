"""Run the production save routines with a fake core and injected I/O failures. No ROM needed."""
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / "native"
core = (root / "somcore.cpp").read_text(encoding="utf8")
jni = (root / "somjni.c").read_text(encoding="utf8")
source = r"""
#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
#include <assert.h>
#ifdef _WIN32
#include <io.h>
#define fsync _commit
#define fileno _fileno
#else
#include <unistd.h>
#endif
static uint8_t battery[8192], sramCopy[65536];
static size_t sramCopyN;
static bool failRename, failAlloc, failLoad;
static uint8_t *som_sram(size_t *n) { *n = sizeof battery; return battery; }
static int som_state_load(const void *, size_t) { battery[0] = 99; return !failLoad; }
#define rename(a,b) (failRename ? -1 : rename(a,b))
#define malloc(n) (failAlloc ? nullptr : malloc(n))
"""
source += core[core.index("int som_sram_load("):core.index("void som_set_option(")]
source += jni[jni.index("static int restore_state("):jni.index("EXPORT jint J(restoreState)")]
source += r"""
int main() {
    const char *path = "battery";
    battery[0] = 44;
    assert(som_sram_load(path) == 1);
    assert(som_sram_save(path, 1) == 1);
    battery[0] = 55;
    failRename = true;
    assert(som_sram_save(path, 0) < 0);
    failRename = false;
    assert(som_sram_load(path) == 0 && battery[0] == 44);
    FILE *f = fopen(path, "wb");
    assert(f && fputc(1, f) == 1 && fclose(f) == 0);
    assert(som_sram_load(path) < 0 && battery[0] == 44);
    assert(som_sram_save(path, 0) == 0);
    f = fopen(path, "rb");
    assert(f);
    failAlloc = true;
    assert(restore_state(f, 0) < 0 && battery[0] == 44);
    failAlloc = false;
    failLoad = true;
    assert(restore_state(f, 0) < 0 && battery[0] == 44);
    failLoad = false;
    assert(restore_state(f, 1) == 0 && battery[0] == 44);
    assert(restore_state(f, 0) == 0 && battery[0] == 99);
    fclose(f);
    puts("Native save checks passed");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    cwd = Path(tmp)
    (cwd / "check.cpp").write_text(source, encoding="utf8")
    exe = cwd / ("check.exe" if os.name == "nt" else "check")
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "check.cpp", "-o", str(exe)],
                   cwd=cwd, check=True)
    subprocess.run([str(exe)], cwd=cwd, check=True)
