#pragma once
#include "sound_core.h"
#include <stdint.h>

// ── Buzzer (passiv, PWM per LEDC) ─────────────────────────────────────────────
// level: 0 aus, 1 leise, 2 laut (cfg::soundLevel); mask: cfg::SND_*. Ein
// Ereignis klingt nur, wenn sein Bit gesetzt ist.

void buzzer_begin(uint8_t level, uint8_t mask);
void buzzer_configure(uint8_t level, uint8_t mask);
void buzzer_play(sound::Cue c, uint32_t now);
void buzzer_poll(uint32_t now);
void buzzer_off();
