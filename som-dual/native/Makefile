# Builds bsnes-hd (libretro target, linked in statically) + Secret of Mana Dual's frontend (from Soul Blazer Dual's).
#   make TARGET=android android  -> out/android/libsomdual.so (zig c++ for aarch64 Android: static libc++, needs
#                                   out/zig/libc.txt from tools/setup_toolchain.sh)
#   make TARGET=host host        -> out/host/drive (the desktop driver, the same somcore.cpp)
# BSNES = this project's bsnes-hd checkout (DerKoun/bsnes-hd @ fc26b25 + native/bsnes-dual.patch), default ~/src/bsnes-hd-som.
# Flags are bsnes-hd's own for the libretro target (make -n target=libretro), without OpenMP: upstream draws the PPU's
# lines with it; here the patched ppu-fast/line.cpp hands them to somcore.cpp's own threads (dual_parallel).
TARGET ?= android
ROOT := $(abspath ..)
BSNES ?= $(HOME)/src/bsnes-hd-som
OBJDIR := $(ROOT)/out/$(TARGET)/obj
B := $(BSNES)/bsnes

CXX_SRC := target-libretro/libretro.cpp emulator/emulator.cpp filter/filter.cpp lzma/lzma.cpp \
  sfc/interface/interface.cpp sfc/system/system.cpp sfc/controller/controller.cpp sfc/cartridge/cartridge.cpp \
  sfc/memory/memory.cpp sfc/cpu/cpu.cpp sfc/smp/smp.cpp sfc/dsp/dsp.cpp sfc/ppu/ppu.cpp sfc/ppu-fast/ppu.cpp \
  sfc/expansion/expansion.cpp sfc/coprocessor/coprocessor.cpp sfc/slot/slot.cpp \
  processor/arm7tdmi/arm7tdmi.cpp processor/spc700/spc700.cpp processor/wdc65816/wdc65816.cpp
C_SRC := ../libco/libco.c gb/Core/apu.c gb/Core/camera.c gb/Core/display.c gb/Core/gb.c gb/Core/joypad.c gb/Core/mbc.c \
  gb/Core/memory.c gb/Core/printer.c gb/Core/random.c gb/Core/rewind.c gb/Core/save_state.c gb/Core/sgb.c \
  gb/Core/sm83_cpu.c gb/Core/symbol_hash.c gb/Core/timing.c

DEFS := -DBUILD_PERFORMANCE -DGB_INTERNAL -DDISABLE_DEBUGGER -D_GNU_SOURCE
WARN := -Wno-multichar -Wno-narrowing -Wno-everything

ifeq ($(TARGET),android)
ZIG := ZIG_LIBC=$(ROOT)/out/zig/libc.txt python3 -m ziglang
CXX := $(ZIG) c++ -target aarch64-linux-android
CC := $(ZIG) cc -target aarch64-linux-android
OPT := -O2 -g -fPIC -ffunction-sections -fdata-sections -fvisibility=hidden -DANDROID
else
CXX := g++
CC := gcc
OPT := -O2 -g -fPIC -DDUAL_TRACE
endif
CXXFLAGS := -std=c++17 -I$(B) -I$(BSNES) $(DEFS) $(OPT) -fno-strict-aliasing -fwrapv $(WARN)
CFLAGS := -std=c11 -I$(B) -I$(BSNES) $(DEFS) $(OPT) -fno-strict-aliasing -fwrapv $(WARN)

name = $(subst /,-,$(basename $(subst ../,,$(1))))
OBJS := $(foreach s,$(CXX_SRC),$(OBJDIR)/$(call name,$(s)).o) $(foreach s,$(C_SRC),$(OBJDIR)/$(call name,$(s)).o)

define cxxrule
$(OBJDIR)/$(call name,$(1)).o: $(B)/$(1)
	@mkdir -p $(OBJDIR)
	@echo "  c++ $(1)"
	@$(CXX) $(CXXFLAGS) -c $$< -o $$@
endef
define crule
$(OBJDIR)/$(call name,$(1)).o: $(B)/$(1)
	@mkdir -p $(OBJDIR)
	@echo "  cc  $(1)"
	@$(CC) $(CFLAGS) -c $$< -o $$@
endef
$(foreach s,$(CXX_SRC),$(eval $(call cxxrule,$(s))))
$(foreach s,$(C_SRC),$(eval $(call crule,$(s))))
# bsnes builds a folder as one file that includes the rest: the patched line.cpp goes in through ppu-fast/ppu.cpp.
$(OBJDIR)/sfc-ppu-fast-ppu.o: $(wildcard $(B)/sfc/ppu-fast/*.cpp $(B)/sfc/ppu-fast/*.hpp)
$(OBJDIR)/sfc-cpu-cpu.o: $(wildcard $(B)/sfc/cpu/*.cpp $(B)/sfc/cpu/*.hpp)

$(ROOT)/out/$(TARGET)/libbsnes.a: $(OBJS)
	@rm -f $@
	@llvm-ar rcs $@ $^

$(OBJDIR)/somcore.o: somcore.cpp somcore.h somwide.inc somfix.inc somqol.inc somdev.inc somrewind.inc somgfx.inc
	@mkdir -p $(OBJDIR)
	$(CXX) $(CXXFLAGS) -I$(B)/target-libretro -c somcore.cpp -o $@

# RetroAchievements, softcore (0.33): rcheevos 12.3.0 (native/rcheevos, MIT; Portrait of Ruin Dual 0.28's copy), the
# parts rc_client needs. Hashing only for cartridges (ra.c hashes the ROM file): no disc, zip or encrypted formats.
# A release build of it: no assert(). Its sources are named relative (make runs here; this folder's real path has
# spaces, so no $(CURDIR) in a flag), so no build path reaches the library's strings either way.
RC := rcheevos
RC_SRCS := $(shell cd $(RC)/src && find . -name '*.c' | sed 's|^\./||' | sort)
RC_DEFS := -DRC_DISABLE_LUA=1 -DRC_HASH_NO_DISC -DRC_HASH_NO_ENCRYPTED -DRC_HASH_NO_ZIP -DNDEBUG
RC_OBJS := $(addprefix $(OBJDIR)/rc/,$(subst /,_,$(RC_SRCS:.c=.o)))
define rc_rule
$(OBJDIR)/rc/$(subst /,_,$(1:.c=.o)): $(RC)/src/$(1)
	@mkdir -p $$(dir $$@)
	@echo "  cc  rcheevos/$(1)"
	@$$(CC) $$(CFLAGS) $$(RC_DEFS) -I$$(RC)/include -I$$(RC)/src -c -o $$@ $$<
endef
$(foreach s,$(RC_SRCS),$(eval $(call rc_rule,$(s))))
RA_OBJS := $(OBJDIR)/ra.o $(OBJDIR)/rajni.o
$(OBJDIR)/ra.o: ra.c ra.h somcore.h
	@mkdir -p $(OBJDIR)
	$(CC) $(CFLAGS) $(RC_DEFS) -I$(RC)/include -c ra.c -o $@
$(OBJDIR)/rajni.o: rajni.c ra.h
	@mkdir -p $(OBJDIR)
	$(CC) $(CFLAGS) -c rajni.c -o $@

# The shipped .so is the debug one stripped after linking, so a crash report's lib+0x... offsets (somjni.c) go through
# `llvm-symbolizer --obj=out/android/libsomdual.debug.so 0x...`. build_apk.sh keeps one per version in out/symbols.
android: $(ROOT)/out/android/libbsnes.a $(OBJDIR)/somcore.o $(RA_OBJS) $(RC_OBJS) somjni.c somcore.h ra.h jni.map
	$(CC) $(CFLAGS) -c somjni.c -o $(OBJDIR)/somjni.o
	$(CXX) -shared -fPIC -Wl,--gc-sections -Wl,-soname,libsomdual.so -Wl,--version-script=jni.map \
	  -Wl,-z,max-page-size=16384 $(OBJDIR)/somjni.o $(RA_OBJS) $(OBJDIR)/somcore.o $(RC_OBJS) $(ROOT)/out/android/libbsnes.a \
	  -L$(ROOT)/out/zig/crt -llog -ldl -lm -o $(ROOT)/out/android/libsomdual.debug.so
	llvm-objcopy --strip-all $(ROOT)/out/android/libsomdual.debug.so $(ROOT)/out/android/libsomdual.so
	@ls -la $(ROOT)/out/android/libsomdual.so

host: $(ROOT)/out/host/libbsnes.a $(OBJDIR)/somcore.o drive.c somcore.h
	$(CC) $(CFLAGS) -c drive.c -o $(OBJDIR)/drive.o
	$(CXX) $(OBJDIR)/drive.o $(OBJDIR)/somcore.o $(ROOT)/out/host/libbsnes.a -ldl -lpthread -o $(ROOT)/out/host/drive
	@ls -la $(ROOT)/out/host/drive

clean:
	rm -rf $(ROOT)/out/$(TARGET)
.PHONY: android host clean
