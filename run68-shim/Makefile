# HASH.X build with run68 shim
# Uses xdev68k pipeline: GCC -S → gas2has → HAS060.X → hlk301.x
#
# Build in MSYS2:
#   export XDEV68K_DIR=/d/dev/xdev68k
#   cd /d/dev/dash/run68-shim
#   make

# Disable all built-in implicit rules (prevents %.o: %.c from
# short-circuiting our GCC -S → gas2has → HAS060.X pipeline)
MAKEFLAGS += -r

ifndef XDEV68K_DIR
$(error XDEV68K_DIR is not set. Run: export XDEV68K_DIR=/d/dev/xdev68k)
endif

# --- Tools ---
GCC     = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-elf-gcc
GAS2HAS = perl $(XDEV68K_DIR)/util/x68k_gas2has.pl
RUN68   = $(XDEV68K_DIR)/run68/run68
HAS     = $(RUN68) $(XDEV68K_DIR)/x68k_bin/HAS060.X
HLK     = $(RUN68) $(XDEV68K_DIR)/x68k_bin/hlk301.x

# --- Paths ---
HASH_SRC = ../hash-src
BUILD    = _build
LINKDIR  = $(BUILD)/link

# --- Output ---
TARGET = HASH.X

# --- GCC flags (compile to GAS assembly only) ---
GCCFLAGS  = -S -m68000 -Os
GCCFLAGS += -fcall-used-d2 -fcall-used-a2
GCCFLAGS += -I$(BUILD) -I.
GCCFLAGS += -I$(XDEV68K_DIR)/include/xc
GCCFLAGS += -I$(XDEV68K_DIR)/include/xdev68k
GCCFLAGS += -include run68_compat.h
GCCFLAGS += -Wno-implicit-int -Wno-implicit-function-declaration
GCCFLAGS += -Wno-return-type -Wno-main
GCCFLAGS += -Wno-builtin-declaration-mismatch
GCCFLAGS += -finput-charset=cp932 -fexec-charset=cp932
GCCFLAGS += -fverbose-asm

# --- gas2has conversion flags ---
GAS2HASFLAGS = -cpu 68000 -inc doscall.inc -inc iocscall.inc

# --- HAS060.X assembler flags ---
HASFLAGS = -e -u -w0 \
  -I$(XDEV68K_DIR)/include/xc \
  -I$(XDEV68K_DIR)/include/xdev68k

# --- Libraries for hlk301.x ---
LIBS = \
  $(XDEV68K_DIR)/lib/xc/CLIB.L \
  $(XDEV68K_DIR)/lib/xc/DOSLIB.L \
  $(XDEV68K_DIR)/lib/xc/FLOATFNC.L \
  $(XDEV68K_DIR)/lib/m68k_elf/m68000/libgcc.a

# --- Source modules ---
HASH_MODS = hash hash_sub vector
SHIM_MODS = frame_run68 differ_run68
ALL_MODS  = $(HASH_MODS) $(SHIM_MODS)

# --- Derived file lists ---
OBJS = $(addprefix $(BUILD)/, $(addsuffix .o, $(ALL_MODS)))
STRIPPED_HEADERS = $(BUILD)/hash.h $(BUILD)/differ.h $(BUILD)/frame.h $(BUILD)/vector.h

# Keep intermediate assembly files for debugging
.PRECIOUS: $(BUILD)/%.m68k-gas.s $(BUILD)/%.s

# ===== Default target =====
all: $(TARGET)

# ===== Build directories =====
$(BUILD):
	mkdir -p $(BUILD)

$(LINKDIR): | $(BUILD)
	mkdir -p $(LINKDIR)

# ===== Strip 0x1A EOF markers from hash-src files =====
$(BUILD)/hash.c: $(HASH_SRC)/hash.c | $(BUILD)
	tr -d '\032' < $< > $@

$(BUILD)/hash_sub.c: $(HASH_SRC)/hash_sub.c | $(BUILD)
	tr -d '\032' < $< > $@

$(BUILD)/vector.c: $(HASH_SRC)/vector.c | $(BUILD)
	tr -d '\032' < $< > $@

$(BUILD)/hash.h: $(HASH_SRC)/hash.h | $(BUILD)
	tr -d '\032' < $< > $@

$(BUILD)/differ.h: $(HASH_SRC)/differ.h | $(BUILD)
	tr -d '\032' < $< > $@

$(BUILD)/frame.h: $(HASH_SRC)/frame.h | $(BUILD)
	tr -d '\032' < $< > $@

$(BUILD)/vector.h: $(HASH_SRC)/vector.h | $(BUILD)
	tr -d '\032' < $< > $@

# ===== Step 1: GCC compiles C → GAS assembly =====

# Hash-src modules (use stripped sources from _build/)
$(BUILD)/hash.m68k-gas.s: $(BUILD)/hash.c $(STRIPPED_HEADERS)
	$(GCC) $(GCCFLAGS) -o $@ $<

$(BUILD)/hash_sub.m68k-gas.s: $(BUILD)/hash_sub.c $(STRIPPED_HEADERS)
	$(GCC) $(GCCFLAGS) -o $@ $<

$(BUILD)/vector.m68k-gas.s: $(BUILD)/vector.c $(BUILD)/vector.h
	$(GCC) $(GCCFLAGS) -o $@ $<

# Shim modules (our files, no stripping needed)
$(BUILD)/frame_run68.m68k-gas.s: frame_run68.c $(BUILD)/frame.h
	$(GCC) $(GCCFLAGS) -o $@ $<

$(BUILD)/differ_run68.m68k-gas.s: differ_run68.c $(STRIPPED_HEADERS)
	$(GCC) $(GCCFLAGS) -o $@ $<

# ===== Step 2: Convert GAS syntax → HAS syntax =====
$(BUILD)/%.s: $(BUILD)/%.m68k-gas.s
	$(GAS2HAS) -i $< -o $@ $(GAS2HASFLAGS)

# ===== Step 3: HAS060.X assembles → X68K object =====
$(BUILD)/%.o: $(BUILD)/%.s
	$(HAS) $(HASFLAGS) -o $@ $<

# ===== Step 4: hlk301.x links → .X executable =====
$(TARGET): $(OBJS) | $(LINKDIR)
	rm -f $(LINKDIR)/*
	cp $(OBJS) $(LINKDIR)/
	cp $(LIBS) $(LINKDIR)/
	cd $(LINKDIR) && (ls -1 *.o; ls -1 *.L *.a) > _lk_list.tmp && \
		$(HLK) -i _lk_list.tmp -o HASH.X
	cp $(LINKDIR)/HASH.X ./$(TARGET)

clean:
	rm -f $(TARGET)
	rm -rf $(BUILD)

# Test: build and run with run68
test: $(TARGET)
	$(RUN68) ./$(TARGET) ../samples/TEST.Hsh TEST_OUT

.PHONY: all clean test
