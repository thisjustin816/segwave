/* Press Any's emulator with probes: time spent in routines, sound register writes, the deepest stack and memory pokes. */
#include "SameBoyBridge.c"
#define WATCHES 16
#define GAMES 2
typedef struct { int bank; uint16_t addr; uint16_t sp; int in; uint64_t since; uint64_t last, total, most; uint32_t calls; } Watch;
typedef struct { uint32_t frame; uint16_t reg; uint8_t value; uint64_t at; } Write;
static struct { SBInstance *sb; Watch w[WATCHES]; int count; uint16_t low; uint32_t frame; Write *log; size_t logged, room; } games[GAMES];

static int slot(GB_gameboy_t *gb) { return games[1].sb && games[1].sb->gb == gb; }
static uint64_t now(SBInstance *s) { return s->ticks + s->gb->cycles_since_run; }

static void step(GB_gameboy_t *gb, uint16_t pc, uint8_t op)
{
    int g = slot(gb); (void)op;
    uint16_t sp = GB_get_registers(gb)->sp;
    if (sp < games[g].low && sp >= 0xC000) games[g].low = sp;
    for (int i = 0; i < games[g].count; i++) {
        Watch *w = &games[g].w[i];
        if (w->in) {
            if (sp > w->sp) {      /* returned */
                w->in = 0; w->last = now(games[g].sb) - w->since; w->total += w->last; w->calls++;
                if (w->last > w->most) w->most = w->last;
            } else continue;
        }
        if (pc == w->addr && (pc < 0x4000 || pc >= 0x8000 || gb->mbc_rom_bank == w->bank)) { w->in = 1; w->sp = sp; w->since = now(games[g].sb); }
    }
}
static bool wrote(GB_gameboy_t *gb, uint16_t addr, uint8_t value)
{
    int g = slot(gb);
    if (addr >= 0xFF10 && addr <= 0xFF26) {
        if (games[g].logged == games[g].room) { games[g].room = games[g].room ? games[g].room * 2 : 65536; games[g].log = realloc(games[g].log, games[g].room * sizeof(Write)); }
        games[g].log[games[g].logged++] = (Write){games[g].frame, addr, value, now(games[g].sb)};
    }
    return true;
}
void sw_open(int g, SBInstance *s)
{
    free(games[g].log); memset(&games[g], 0, sizeof games[g]);
    games[g].sb = s; games[g].low = 0xFFFF;
    GB_debugger_set_disabled(s->gb, true); GB_set_async_input_callback(s->gb, NULL);
    GB_set_execution_callback(s->gb, step); GB_set_write_memory_callback(s->gb, wrote);
}
void sw_seed(uint64_t seed) { GB_random_seed(seed); for (unsigned i = 64; i--;) GB_random(); }
int sw_watch(int g, int bank, uint16_t addr) { Watch *w = &games[g].w[games[g].count]; memset(w, 0, sizeof *w); w->bank = bank; w->addr = addr; return games[g].count++; }
void sw_unwatch(int g) { games[g].count = 0; }
/* last, total, most, calls */
void sw_read(int g, int i, uint64_t out[4]) { Watch *w = &games[g].w[i]; out[0] = w->last; out[1] = w->total; out[2] = w->most; out[3] = w->calls; }
void sw_frame(int g, uint32_t n) { games[g].frame = n; }
uint16_t sw_low(int g, int reset) { uint16_t v = games[g].low; if (reset) games[g].low = 0xFFFF; return v; }
size_t sw_log(int g, Write **out) { *out = games[g].log; size_t n = games[g].logged; return n; }
void sw_forget(int g) { games[g].logged = 0; }
void sw_poke(SBInstance *s, uint16_t a, uint8_t v) { GB_write_memory(s->gb, a, v); }
void sw_fill(SBInstance *s, uint16_t from, uint16_t to, uint8_t v) { for (uint32_t a = from; a < to; a++) GB_write_memory(s->gb, a, v); }
uint8_t sw_rom(SBInstance *s, int bank, uint16_t a) { return s->gb->rom[(bank * 0x4000 + (a & 0x3FFF)) % s->gb->rom_size]; }
void sw_patch(SBInstance *s, int bank, uint16_t a, uint8_t v) { s->gb->rom[(bank * 0x4000 + (a & 0x3FFF)) % s->gb->rom_size] = v; }
/* Calls a routine in ROM as the game would, between two of its own instructions: one or two bytes in A and E, or a word in DE. */
void sw_call(SBInstance *s, int bank, uint16_t addr, uint8_t a, uint8_t e, uint16_t de, int wide)
{
    GB_gameboy_t *gb = s->gb;
    GB_registers_t *r = GB_get_registers(gb), was = *r;
    bool halted = gb->halted;
    uint16_t rom = gb->mbc_rom_bank;
    (void)rom; (void)bank;
    r->sp -= 2;
    GB_write_memory(gb, r->sp, was.pc & 0xFF); GB_write_memory(gb, r->sp + 1, was.pc >> 8);
    r->a = a; r->de = wide ? de : (uint16_t)((was.de & 0xFF00) | e);
    r->pc = addr; gb->halted = false;
    while (!(r->pc == was.pc && r->sp == was.sp)) sb_run(s);
    *r = was; gb->halted = halted;
}
/* A register or a byte of the wave as the hardware holds it, which a read by the game may not show. */
uint8_t sw_io(SBInstance *s, uint8_t reg) { return s->gb->io_registers[reg]; }
void sw_mute(SBInstance *s, int channel, int muted) { GB_set_channel_muted(s->gb, channel, muted); }
