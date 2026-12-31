/* One line runs through the cartridge and draws a word for each kind of change in the music. The player is the ball. It
 * hops on the beat whatever happens, so everything it lands on is in time.
 *
 * LEFT and RIGHT steer it, and over the edge of the screen lies the next word. A makes the next hop a high one. B is a
 * noise over the music. UP and DOWN change the band's style. Left alone, the cartridge plays itself. */
#include <gb/gb.h>
#include "screen.h"
#include "music.h"

#define TWO_BARS 31u
#define HALF 7u
#define TALL 64u                        /* a word at its own height */
#define FLOOR (GROUND_LINE - 13u)       /* the ball's middle, when it lies on the line */
#define LEFT_EDGE 6
#define RIGHT_EDGE 155
#define HIGH 60u                        /* a high hop, or as high as the screen has room for */
#define NOWHERE 200u

static const uint8_t place_of[WORDS] = { PLAY_LINE, PLAY_LINE, PLAY_NEAR, PLAY_CHASE, PLAY_MARKS, PLAY_BAND, PLAY_LINE };

static uint8_t word, pad, pressed;
/* The way to the next word */
static uint8_t going, from_word, began, takes, asked, then, lies, left_at;
static uint16_t camera, way;             /* where the picture is, and 0 to 256 of the way */
/* The word's height and lean, each on a spring: 8.8 */
static int16_t height = TALL << 8u, height_speed, height_goal = TALL << 8u, lean, lean_speed, lean_goal;
/* The ball: where it is, in 16ths of a pixel, and how high it hops this beat */
static int16_t x16 = 151 * 16, speed;
static uint8_t ball_x, ground, hop, high, size, last_beat, hop_at, spot = NOWHERE;
static uint8_t asked_voice, players = BASS, style, distance = 255u;
/* The ring that chases it */
static int16_t ring16; static int8_t ring_speed; static uint8_t ring_x = NOWHERE, ring_y = NOWHERE, chasing, thrown;
/* Playing by itself */
static uint8_t alone, bars, last_bar, rest;
static uint16_t idle;

/* A beat has 28 frames whichever music plays; the height of a hop at each, in 64ths */
static const uint8_t arc[28] = { 0, 9, 17, 24, 31, 38, 43, 48, 52, 56, 59, 61, 63, 64, 64, 64, 63, 61, 59, 56, 52, 48, 43, 38, 31, 24, 17, 9 };
/* 0 to 256 in 65 parts, slow at both ends */
static const uint16_t ease[65] = {
    0, 0, 1, 2, 3, 4, 6, 9, 11, 14, 17, 21, 24, 28, 33, 37, 40, 45, 50, 55, 60, 66, 71, 77, 81, 87, 93, 99, 105, 111, 116, 122,
    128, 134, 140, 145, 151, 157, 163, 169, 175, 179, 185, 190, 196, 201, 206, 211, 216, 219, 223, 228, 232, 235, 239, 242, 245, 247, 250, 252, 253, 254, 255, 256, 256
};


static uint8_t scaled(uint8_t top) {    /* where a height of the word is now */
    uint8_t up = GROUND_LINE - top, h = (uint8_t)(height_goal >> 8u);
    return GROUND_LINE - (uint8_t)(((uint16_t)up * h) >> 6u);
}
static uint8_t hop_height(void) { return (uint8_t)(((uint16_t)hop * arc[hop_at]) >> 6u); }
static uint8_t apart(uint8_t a, uint8_t b) { return a > b ? a - b : b - a; }

/* The spots of a word, where something happens to a ball that lands there: the letters of `who`, the feet of ? ! and the
 * place of the full stop, and the letters of `band` */
static const uint8_t who_x[3] = { 42u, 96u, 134u }, mark_x[3] = { 32u, 88u, 134u }, band_x[4] = { 29u, 61u, 99u, 132u };
static uint8_t spot_near(uint8_t x) {
    const uint8_t *at; uint8_t i, n = 3u, wide = 15u;
    if (word == W_WHO) { at = who_x; wide = 27u; }
    else if (word == W_MARKS) at = mark_x;
    else if (word == W_BAND) { at = band_x; n = 4u; wide = 18u; }
    else return NOWHERE;
    for (i = 0u; i != n; ++i, ++at) if (apart(x, *at) < wide) return i;
    return NOWHERE;
}
static uint8_t spot_x(uint8_t which) { return (word == W_WHO ? who_x : word == W_MARKS ? mark_x : band_x)[which]; }

/* What the ball hops on: its middle, when it lies there */
static uint8_t under(uint8_t x) {
    uint8_t s;
    if (going) return FLOOR;
    switch (word) {
    case W_TITLE: return 78u;
    case W_WHO: return 52u;
    case W_MARKS: return GROUND_LINE - 2u;
    case W_BAND: s = spot_near(x); return s != NOWHERE && !(band_gone & (uint8_t)(1u << s)) ? 52u : FLOOR;
    default: return scaled(46u) - 14u;
    }
}

/* ------------------------------------------------ the ball comes down, on the beat */
static uint8_t high_hop(void) { return ground < HIGH + 8u ? ground - 8u : HIGH; }
static void land(void) {
    uint8_t s, was_high = hop > 30u, still = !speed;
    hop = high ? high_hop() : word == W_MARKS && !going ? 10u : 22u;
    high = 0u;
    if (going || lies) return;
    s = spot_near(ball_x);
    if (word == W_WHO) {
        if (s != NOWHERE && asked_voice != s + 1u) { asked_voice = s + 1u; segwave_ask(SEGWAVE_MELODY, asked_voice, TWO_BARS); }
    } else if (word == W_MARKS && s != NOWHERE && (s != spot || was_high) && !segwave_ending) {
        if (!s) segwave_events = 1u << FOUND;       /* the only event there is */
        else if (s == 1u) music_fanfare = 1u;
        else if (still) SEGWAVE_ASK_ENDING(1u, 240u);
        else s = NOWHERE;                       /* it only passes, and a full stop is for who stops */
    } else if (word == W_BAND && s != NOWHERE && (s != spot || was_high)) {
        uint8_t bit = 1u << s;                  /* a landing calls a player in, and one from high up sends them out */
        if (!(players & bit)) players |= bit; else if (was_high && players != bit) players &= (uint8_t)~bit;
        segwave_ask(SEGWAVE_PLAYERS, players, SEGWAVE_BAR);
    }
    spot = s;
}

/* ------------------------------------------------ from word to word */
static void travel(uint8_t right) {
    if (going) return;
    if (segwave_ending) { then = 1u + right; return; }
    going = right ? 1u : 2u;
    from_word = word;
    word = right ? (word == WORDS - 1u ? 0u : word + 1u) : (word ? word - 1u : WORDS - 1u);
    began = frames; left_at = ball_x; way = 0u;
    takes = music_wait(BEFORE_THE_NEXT_HALF, word == W_TITLE && !color ? 100u : 70u);     /* two lines of letters load slowly */
    asked = 0u; spot = NOWHERE; chasing = 0u; speed = 0;
    height_goal = 0; lean_goal = 0;
    colors_wait(word);
    if (word == W_WHO) { asked_voice = going == 1u ? 1u : 3u; who_quiet = 7u & (uint8_t)~(1u << (asked_voice - 1u)); }
    if (word == W_BAND) { players = BASS; band_gone = 0x0Eu; segwave_ask(SEGWAVE_PLAYERS, BASS, SEGWAVE_BAR); }
    if (word == W_RUN) segwave_ask(SEGWAVE_DANGER, 0u, SEGWAVE_BAR);
    if (word == W_NEAR) { distance = 255u; segwave_ask(SEGWAVE_LAYER, 0u, SEGWAVE_BEAT); }
    if (from_word == W_WHO || from_word == W_ON) segwave_ask(SEGWAVE_MELODY, 0u, SEGWAVE_BAR);
}

static void arrive(void) {
    going = 0u;
    camera = (uint16_t)word << 8u;
    lies = 1u; bars = 0u;
    colors_of(word);
    if (word == W_WHO) segwave_ask(SEGWAVE_MELODY, asked_voice, SEGWAVE_BAR);
    if (word == W_MARKS) spot = spot_near(ball_x);          /* it comes in beside the full stop, and that isn't one */
}

/* What changed in the music since the last picture */
static void follow(void) {
    static uint8_t was_melody, was_players = BASS;
    uint8_t now;
    now = segwave[SEGWAVE_MELODY].now;
    if (now != was_melody) {
        was_melody = now;
        if (word == W_WHO && now) { who_quiet = 7u & ~(1u << (now - 1u)); strip_redo(W_WHO, 0u, 20u); height_speed -= 500; }
    }
    now = segwave[SEGWAVE_PLAYERS].now;
    if (now != was_players) {
        was_players = now;
        band_gone = 0x0Fu & (uint8_t)~now;
        strip_redo(W_BAND, 0u, 20u);
        height_speed -= 600;
    }
}

static void colors(void) {
    static uint8_t wait;
    uint8_t struck, i, least, faded;
    CRITICAL { struck = music_struck; music_struck = 0u; }
    if (struck & 8u) height_speed -= 160;                       /* the kick */
    if (++wait == 4u) wait = 0u;
    for (i = 0u; i != 3u; ++i) {
        least = 2u;
        if (going) least = 1u;
        else if (word == W_NEAR && !i) { least = segwave[SEGWAVE_LAYER].now; if (!least) struck &= ~1u; }
        else if (word == W_RUN && i != 2u) least = segwave[SEGWAVE_DANGER].now > i ? 2u : 0u;
        else if (word == W_BAND && i != 2u) least = segwave[SEGWAVE_PLAYERS].now & (i ? TUNE : CHORDS) ? 2u : 0u;
        if (segwave_ending == SEGWAVE_ENDED) least = 0u;
        faded = glow[i];
        if (struck & 1u) glow[i] = GLOWS - 1u;
        else if (!wait && faded > least) glow[i] = faded - 1u;
        else if (faded < least) glow[i] = least;
        struck >>= 1u;
    }
}

/* ------------------------------------------------ the ring that chases the ball through `run` */
static void chase(void) {
    static uint8_t danger;
    uint8_t far, x;
    if (word != W_RUN || going || lies) { ring_x = ring_y = NOWHERE; return; }
    if (!chasing) { chasing = 1u; thrown = 60u; danger = 0u; ring_speed = 0; ring16 = ball_x < 80u ? 176 * 16 : -16 * 16; }
    x = ring16 < 0 ? 0u : ring16 > 160 * 16 ? 160u : (uint8_t)(ring16 >> 4);
    far = apart(x, ball_x);
    if (thrown) {                                               /* it was thrown off, and waits outside */
        --thrown;
        if (ring16 > -16 * 16 && ring16 < 176 * 16) ring16 += x < ball_x ? -48 : 48;
        far = 255u;
    } else {
        if (x < ball_x) { if (ring_speed < 12) ++ring_speed; } else if (ring_speed > -12) --ring_speed;      /* it can't turn at once */
        ring16 += ring_speed;
        if (far < 12u && apart(ring_y, (uint8_t)(ground - hop_height())) < 13u) {
            music_boing = 0x20u; height_speed -= 1600; thrown = 100u; ring_speed = 0;
        }
    }
    ring_y = under(x) - (arc[hop_at < 14u ? hop_at + 14u : hop_at - 14u] >> 3u);      /* it hops between the beats */
    ring_x = (uint8_t)(ring16 >> 4);
    x = far < 34u ? 3u : far < 62u ? 2u : far < 96u ? 1u : 0u;
    if (x < danger && far < 40u + (uint8_t)(3u - danger) * 30u) x = danger;             /* a little further before it calms down */
    if (x != danger) { danger = x; segwave_ask(SEGWAVE_DANGER, x, HALF); }
    lean_goal = segwave[SEGWAVE_DANGER].now * 38;
    if ((ring16 >> 4) > (int16_t)ball_x) lean_goal = -lean_goal;                       /* away from it */
}

/* ------------------------------------------------ with nobody at the buttons: what a player would press */
static uint8_t by_itself(void) {
    static uint8_t jumped, over;
    static const uint8_t near_way[10] = { 24u, 40u, 56u, 80u, 80u, 80u, 100u, 124u, 140u, 255u };
    uint8_t bar = music_step >> 4u, new_bar = bar != last_bar, x;
    if (new_bar) {
        last_bar = bar;
        if (!going) ++bars;
        if (word == W_ON && !going && !bar) segwave_ask(SEGWAVE_MELODY, (segwave[SEGWAVE_MELODY].now + 1u) & 3u, SEGWAVE_PHRASE);
        if (word == W_ON && !pad && bars > 1u) alone = 1u;
    }
    if (!alone || going || lies) return 0u;
    if (music_stopped == 1u) return ++rest == 150u ? J_A : 0u;   /* the full stop is over */
    rest = 0u;
    if (segwave_ending) return 0u;
    x = 255u;                                                   /* to the next word */
    switch (word) {
    case W_TITLE: if (bars < 8u) return 0u; break;
    case W_WHO: if (bars < 14u) x = who_x[bars < 5u ? 0u : bars < 9u ? 1u : 2u]; break;
    case W_NEAR: if (bars < 10u) x = near_way[bars]; break;
    case W_RUN:
        if (bars >= 14u) break;
        x = ring16 < 0 ? 0u : (uint8_t)(ring16 >> 4);
        if (jumped) {                                           /* wait for the high hop, then over the ring with it */
            --jumped;
            if (hop < 31u && jumped < 24u) jumped = 0u;
            if (hop < 31u) return 0u;
            x = over ? 24u : 136u;
        } else if (bars < 10u && !thrown && apart(x, ball_x) < 46u) { jumped = 52u; over = ball_x > x; return J_A; }
        else x = 80u;                                           /* and in the end it is caught */
        break;
    case W_MARKS: if (bars < 13u) x = mark_x[bars < 3u ? 0u : bars < 6u ? 1u : 2u]; break;
    case W_BAND:
        if (new_bar && (bars == 10u || bars == 17u)) return J_UP;
        if (new_bar && (bars == 13u || bars == 15u)) return J_A;        /* the chords go, and come back */
        if (bars < 21u) x = band_x[bars < 2u ? 0u : bars < 4u ? 3u : bars < 6u ? 2u : bars < 8u ? 1u : bars < 12u ? 2u : 1u];
        break;
    default: if (bars < 12u) x = (music_step >> 2u) & 1u ? 43u : 117u;
    }
    return x > ball_x + 3u || x == 255u ? J_RIGHT : ball_x > x + 3u ? J_LEFT : 0u;
}

/* ------------------------------------------------ the buttons */
static void steer(void) {
    uint8_t s;
    int16_t goal = 0;
    if (going) {                                                /* it crosses the picture while the line goes by */
        x16 = going == 1u ? ((int16_t)left_at << 4) - (int16_t)((way * (uint16_t)(left_at - 14u)) >> 4u)
                          : ((int16_t)left_at << 4) + (int16_t)((way * (uint16_t)(146u - left_at)) >> 4u);
        ball_x = (uint8_t)(x16 >> 4);
        return;
    }
    if (segwave_ending >= SEGWAVE_PLAYING) {                    /* a full stop doesn't move, until somebody moves it */
        speed = 0;
        if (pressed & (J_LEFT | J_RIGHT) || (music_stopped == 1u && pressed & (J_A | J_START))) { music_stopped = 2u; last_beat = 0u; spot = 2u; }
        return;
    }
    if (pressed & (J_A | J_START)) { if (hop_at < 8u && last_beat == music_step >> 2u) hop = high_hop(); else high = 1u; }
    if (pad & J_RIGHT) goal = 28; else if (pad & J_LEFT) goal = -28;
    else if ((s = spot_near(ball_x)) != NOWHERE) {              /* let go near a spot, it finds the middle */
        s = spot_x(s);
        goal = s > ball_x + 1u ? 10 : ball_x > s + 1u ? -10 : 0;
    }
    speed += (goal - speed) / 4;
    if (goal > speed) ++speed; else if (goal < speed) --speed;
    x16 += speed;
    if (x16 > RIGHT_EDGE * 16) { x16 = RIGHT_EDGE * 16; if (pad & J_RIGHT) travel(1u); }
    else if (x16 < LEFT_EDGE * 16) { x16 = LEFT_EDGE * 16; if (pad & J_LEFT) travel(0u); }
    ball_x = (uint8_t)(x16 >> 4);
    if (word == W_BAND && pressed & (J_UP | J_DOWN)) {
        if (pressed & J_UP) style = style == 4u ? 0u : style + 1u; else style = style ? style - 1u : 4u;
        segwave_ask(SEGWAVE_STYLE, style, SEGWAVE_BAR);
    }
}

void main(void) {
    uint8_t beat, at, step, i;
    screen_start();
    colors_wait(0u); colors_wait(1u); colors_wait(W_ON);
    colors_of(0u);
    strip_load(0u);
    word = W_TITLE; ball_x = 151u; ground = 78u; size = 3u; hop = 22u;
    ring_at(NOWHERE, NOWHERE);
    for (i = 0u; i != 2u; ++i) { bend(0u, TALL, 0); ball_at(ball_x, ground, size); screen_show(); if (!i) { LCDC_REG |= LCDCF_ON; } }
    segwave_ask(SEGWAVE_VOICES, 3u, SEGWAVE_BEAT); segwave_ask(SEGWAVE_PLAYERS, BASS, SEGWAVE_BEAT);
    music_start(PLAY_LINE);
    enable_interrupts();
    for (;;) {
        i = pad; pad = joypad();
        if (pad) { idle = 0u; if (alone) { alone = 0u; pressed = 0u; } }
        else if (!alone && ++idle == 2400u) { alone = 1u; bars = 0u; }
        at = by_itself();
        if (alone) pad = at;
        pressed = pad & (uint8_t)~i;
        if (pressed & J_B) { music_boing = 0x80u; height_speed += 500; }
        steer();
        if (then) {
            if (segwave_ending) music_stopped = 2u; else { i = then - 1u; then = 0u; travel(i); }
        }
        follow();

        if (lies && !going && strip_ready(camera)) {
            lies = 0u;
            height_goal = word == W_RUN || word == W_ON ? 50 << 8u : TALL << 8u;    /* those two leave room for a high hop */
            height_speed = word == W_TITLE ? 0 : 700;                               /* the title reaches up to the edge */
        }

        /* The way from the ball to the middle of the picture is how far away the song's harp is */
        size = 3u;
        if (word == W_NEAR && !going && !lies) {
            i = apart(ball_x, 80u);
            distance = i < 10u ? 0u : i > 72u ? 255u : (uint8_t)(i - 9u) << 2u;
            segwave_near(SEGWAVE_LAYER, distance);
            height_goal = (int16_t)(TALL - (distance >> 3u) - (distance >> 4u)) << 8u;
            size = distance < 50u ? 3u : distance < 120u ? 2u : distance < 190u ? 1u : 0u;
        }

        /* On the way */
        if (going) {
            at = frames - began;
            if (at >= takes) arrive();
            else {
                if (takes - at < 50u && !asked) { asked = 1u; SEGWAVE_ASK(SEGWAVE_PLACE, place_of[word], BEFORE_THE_NEXT_HALF); }
                way = ease[(uint8_t)(((uint16_t)at << 6u) / takes)];
                camera = (uint16_t)from_word << 8u;
                if (going == 1u) camera += way; else camera -= way;
                if (camera >= 0xF000u) camera += (uint16_t)COLUMNS << 3u;
                else if (camera >= (uint16_t)COLUMNS << 3u) camera -= (uint16_t)COLUMNS << 3u;
                if (way > 128u) colors_of(word);
            }
        }

        do { step = music_step; at = music_frame; } while (step != music_step);     /* the interrupt moves both */
        i = step & 3u;                          /* the frame of the beat */
        at += music_place == PLAY_BAND ? (i ? (i << 3u) - (i & 2u) : 0u) : (i << 3u) - i;
        if (at > 27u) at = 27u;
        beat = step >> 2u;
        if (segwave_ending >= SEGWAVE_PLAYING) {        /* no beat any more: it comes down and stays, as the full stop */
            if (hop_at != 0u) at = hop_at == 27u ? 0u : hop_at + 1u; else { at = 0u; hop = 0u; }
        } else if (beat != last_beat) { last_beat = beat; land(); }
        hop_at = at;
        i = under(ball_x);                      /* from one ground to another in a few frames */
        if (i > ground) ground += (uint8_t)(i - ground + 3u) >> 2u; else ground -= (uint8_t)(ground - i + 3u) >> 2u;
        chase();

        height_speed += (height_goal - height) >> 3u; height_speed -= height_speed >> 2u; height += height_speed;
        if (height > 95 << 8u) height = 95 << 8u; else if (height < 0) height = 0;
        lean_speed += (lean_goal - lean) >> 3u; lean_speed -= lean_speed >> 2u; lean += lean_speed;
        if (!lean_goal && lean < 8 && lean > -8) { lean = 0; lean_speed = 0; }          /* or it would lean by a pixel for ever */
        colors();

        if (lean_goal || lean > 30 || lean < -30) strip_way = 0u; else if (going) strip_way = going; else if (!strip_way) strip_way = 1u;
        i = (uint8_t)((uint16_t)height >> 8u);
        bend((uint8_t)camera, i < 4u ? 0u : i, lean);
        ball_at(ball_x, ground - hop_height(), size);           /* now that the last picture is out */
        ring_at(ring_x, ring_y);
        strip_look(camera);
        screen_show();
    }
}
