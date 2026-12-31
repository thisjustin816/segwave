# The showcase cartridge, for the original Game Boy and the Color. GBDK-2020 4.5: make GBDK_HOME=/opt/gbdk/
ifndef GBDK_HOME
$(error Set GBDK_HOME to GBDK-2020 4.5, with a slash at the end)
endif
LCC := $(GBDK_HOME)bin/lcc
ROOT := ..
FLAGS := -debug -Wm-yc -Wm-yn"SEGWAVE" -Wm-yt0x19 -Wm-yoA -Wl-j -Isrc -Iobj -I$(ROOT)/src -I$(ROOT)/ports/hugedriver -I$(ROOT)/vendor/hUGEDriver/include
DRIVER := $(ROOT)/vendor/hUGEDriver/lib/hUGEDriver.lib
OBJECTS := $(addprefix obj/,main.o screen.o music.o segwave.o segwave_moments.o segwave_huge.o songs.o art_tiles.o art_lists.o)
vpath %.c src obj $(ROOT)/src $(ROOT)/ports/hugedriver

build/segwave-showcase.gbc: $(OBJECTS) $(DRIVER) | layout
	@mkdir -p build
	$(LCC) $(FLAGS) -o $@ $(OBJECTS) -Wl-l$(DRIVER)
layout:
	@python3 $(ROOT)/ports/hugedriver/check_layout.py $(DRIVER)
obj/%.o: %.c obj/art.h $(wildcard src/*.h $(ROOT)/src/*.h $(ROOT)/ports/hugedriver/*.h)
	$(LCC) $(FLAGS) -c -o $@ $<
obj/art.h: $(wildcard art/*.py)
	@mkdir -p obj
	python3 art/build.py obj
obj/art_tiles.c obj/art_lists.c: obj/art.h
obj/songs.c: music/make_songs.py
	@mkdir -p obj
	python3 $< $@
clean:
	rm -rf obj build
.PHONY: clean layout
.SECONDARY:
