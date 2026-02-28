# Native x86-64 build of HASH
# Uses host GCC directly - no xdev68k, no run68
#
# Build in MSYS2:
#   cd /d/dev/dash/native
#   make

CC      = gcc
CFLAGS  = -std=gnu89 -O3 -march=native -ffast-math -flto
CFLAGS += -I$(BUILD) -I../run68-shim
CFLAGS += -include native_compat.h
CFLAGS += -Wno-implicit-int -Wno-implicit-function-declaration
CFLAGS += -Wno-return-type -Wno-main
CFLAGS += -Wno-builtin-declaration-mismatch
CFLAGS += -finput-charset=cp932 -fexec-charset=cp932
LDFLAGS = -flto -lm

# --- Paths ---
HASH_SRC = ../hash-src
SHIM_SRC = ../run68-shim
BUILD    = _build

# --- Output ---
TARGET = hash

# --- Source modules ---
HASH_MODS = hash hash_sub vector
SHIM_MODS = frame_run68 differ_run68
ALL_MODS  = $(HASH_MODS) $(SHIM_MODS)

OBJS = $(addprefix $(BUILD)/, $(addsuffix .o, $(ALL_MODS)))
STRIPPED_HEADERS = $(BUILD)/hash.h $(BUILD)/differ.h $(BUILD)/frame.h $(BUILD)/vector.h

# ===== Default target =====
all: $(TARGET)

# ===== Build directory =====
$(BUILD):
	mkdir -p $(BUILD)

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

# ===== Compile hash-src modules (stripped copies) =====
$(BUILD)/hash.o: $(BUILD)/hash.c $(STRIPPED_HEADERS)
	$(CC) $(CFLAGS) -c -o $@ $<

$(BUILD)/hash_sub.o: $(BUILD)/hash_sub.c $(BUILD)/hash.h $(BUILD)/vector.h
	$(CC) $(CFLAGS) -c -o $@ $<

$(BUILD)/vector.o: $(BUILD)/vector.c $(BUILD)/vector.h
	$(CC) $(CFLAGS) -c -o $@ $<

# ===== Compile shim modules (our code, no stripping needed) =====
$(BUILD)/frame_run68.o: $(SHIM_SRC)/frame_run68.c $(BUILD)/frame.h
	$(CC) $(CFLAGS) -c -o $@ $<

$(BUILD)/differ_run68.o: $(SHIM_SRC)/differ_run68.c $(STRIPPED_HEADERS)
	$(CC) $(CFLAGS) -c -o $@ $<

# ===== Link =====
$(TARGET): $(OBJS)
	$(CC) -o $@ $(OBJS) $(LDFLAGS)

clean:
	rm -f $(TARGET) $(TARGET).exe
	rm -rf $(BUILD)

# Test: build and run with TEST.Hsh
test: $(TARGET)
	./$(TARGET) ../samples/TEST.Hsh TEST_OUT

.PHONY: all clean test
