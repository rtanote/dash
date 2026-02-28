# DASH Batch Renderer Makefile
# Target: Human68k (X68000) via xdev68k cross-compilation
#
# Build in MSYS2:
#   export XDEV68K_DIR=/d/dev/xdev68k
#   make

ifndef XDEV68K_DIR
$(error XDEV68K_DIR is not set. Run: export XDEV68K_DIR=/d/dev/xdev68k)
endif

# Toolchain
CXX = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-xelf-g++
LD  = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-xelf-g++
OBJCOPY = $(XDEV68K_DIR)/m68k-toolchain/bin/m68k-xelf-objcopy

# Output
TARGET = DASHBAT.X
ELF = DASHBAT.elf

# Compiler flags (x68k-modern-cpp-sample style)
CXXFLAGS  = -std=gnu++20
CXXFLAGS += -m68000
CXXFLAGS += -Os
CXXFLAGS += -fno-rtti -fno-exceptions
CXXFLAGS += -finput-charset=utf-8 -fexec-charset=cp932
CXXFLAGS += -Wall -Wextra

# Linker flags
LDFLAGS = -m68000

# Sources
SRCS = src/main.cpp src/file_enum.cpp src/exec_hash.cpp
OBJS = $(SRCS:.cpp=.o)

# Default target
all: $(TARGET)

$(TARGET): $(ELF)
	$(OBJCOPY) -O xfile $(ELF) $(TARGET)

$(ELF): $(OBJS)
	$(LD) $(LDFLAGS) -o $@ $^

%.o: %.cpp
	$(CXX) $(CXXFLAGS) -c -o $@ $<

clean:
	rm -f $(OBJS) $(ELF) $(TARGET)

.PHONY: all clean
