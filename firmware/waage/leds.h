#pragma once
#include "led_core.h"

// ── WS2812 ────────────────────────────────────────────────────────────────────
// Versorgung per P-FET (LED_EN low = an), Daten per RMT.

void leds_begin();
// Zeigt das Frame (sendet nur bei Aenderung)
void leds_show(const led::Frame &f);
// Versorgung aus, Datenleitung low (vor dem Deep-Sleep)
void leds_off();
