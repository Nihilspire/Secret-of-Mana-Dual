/* tests/ra/jvm (0.33): the core's side of RetroAchievements, standing in, for a PC build of native/rajni.c + ra.c +
 * rcheevos that the PC's JVM loads as libsomdual.so. The app's Ra.java and Native.java run over it unchanged.
 * After Portrait of Ruin Dual's tests/ra/jvm/testlib.c.
 *  - what ra.c takes from somcore: the WRAM (128 KB) and the battery RAM (8 KB), which the test pokes;
 *  - RaJniTest's helpers: the server's address, rc_client's clock in frames, live, frames run (som_ra_frame once
 *    after each, as somjni's runFrame does after som_run), pokes. */
#include <jni.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "ra.h"

static uint8_t wram[0x20000], sram[0x2000];
uint8_t *som_wram(void) { return wram; }
uint8_t *som_sram(size_t *n) { if (n) *n = sizeof sram; return sram; }

#define T(name) Java_com_jack_somdual_RaJniTest_##name

JNIEXPORT void JNICALL T(host)(JNIEnv *env, jclass c, jstring url)
{
    (void)c;
    const char *u = (*env)->GetStringUTFChars(env, url, NULL);
    som_ra_set_host(u);
    (*env)->ReleaseStringUTFChars(env, url, u);
}

JNIEXPORT void JNICALL T(clock)(JNIEnv *env, jclass c, jboolean frames) { (void)env; (void)c; som_ra_frame_clock(frames ? 1 : 0); }
JNIEXPORT void JNICALL T(live)(JNIEnv *env, jclass c, jboolean on) { (void)env; (void)c; som_ra_live(on ? 1 : 0); }
JNIEXPORT jint JNICALL T(pending)(JNIEnv *env, jclass c) { (void)env; (void)c; return som_ra_pending(); }

/* n frames, as the emulation thread runs them */
JNIEXPORT void JNICALL T(frames)(JNIEnv *env, jclass c, jint n)
{
    (void)env; (void)c;
    for (int i = 0; i < n; i++) som_ra_frame();
}

/* RA's SNES address: 0x000000-0x01FFFF the WRAM, 0x020000-0x021FFF the battery RAM */
JNIEXPORT void JNICALL T(poke)(JNIEnv *env, jclass c, jint addr, jbyteArray b)
{
    (void)c;
    jsize n = (*env)->GetArrayLength(env, b);
    if (addr < 0) return;
    if (addr + n <= (jint)sizeof wram)
        (*env)->GetByteArrayRegion(env, b, 0, n, (jbyte *)(wram + addr));
    else if (addr >= (jint)sizeof wram && addr - (jint)sizeof wram + n <= (jint)sizeof sram)
        (*env)->GetByteArrayRegion(env, b, 0, n, (jbyte *)(sram + addr - sizeof wram));
}

/* A state's progress (somjni.c's ra_progress_write/_read, the .ra beside a state): out and back in */
JNIEXPORT jbyteArray JNICALL T(progressSave)(JNIEnv *env, jclass c)
{
    (void)c;
    size_t n = som_ra_progress_size();
    if (!n) return NULL;
    jbyteArray out = (*env)->NewByteArray(env, (jsize)n);
    uint8_t buf[65536];
    if (!out || n > sizeof buf || !som_ra_progress_save(buf, n)) return NULL;
    (*env)->SetByteArrayRegion(env, out, 0, (jsize)n, (const jbyte *)buf);
    return out;
}

JNIEXPORT jboolean JNICALL T(progressLoad)(JNIEnv *env, jclass c, jbyteArray b)
{
    (void)c;
    if (!b) return som_ra_progress_load(NULL, 0) ? JNI_TRUE : JNI_FALSE;
    jsize n = (*env)->GetArrayLength(env, b);
    uint8_t buf[65536];
    if (n <= 0 || n > (jsize)sizeof buf) return JNI_FALSE;
    (*env)->GetByteArrayRegion(env, b, 0, n, (jbyte *)buf);
    return som_ra_progress_load(buf, (size_t)n) ? JNI_TRUE : JNI_FALSE;
}
