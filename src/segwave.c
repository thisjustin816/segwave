#include "segwave.h"

volatile SegwavePart segwave[SEGWAVE_PARTS];
#if SEGWAVE_LEAD
volatile uint8_t segwave_coming;
#endif

/* docs/marker.md. Nothing reads it, so it isn't static, which would let a compiler drop it. It is in this file because
 * the linker leaves out a library's file that nothing calls. */
const uint8_t segwave_marker[8] = SEGWAVE_MARKER;

#ifndef SEGWAVE_NO_ASK
void segwave_ask(uint8_t part, uint8_t value, uint8_t when) SEGWAVE_CALL {
    volatile SegwavePart *p = &segwave[part];
    p->when = SEGWAVE_ANY;
    p->next = value;
    p->when = when;
}
#endif

#ifndef SEGWAVE_NO_NEAR
/* Here and not in the game, so that they are in the bank of the code that reads them. */
static const uint8_t segwave_edges[SEGWAVE_LOUDEST] = { SEGWAVE_EDGES };

void segwave_near(uint8_t part, uint8_t distance) SEGWAVE_CALL {
    volatile SegwavePart *p = &segwave[part];
    uint8_t goal = p->next;
    while (goal != SEGWAVE_LOUDEST && distance < segwave_edges[goal]) ++goal;
    while (goal && distance >= SEGWAVE_MARGIN && (uint8_t)(distance - SEGWAVE_MARGIN) >= segwave_edges[goal - 1u]) --goal;
    p->when = SEGWAVE_ANY;      /* an ask may be waiting for a boundary of its own */
    p->next = goal;
    p->when = SEGWAVE_FADE;
}
#endif

#if SEGWAVE_PARTS == 8
#define PAST_THE_LAST 0u
#else
#define PAST_THE_LAST (1u << SEGWAVE_PARTS)
#endif

uint8_t segwave_step(uint8_t position) SEGWAVE_CALL {
    volatile SegwavePart *p = segwave;
    uint8_t changed = 0u, bit = 1u, now, next;
#if SEGWAVE_LEAD
    uint8_t coming = 0u;
#endif
    do {
        now = p->now;
        next = p->next;
        if (next != now) {
            if (!(position & p->when)) {
#if SEGWAVE_FADES
                if (bit & SEGWAVE_FADES) { if (next > now) next = now + 1u; else next = now - 1u; }
#endif
                p->now = next;
                changed |= bit;
            }
#if SEGWAVE_LEAD
            else if (!((uint8_t)(position + SEGWAVE_LEAD) & p->when)) coming |= bit;
#endif
        }
        ++p;
        bit <<= 1u;
    } while (bit != PAST_THE_LAST);
#if SEGWAVE_LEAD
    if (!(position & (SEGWAVE_LEAD - 1u))) segwave_coming = coming;     /* it holds until the change is due */
#endif
    return changed;
}

void segwave_settle(void) SEGWAVE_CALL {
    volatile SegwavePart *p = segwave;
    uint8_t i = SEGWAVE_PARTS;
    do { p->now = p->next; ++p; } while (--i);
#if SEGWAVE_LEAD
    segwave_coming = 0u;
#endif
}
