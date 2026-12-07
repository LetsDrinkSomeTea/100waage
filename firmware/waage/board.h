#pragma once

// ── Pinbelegung Rev. 2 (pcb/, ESP32-C3-MINI-1) ────────────────────────────────
// Die alten Waagen (ESP32-C3 Super Mini, ein Taster) laufen mit Branch v1.

namespace pins {

constexpr int OLED_SDA = 8;
constexpr int OLED_SCL = 9;
constexpr int HX_DAT = 7;
constexpr int HX_CLK = 6;   // im Deep-Sleep per GPIO-Hold high (HX711 aus)
constexpr int KEY_L = 5;    // TTP223 links, aktiv high, Wake-up
constexpr int KEY_R = 1;    // TTP223 rechts, aktiv high, Wake-up
constexpr int BATT_ADC = 0; // Spannungsteiler 470k/470k
constexpr int CHRG = 3;     // TP4056 CHRG ueber Teiler, low = laedt
constexpr int STDBY = 20;   // TP4056 STDBY ueber Teiler, low = voll
constexpr int LED_EN = 4;   // high = WS2812-Versorgung an (NPN Q7, R31 haelt aus)
constexpr int LED_DIN = 2;  // WS2812-Daten ueber Pegelwandler U8 (Strapping, R19 high)
constexpr int BUZZER = 10;  // high = an (NPN), passiver Buzzer: PWM

} // namespace pins
