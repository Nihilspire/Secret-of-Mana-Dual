/* Minimal crtbegin_so for a shared library on bionic, as bionic's libc/arch-common/bionic/crtbegin_so.c does: a hidden
 * __dso_handle, atexit through __cxa_atexit, and __cxa_finalize on dlclose. zig links it into libsomdual.so
 * (tools/setup_toolchain.sh). */
extern void __cxa_finalize(void *);
extern int __cxa_atexit(void (*)(void *), void *, void *);
__attribute__((visibility("hidden"))) void *__dso_handle = &__dso_handle;
__attribute__((visibility("hidden"), destructor)) void __on_dlclose(void) { __cxa_finalize(&__dso_handle); }
__attribute__((visibility("hidden"))) int atexit(void (*f)(void)) {
    return __cxa_atexit((void (*)(void *))f, 0, &__dso_handle);
}
