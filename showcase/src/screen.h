/* The picture: a strip of words on the background, bent line by line, a ball of two objects, and the stripes' colors. */
#ifndef SCREEN_H
#define SCREEN_H
#include <gb/gb.h>
#include <gb/cgb.h>
#include "art.h"

extern uint8_t color;                   /* a Game Boy Color */
extern volatile uint8_t frames;         /* since the start */

void screen_start(void) NONBANKED;
void screen_show(void) NONBANKED;       /* the lines and colors set since the last one appear together at the next frame */

/* The strip. It is looked at from `x`, in pixels, and what comes near it is loaded a little every frame. */
void strip_look(uint16_t x) NONBANKED;
extern uint8_t strip_way;               /* 1 to the right, 2 to the left, 0 when it leans and needs some of both sides */
uint8_t strip_ready(uint16_t x) NONBANKED;      /* 1 when all of the screen at x is loaded */
void strip_load(uint16_t x) NONBANKED;          /* loads all of it at once, with the display off */

extern uint8_t who_quiet;               /* a bit for each letter of `who` that only listens */
extern uint8_t band_gone;               /* a bit for each letter of `band` that is not there */
void strip_redo(uint8_t word, uint8_t from, uint8_t to) NONBANKED;     /* draws a word's columns again, one a frame */

/* The bend of this frame. The height of the word is in 64ths, lean in 256ths of a pixel a line, to the right going up. */
void bend(uint8_t x, uint8_t height, int16_t lean) NONBANKED;

void colors_of(uint8_t word) NONBANKED;         /* the word whose stripes glow */
void colors_wait(uint8_t word) NONBANKED;       /* sets a word's palettes before it comes into the picture */
extern uint8_t glow[3];                         /* 0 to GLOWS - 1 for each stripe */
void ball_at(uint8_t x, uint8_t y, uint8_t size) NONBANKED;
void ring_at(uint8_t x, uint8_t y) NONBANKED;   /* the one that chases the ball; away at 200, 200 */
#endif
