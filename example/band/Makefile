# GBDK-2020 4.5: make GBDK_HOME=/opt/gbdk/
LCC := $(GBDK_HOME)bin/lcc
FLAGS := -debug -Wm-yc -Wm-yn"SEGWAVE BAND" -Isrc -I../../src
vpath %.c src ../../src

build/band.gb: obj/main.o obj/segwave.o obj/segwave_moments.o
	@mkdir -p build
	$(LCC) $(FLAGS) -o $@ $^

obj/%.o: %.c $(wildcard src/*.h ../../src/*.h)
	@mkdir -p obj
	$(LCC) $(FLAGS) -c -o $@ $<

clean:
	rm -rf obj build
.PHONY: clean
