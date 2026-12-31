#include <gb/gb.h>
#include <gb/cgb.h>
#include <gb/isr.h>
#include <string.h>
#include "screen.h"
#include "music.h"

/* Every line of the picture has a place of its own in the background: a page of 144 bytes for SCX and one for SCY.
 * Two pairs of pages, the one that shows and the one that is worked on. Entry n is written after line n, for the next. */
uint8_t __at(0xD000) line_pages[4][256];
#define PAGE(n) (uint8_t)(0xD0u + ((n) << 1u))
static volatile uint8_t __at(0xFFE0) showing;    /* the high byte of the pair that shows; in high memory */

uint8_t color;
uint8_t glow[3];
static uint8_t back = 1u;                       /* the pair that is worked on */
static volatile uint8_t ready;                  /* it is finished */
static uint8_t first_x[2], first_y[2];          /* the first line's own, written in VBlank */
static uint8_t word, slots;                     /* whose colors, and the first of its palettes */

/* ------------------------------------------------ the lines */
static void line_isr(void) __naked {
    __asm
    push af
    push hl
    ldh a, (0xE0)               ; showing
    ld h, a
    ldh a, (_LY_REG)
    ld l, a
    ld a, (hl)
    ldh (_SCX_REG), a
    inc h
    ld a, (hl)
    ldh (_SCY_REG), a
    pop hl
    pop af
    reti
    __endasm;
}
ISR_VECTOR(VECTOR_STAT, line_isr)

/* ------------------------------------------------ what VBlank writes */
#define TILES 5u                                /* of 16 bytes in a frame at normal speed */
static uint8_t tile_count;
static uint8_t *tile_to[TILES * 2u];
static const uint8_t *tile_from[TILES * 2u];
static uint8_t column = 0xFFu, column_map[18], column_color;
static uint16_t shades[8];                      /* the colors this frame changes */
static uint8_t shades_at = 0xFFu;               /* the palette they go to */
static uint8_t dmg_shades = 0xE4u;

/* 16 bytes from DE to HL, wherever they are */
static void copy_tile(uint8_t *to, const uint8_t *from) __naked {
    (void)to; (void)from;                       /* DE, BC */
    __asm
    ld h, d
    ld l, e
    .rept 16
    ld a, (bc)
    ld (hl+), a
    inc bc
    .endm
    ret
    __endasm;
}
static void copy_column(uint8_t *to, const uint8_t *from) __naked {
    (void)to; (void)from;
    __asm
    ld h, d
    ld l, e
    ld de, #32
    .rept 18
    ld a, (bc)
    ld (hl), a
    add hl, de
    inc bc
    .endm
    ret
    __endasm;
}

volatile uint8_t frames;
uint8_t late;                                   /* the most lines into VBlank that its writes have ended */
static void fill_column(uint8_t *to, uint8_t with) __naked {
    (void)to; (void)with;                       /* DE, A */
    __asm
    ld h, d
    ld l, e
    ld de, #32
    .rept 24                    ; the strip and the rows of the straight line under it
    ld (hl), a
    add hl, de
    .endm
    ret
    __endasm;
}

/* The ball goes with the lines and both its halves together, so it isn't left to the copy that was made before this */
static uint8_t ball_x, ball_y, ball_tile, ring_x, ring_y;
static uint16_t ball_next, ball_color;                     /* with the picture too, or a ball could have two */
#define OAM ((volatile OAM_item_t *)0xFE00u)
static void vblank(void) {
    uint8_t i, bank;
    ++frames;
    if (ready) {
        showing = PAGE(back); SCX_REG = first_x[back]; SCY_REG = first_y[back];
        back ^= 1u;
        OAM[0].y = OAM[1].y = shadow_OAM[0].y = shadow_OAM[1].y = ball_y;
        OAM[0].x = shadow_OAM[0].x = ball_x; OAM[1].x = shadow_OAM[1].x = ball_x + 8u;
        OAM[0].tile = shadow_OAM[0].tile = ball_tile; OAM[1].tile = shadow_OAM[1].tile = ball_tile + 2u;
        OAM[2].y = OAM[3].y = shadow_OAM[2].y = shadow_OAM[3].y = ring_y;
        OAM[2].x = shadow_OAM[2].x = ring_x; OAM[3].x = shadow_OAM[3].x = ring_x + 8u;
        if (color) {
            OCPS_REG = 0x80u | 6u; OCPD_REG = (uint8_t)ball_color; OCPD_REG = (uint8_t)(ball_color >> 8u);
            if (shades_at != 0xFFu) set_bkg_palette(shades_at, 1u, shades);
        } else BGP_REG = dmg_shades;
        /* As much as fits before the picture starts; the rest waits for the next frame, and its column with it */
        bank = _current_bank;
        SWITCH_ROM(ART_BANK);
        while (tile_count && (uint8_t)(LY_REG - 144u) < 8u) { --tile_count; copy_tile(tile_to[tile_count], tile_from[tile_count]); }
        SWITCH_ROM(bank);
        if (!tile_count && column != 0xFFu && (uint8_t)(LY_REG - 144u) < 8u) {
            copy_column((uint8_t *)0x9800u + column, column_map);
            if (color) {
                VBK_REG = 1u;
                fill_column((uint8_t *)0x9800u + column, column_color);
                VBK_REG = 0u;
            }
            column = 0xFFu;
        }
        ready = 0u;
    } else { i = back ^ 1u; SCX_REG = first_x[i]; SCY_REG = first_y[i]; }
    i = LY_REG; i = i < 144u ? i + 10u : i - 144u;
    if (i > late) late = i;
    enable_interrupts();                        /* the lines go on under the music */
    music_tick();
}

/* ------------------------------------------------ the strip */
#define STRAIGHT 48u                            /* how far below its place in the strip the map has a straight line */
#define AHEAD 31u                               /* columns kept loaded: the screen's 21, and 10 beside it */
uint8_t strip_way;
static uint16_t held[SLOTS];                    /* the tile in each place, plus one */
static uint8_t has[32];                         /* the column in each column of the map, plus one */
uint8_t who_quiet, band_gone;
void strip_redo(uint8_t w, uint8_t from, uint8_t to) NONBANKED {
    uint8_t c = (w << 5u) + from;
    for (; from != to; ++from, ++c) if (has[from] == c + 1u) has[from] = 0u;
}

static uint8_t *place_of(uint8_t slot) { return (uint8_t *)((slot & 0x80u ? 0x8000u : 0x9000u) + ((uint16_t)slot << 4u)); }

/* Loads what is missing of a column, up to `most` tiles, and says how many. Afterwards the column may be shown. */
static uint8_t load_tiles(uint8_t c, uint8_t most) {
    uint8_t bank = _current_bank, n, slot, done = 0u;
    uint16_t tile;
    const uint8_t *p;
    SWITCH_ROM(LIST_BANK);
    p = art_lists + art_starts[c];
    for (n = *p++; n; --n) {
        slot = *p++; tile = *p++; tile |= (uint16_t)*p++ << 8u;
        if (held[slot] == tile + 1u) continue;
        if (done == most) { done = 0xFFu; break; }
        held[slot] = tile + 1u;
        tile_to[done] = place_of(slot); tile_from[done] = art_tiles + (tile << 4u);
        ++done;
    }
    SWITCH_ROM(bank);
    return done;
}

static uint8_t wrap(int16_t c) { return (uint8_t)(c < 0 ? c + (int16_t)COLUMNS : c >= (int16_t)COLUMNS ? c - (int16_t)COLUMNS : c); }
static uint8_t slots_of(uint8_t w) { return w == WORDS - 1u ? 4u : (w & 1u) << 1u; }

/* The word whose ground a column has: the edge between two is in the middle of the space between them */
static uint8_t word_of(uint8_t c) { c = wrap((int16_t)c + 6); return c >> 5u; }

static void prepare_column(uint8_t c) {
    uint8_t bank = _current_bank;
    uint8_t w = word_of(c), at = c & 31u;
    column_color = slots_of(w);
    if (w == W_WHO && who_quiet & (at < 8u ? 1u : at < 14u ? 2u : 4u)) ++column_color;
    SWITCH_ROM(ART_BANK);
    memcpy(column_map, w == W_BAND && at < 20u && band_gone & (at < 5u ? 1u : at < 10u ? 2u : at < 15u ? 4u : 8u) ? art_plain : art_map + (uint16_t)c * 18u, 18u);
    SWITCH_ROM(bank);
    column = c & 31u;
    has[column] = c + 1u;
}

void strip_look(uint16_t x) NONBANKED {
    uint8_t c = (uint8_t)(x >> 3u), i, k, n;
    if (ready || tile_count || column != 0xFFu) return;
    /* The screen first, then what is beside it */
    for (i = 0u; i != AHEAD; ++i) {
        k = i < 21u || strip_way == 1u || (!strip_way && i < 26u) ? i : strip_way ? 20u - i : 25u - i;
        k = wrap((int16_t)c + (int8_t)k);
        if (has[k & 31u] == k + 1u) continue;
        n = load_tiles(k, color ? TILES * 2u : TILES);
        if (n == 0xFFu) { tile_count = color ? TILES * 2u : TILES; return; }
        tile_count = n;
        prepare_column(k);
        return;
    }
}

uint8_t strip_ready(uint16_t x) NONBANKED {
    uint8_t c = (uint8_t)(x >> 3u), n = 21u;
    const uint8_t *p;
    if (tile_count || column != 0xFFu) return 0u;
    do {
        p = has + (c & 31u);
        if (++c != *p) return 0u;               /* has[] is a column plus one */
        if (c == COLUMNS) c = 0u;
    } while (--n);
    return 1u;
}

void strip_load(uint16_t x) NONBANKED {
    uint8_t i, n, bank = _current_bank;
    for (i = 0u; i != AHEAD; ++i) {
        strip_look(x);
        while (tile_count || column != 0xFFu) {
            SWITCH_ROM(ART_BANK);
            for (n = 0u; n != tile_count; ++n) memcpy(tile_to[n], tile_from[n], 16u);
            SWITCH_ROM(bank);
            tile_count = 0u;
            if (column != 0xFFu) {
                set_bkg_tiles(column, 0u, 1u, 18u, column_map);
                if (color) { VBK_REG = 1u; fill_bkg_rect(column, 0u, 1u, 24u, column_color); VBK_REG = 0u; }
                column = 0xFFu;
                break;
            }
            strip_look(x);
        }
    }
}

/* ------------------------------------------------ the bend */
/* These three fill a page from its registers' worth of numbers, because C takes a third of a frame for it on the original */
static uint16_t from, by;                       /* 8.8 */
static uint8_t page, line;

static void fill_same(void) __naked {           /* 144 lines of the high byte of `from` */
    __asm
    ld a, (_page)
    ld h, a
    ld l, #0
    ld a, (_from + 1)
    ld b, #18
00001$:
    .rept 8
    ld (hl+), a
    .endm
    dec b
    jr nz, 00001$
    ret
    __endasm;
}
static void fill_lean(void) __naked {           /* 144 lines of the high byte of a number that grows by `by` */
    __asm
    ld a, (_page)
    ld b, a
    ld c, #0
    ld hl, #_by
    ld a, (hl+)
    ld d, (hl)
    ld e, a
    ld hl, #_from
    ld a, (hl+)
    ld h, (hl)
    ld l, a
00001$:
    .rept 8
    ld a, h
    ld (bc), a
    inc c
    add hl, de
    .endm
    ld a, c
    cp a, #144
    jr nz, 00001$
    ret
    __endasm;
}
/* From the line above the ground up to the top of the picture: SCY that shows line `from` of the strip, `by` less for
 * each line, until its top, and from there on its empty top line. Leaves the first line's own SCY in `line`. */
static void fill_up(void) __naked {
    __asm
    ld a, (_page)
    ld b, a
    ld c, #(122 - 1)            ; GROUND_LINE - 1, the entry for the line on the ground
    ld hl, #_by                 ; DE = -by, and not with INC DE: it often is 0xFExx, and on the original Game Boy an INC
    xor a, a                    ; of that while the picture is drawn spoils the sprites
    sub a, (hl)
    ld e, a
    inc hl
    ld a, #0
    sbc a, (hl)
    ld d, a
    ld hl, #_from
    ld a, (hl+)
    ld h, (hl)
    ld l, a
00001$:
    ld a, h
    scf
    sbc a, c                    ; the line of the strip less the line of the screen, which is C + 1
    ld (bc), a
    add hl, de
    jr nc, 00002$               ; past the top of the strip
    dec c
    bit 7, c
    jr z, 00001$
    ld a, h                     ; the first line of the screen still shows the word
    ld (_line), a
    ret
00002$:
    ld a, c                     ; C + 1 was the last line of it, and C is the first that is empty
    or a, a
    jr z, 00004$
    cpl
    inc a
00003$:
    dec c
    ld (bc), a
    inc a
    jr nz, 00003$
00004$:
    xor a, a
    ld (_line), a
    ret
    __endasm;
}

static uint16_t steps[96];                      /* 64 * 256 / height, for heights 0 to 95 */

void bend(uint8_t x, uint8_t height, int16_t lean) NONBANKED {
    static uint8_t last_height[2], last_x[2]; static int16_t last_lean[2] = { 1, 1 };         /* not what any frame has */
    uint8_t n, *to;
    while (ready) ;                             /* first: it changes which pair is worked on */
    page = PAGE(back);
    if (last_x[back] != x || last_lean[back] != lean) {
        last_x[back] = x; last_lean[back] = lean;
        from = ((uint16_t)x << 8u) + 128u + lean * 60;
        first_x[back] = (uint8_t)(from >> 8u);
        if (lean) { from -= lean; by = -lean; fill_lean(); } else fill_same();
    }
    if (last_height[back] != height + 1u) {     /* zero is no height yet */
        n = last_height[back]; last_height[back] = height + 1u;
        to = line_pages[(uint8_t)((back << 1u) | 1u)];
        ++page;
        from = (uint16_t)GROUND_LINE << 8u | 128u; by = steps[height];
        fill_up();
        first_y[back] = line;
        /* A word that lies down is the straight line that waits below the strip, without the gaps between its letters */
        if (!height) memset(to + 112u, STRAIGHT, 32u);
        else if (n <= 1u) memset(to + GROUND_LINE, 0, 144u - GROUND_LINE);
    }
}

/* ------------------------------------------------ colors and the ball */
void colors_of(uint8_t w) NONBANKED {
    uint8_t bank = _current_bank;
    word = w; slots = slots_of(w);
    if (color) {
        SWITCH_ROM(ART_BANK);
        ball_next = art_colors[(uint16_t)w * COLORS_OF_A_WORD + 1u];
        SWITCH_ROM(bank);
    }
}

static const uint8_t dmg_glow[GLOWS] = { 1u, 1u, 2u, 2u, 3u, 3u, 3u, 3u };

void ball_at(uint8_t x, uint8_t y, uint8_t size) NONBANKED { ball_x = x; ball_y = y + 8u; ball_tile = size << 2u; }
void ring_at(uint8_t x, uint8_t y) NONBANKED { ring_x = x; ring_y = y + 8u; }

void screen_show(void) NONBANKED {
    const uint16_t *c;
    uint8_t bank = _current_bank;
    if (color) {
        SWITCH_ROM(ART_BANK);
        c = art_colors + (uint16_t)word * COLORS_OF_A_WORD;
        shades[0] = *c; c += 2u;
        shades[1] = c[glow[0]]; c += GLOWS;
        shades[2] = c[glow[1]]; c += GLOWS;
        shades[3] = c[glow[2]];
        shades_at = slots;
        ball_color = ball_next;
        SWITCH_ROM(bank);
    } else dmg_shades = (uint8_t)(dmg_glow[glow[0]] << 2u | dmg_glow[glow[1]] << 4u | dmg_glow[glow[2]] << 6u);
    ready = 1u;
}

/* Every word's quiet colors at once, so that a word looks right before the ball gets there */
static void all_colors(void) {
    uint8_t w, bank = _current_bank;
    uint16_t c[4]; const uint16_t *from;
    SWITCH_ROM(ART_BANK);
    for (w = 0u; w != 3u; ++w) {
        from = art_colors + (uint16_t)(w == 2u ? WORDS - 1u : w) * COLORS_OF_A_WORD;
        c[0] = from[0]; c[1] = from[2u + GLOWS / 2u]; c[2] = from[2u + GLOWS + GLOWS / 2u]; c[3] = from[2u + 2u * GLOWS + GLOWS / 2u];
        set_bkg_palette(w << 1u, 1u, c);
    }
    SWITCH_ROM(bank);
}
void colors_wait(uint8_t w) NONBANKED {         /* the word that comes next, dim */
    uint8_t bank = _current_bank, i;
    const uint16_t *from;
    uint16_t c[4];
    if (!color) return;
    SWITCH_ROM(ART_BANK);
    from = art_colors + (uint16_t)w * COLORS_OF_A_WORD;
    c[0] = from[0]; for (i = 0u; i != 3u; ++i) c[i + 1u] = from[(uint8_t)(2u + i * GLOWS + 2u)];
    SWITCH_ROM(bank);
    set_bkg_palette(slots_of(w), 1u, c);
    if (w != W_WHO) return;
    SWITCH_ROM(ART_BANK);                       /* and a letter that listens */
    for (i = 0u; i != 3u; ++i) c[i + 1u] = from[(uint8_t)(2u + i * GLOWS)];
    SWITCH_ROM(bank);
    set_bkg_palette(slots_of(w) + 1u, 1u, c);
}

void screen_start(void) NONBANKED {
    uint8_t i, n, slot, bank = _current_bank;
    uint16_t tile;
    const uint8_t *p;
    color = _cpu == CGB_TYPE;
    if (color) { cpu_fast(); all_colors(); }
    BGP_REG = 0xE4u; OBP0_REG = 0xFFu;
    LCDC_REG = LCDCF_OFF | LCDCF_BG8800 | LCDCF_BG9800 | LCDCF_BGON | LCDCF_OBJ16 | LCDCF_OBJON;
    SWITCH_ROM(ART_BANK);
    memcpy((uint8_t *)0x8000u, art_ball, 320u);
    SWITCH_ROM(LIST_BANK);
    p = art_always;
    for (n = *p++; n; --n) {
        slot = *p++; tile = *p++; tile |= (uint16_t)*p++ << 8u;
        held[slot] = tile + 1u;
        SWITCH_ROM(ART_BANK);
        memcpy(place_of(slot), art_tiles + (tile << 4u), 16u);
        SWITCH_ROM(LIST_BANK);
    }
    SWITCH_ROM(bank);
    memset((uint8_t *)0x9800u, BLANK, 1024u);
    if (color) { VBK_REG = 1u; memset((uint8_t *)0x9800u, 0u, 1024u); VBK_REG = 0u; }
    SWITCH_ROM(ART_BANK);
    for (i = 14u; i != 18u; ++i) fill_bkg_rect(0u, i + STRAIGHT / 8u, 32u, 1u, art_plain[i]);
    SWITCH_ROM(bank);
    steps[0] = 0xFFFFu;
    for (i = 1u; i != 96u; ++i) steps[i] = 16384u / i;
    for (i = 0u; i != 40u; ++i) shadow_OAM[i].y = 0u;
    for (i = 0u; i != 4u; ++i) shadow_OAM[i].prop = 0u;
    shadow_OAM[2].tile = 16u; shadow_OAM[3].tile = 18u;
    showing = PAGE(0u);
    add_VBL(vblank);
    STAT_REG = STATF_MODE00;
    set_interrupts(VBL_IFLAG | LCD_IFLAG);
}
