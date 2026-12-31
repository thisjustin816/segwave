/* The sound registers for the computer: each write is printed with its frame. */
#pragma once
#include <stdint.h>
#include <stdio.h>
extern unsigned host_frame;
struct Register {
    unsigned at;
    void operator=(unsigned v) const { printf("%u %X %u\n", host_frame, at, v & 255u); }
};
struct Registers { unsigned at; Register operator[](unsigned i) const { return Register{at + i}; } };
#define R(name, at) static const Register name{at};
R(NR10_REG, 0xFF10) R(NR11_REG, 0xFF11) R(NR12_REG, 0xFF12) R(NR13_REG, 0xFF13) R(NR14_REG, 0xFF14)
R(NR21_REG, 0xFF16) R(NR22_REG, 0xFF17) R(NR23_REG, 0xFF18) R(NR24_REG, 0xFF19)
R(NR30_REG, 0xFF1A) R(NR32_REG, 0xFF1C) R(NR33_REG, 0xFF1D) R(NR34_REG, 0xFF1E)
R(NR41_REG, 0xFF20) R(NR42_REG, 0xFF21) R(NR43_REG, 0xFF22) R(NR44_REG, 0xFF23)
static const Registers AUD3WAVE{0xFF30};
#undef R
