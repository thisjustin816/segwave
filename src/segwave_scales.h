/* SegWave's five scales, sixteen keys each from C3 up, and a bass line for each. A key is an index, so a phrase
 * written once as keys sounds right in every scale. The file is only tables: include it in the .c file that reads them,
 * which keeps them in its bank. */
#ifndef SEGWAVE_SCALES_H
#define SEGWAVE_SCALES_H
#include <stdint.h>

#define SEGWAVE_PENTATONIC 0u
#define SEGWAVE_MAJOR_SCALE 1u
#define SEGWAVE_MINOR_SCALE 2u
#define SEGWAVE_DORIAN 3u
#define SEGWAVE_BLUES 4u
#define SEGWAVE_SCALES 5u

/* The keys as pulse periods, 2048 - 131072 / Hz. */
static const uint16_t segwave_keys[SEGWAVE_SCALES][16u] = {
    { 1046u, 1155u, 1253u, 1379u, 1452u, 1547u, 1602u, 1650u, 1714u, 1750u, 1798u, 1825u, 1849u, 1881u, 1899u, 1923u },
    { 1046u, 1155u, 1253u, 1297u, 1379u, 1452u, 1517u, 1547u, 1602u, 1650u, 1673u, 1714u, 1750u, 1783u, 1798u, 1825u },
    { 1046u, 1155u, 1205u, 1297u, 1379u, 1417u, 1486u, 1547u, 1602u, 1627u, 1673u, 1714u, 1732u, 1767u, 1798u, 1825u },
    { 1046u, 1155u, 1205u, 1297u, 1379u, 1452u, 1486u, 1547u, 1602u, 1627u, 1673u, 1714u, 1750u, 1767u, 1798u, 1825u },
    { 1046u, 1205u, 1297u, 1339u, 1379u, 1486u, 1547u, 1627u, 1673u, 1694u, 1714u, 1767u, 1798u, 1837u, 1860u, 1871u }
};
/* Which key is C4. */
static const uint8_t segwave_c4[SEGWAVE_SCALES] = { 5u, 7u, 7u, 7u, 6u };
/* A key for each of 16 bars, up or down from C4: the roots of a loop that ends where it can start again. */
static const int8_t segwave_bass_lines[SEGWAVE_SCALES][16u] = {
    /* Pentatonic: C G A E | C G D G | A E C D | C G D C */
    { 0, -2, -1, -3, 0, -2, 1, -2, -1, -3, 0, 1, 0, -2, 1, 0 },
    /* Major: C E F G | A F C G | F G E A | F G C C */
    { 0, -5, -4, -3, -2, -4, 0, -3, -4, -3, -5, -2, -4, -3, 0, 0 },
    /* Minor: C Bb Ab G | C F Ab Bb | Ab Eb F G | C Bb G C */
    { 0, -1, -2, -3, 0, -4, -2, -1, -2, -5, -4, -3, 0, -1, -3, 0 },
    /* Dorian: C F C Bb | C F G F | Eb F C Bb | C F Bb C */
    { 0, -4, 0, -1, 0, -4, -3, -4, -5, -4, 0, -1, 0, -4, -1, 0 },
    /* Blues: C F C C | F F C C | G F C G | C F G C */
    { 0, -4, 0, 0, -4, -4, 0, 0, -2, -4, 0, -2, 0, -4, -2, 0 }
};
#endif
