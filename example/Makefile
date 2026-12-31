# GBDK-2020 4.5: make GBDK_HOME=/opt/gbdk/
LCC := $(GBDK_HOME)bin/lcc
FLAGS := -debug -Wm-yc -Wm-yn"SEGWAVE" -Isrc -I../src -I../ports/hugedriver -I../vendor/hUGEDriver/include
OBJECTS := $(addprefix obj/,main.o songs.o segwave.o segwave_huge.o)
DRIVER := ../vendor/hUGEDriver/lib/hUGEDriver.lib
vpath %.c src ../src ../ports/hugedriver obj

build/segwave.gb: $(OBJECTS) $(DRIVER) | layout
	@mkdir -p build
	$(LCC) $(FLAGS) -o $@ $(OBJECTS) -Wl-l$(DRIVER)

# On every make, whatever the library's date
layout:
	@python3 ../ports/hugedriver/check_layout.py $(DRIVER)

obj/%.o: %.c $(wildcard src/*.h ../src/*.h ../ports/hugedriver/*.h)
	@mkdir -p obj
	$(LCC) $(FLAGS) -c -o $@ $<

obj/songs.c: make_music.py
	@mkdir -p obj
	python3 make_music.py $@

clean:
	rm -rf obj build
.PHONY: clean layout
