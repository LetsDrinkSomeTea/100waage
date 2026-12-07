#pragma once
#include "charge_core.h"
#include <stdint.h>

// ── Ladestatus (TP4056 an CHRG/STDBY) ─────────────────────────────────────────

void charge_begin(uint32_t now);
void charge_poll(uint32_t now);
charge::State charge_state();
uint32_t charge_since(); // seit wann der Zustand gilt
// true einmal nach jedem Wechsel (fuer den Hinweis auf dem Display)
bool charge_takeChanged();
