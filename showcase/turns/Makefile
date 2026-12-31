# The test of the band and the hUGEDriver port in one ROM: make GBDK_HOME=/opt/gbdk/
LCC := $(GBDK_HOME)bin/lcc
ROOT := ../..
FLAGS := -debug -Wm-yc -Wm-yn"TURNS" -Isrc -I$(ROOT)/src -I$(ROOT)/ports/hugedriver -I$(ROOT)/vendor/hUGEDriver/include -I$(ROOT)/example/src $(DEFINES)
DRIVER := $(ROOT)/vendor/hUGEDriver/lib/hUGEDriver.lib
OUT ?= obj
vpath %.c src $(ROOT)/src $(ROOT)/ports/hugedriver $(OUT)

$(OUT)/turns.gb: $(addprefix $(OUT)/,main.o songs.o segwave.o segwave_huge.o) $(DRIVER) | layout
	$(LCC) $(FLAGS) -o $@ $(filter %.o,$^) -Wl-l$(DRIVER)
layout:
	@python3 $(ROOT)/ports/hugedriver/check_layout.py $(DRIVER)
$(OUT)/%.o: %.c $(wildcard src/*.h $(ROOT)/src/*.h $(ROOT)/ports/hugedriver/*.h)
	@mkdir -p $(OUT)
	$(LCC) $(FLAGS) -c -o $@ $<
$(OUT)/songs.c: $(ROOT)/example/make_music.py
	@mkdir -p $(OUT)
	python3 $< $@
clean:
	rm -rf obj*
.PHONY: clean layout
