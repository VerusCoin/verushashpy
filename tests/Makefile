# Run from the repository root: make -f tests/Makefile check
BUILD ?= build/hash-tests
INCLUDES = -Isrc -Isrc/include
HASHFLAGS = -O3 -march=native -fno-strict-aliasing -MMD -MP
LDLIBS ?= -Lsrc/lib -lsodium

SOURCES = tests/hash_probe.cpp src/blockhash.cpp src/solutiondata.cpp src/support/cleanse.cpp \
          $(addprefix src/crypto/,verus_hash.cpp verus_clhash.cpp verus_clhash_portable.cpp \
                     uint256.cpp utilstrencodings.cpp sha256.cpp ripemd160.cpp)
OBJECTS = $(SOURCES:%.cpp=$(BUILD)/%.o) $(addprefix $(BUILD)/src/crypto/,haraka.o haraka_portable.o)

.PHONY: check
check: $(BUILD)/hash_probe
	python3 tests/check_backends.py $< $(BACKENDS)

$(BUILD)/hash_probe: $(OBJECTS)
	$(CXX) $(LDFLAGS) $^ $(LDLIBS) -o $@

$(BUILD)/%.o: %.cpp
	@mkdir -p $(@D)
	$(CXX) $(INCLUDES) $(CPPFLAGS) $(CXXFLAGS) $(HASHFLAGS) -std=c++17 -c $< -o $@

$(BUILD)/%.o: %.c
	@mkdir -p $(@D)
	$(CC) $(INCLUDES) $(CPPFLAGS) $(CFLAGS) $(HASHFLAGS) -c $< -o $@

-include $(OBJECTS:.o=.d)
