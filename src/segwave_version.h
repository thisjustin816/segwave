/* SegWave's version, which every ROM that uses it carries (docs/marker.md). A change that a game could notice raises one
 * of the two numbers. */
#ifndef SEGWAVE_VERSION_H
#define SEGWAVE_VERSION_H
#define SEGWAVE_MAJOR 0u
#define SEGWAVE_MINOR 2u
#define SEGWAVE_MARKER { 0xD3u, 0x53u, 0xEBu, 0x57u, 0xFCu, 0xEDu, SEGWAVE_MAJOR, SEGWAVE_MINOR }
#endif
