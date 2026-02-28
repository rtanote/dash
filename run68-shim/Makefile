# HASH.X build with run68 shim
# Replaces frame.c and differ.c with run68-compatible versions
#
# Build in MSYS2:
#   export XDEV68K_DIR=/d/dev/xdev68k
#   cd /d/dev/dash/run68-shim
#   make

ifndef XDEV68K_DIR
$(error XDEV68K_DIR is not set. Run: export XDEV68K_DIR=/d/dev/xdev68k)
endif

# Toolchain
CC = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-xelf-gcc
LD = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-xelf-gcc
OBJCOPY = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-xelf-objcopy

# Paths
HASH_SRC = ../hash-src

# Output
TARGET = HASH.X
ELF = HASH.elf

# Compiler flags
CFLAGS  = -m68000 -Os
CFLAGS += -I$(HASH_SRC)
CFLAGS += -Wall

# Linker flags
LDFLAGS = -m68000 -lm

# Source files: original core + run68 shims
CORE_SRCS = $(HASH_SRC)/hash.c $(HASH_SRC)/hash_sub.c $(HASH_SRC)/vector.c
SHIM_SRCS = frame_run68.c differ_run68.c

CORE_OBJS = hash.o hash_sub.o vector.o
SHIM_OBJS = frame_run68.o differ_run68.o
OBJS = $(CORE_OBJS) $(SHIM_OBJS)

# Default target
all: $(TARGET)

$(TARGET): $(ELF)
	$(OBJCOPY) -O xfile $(ELF) $(TARGET)

$(ELF): $(OBJS)
	$(LD) $(LDFLAGS) -o $@ $^

hash.o: $(HASH_SRC)/hash.c
	$(CC) $(CFLAGS) -c -o $@ $<

hash_sub.o: $(HASH_SRC)/hash_sub.c
	$(CC) $(CFLAGS) -c -o $@ $<

vector.o: $(HASH_SRC)/vector.c
	$(CC) $(CFLAGS) -c -o $@ $<

frame_run68.o: frame_run68.c
	$(CC) $(CFLAGS) -c -o $@ $<

differ_run68.o: differ_run68.c
	$(CC) $(CFLAGS) -c -o $@ $<

clean:
	rm -f $(OBJS) $(ELF) $(TARGET)

# Test: build and run with run68
test: $(TARGET)
	$(XDEV68K_DIR)/run68/run68 ./$(TARGET) ../samples/TEST.Hsh TEST_OUT

.PHONY: all clean test
