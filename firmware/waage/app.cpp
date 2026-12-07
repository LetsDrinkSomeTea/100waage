#include "app.h"
#include "battery.h"
#include "board.h"
#include "buzzer.h"
#include "charge.h"
#include "config.h"
#include "duell.h"
#include "game_core.h"
#include "glass.h"
#include "keys_core.h"
#include "leds.h"
#include "menu_core.h"
#include "power_core.h"
#include "radio.h"
#include "scale.h"
#include "stats.h"
#include "ui.h"
#include "ui_model.h"
#include "version.h"
#include <Arduino.h>
#include <WiFi.h>
#include <Wire.h>
#include <esp_random.h>
#include <esp_sleep.h>
#include <string.h>

// ── Feature-Flags und Pins ────────────────────────────────────────────────────
constexpr bool RESET_CONFIG_ENABLED =
    false; // Werksreset: Taster beim Einschalten 3 s halten

constexpr uint32_t SENSOR_GRACE_MS =
    2000; // so lange nach dem Start keine Fehlermeldung
constexpr uint32_t AP_NAME_TOAST_MS = 3000;
constexpr uint32_t CAL_ERROR_SHOW_MS =
    10000; // Kalibrierfehler so lange zeigen, dann weiter spielen

static game::Game theGame;
static scale::Calibrator cal;
static keys::Pad pad;                // Touch-Tasten links/rechts
static menu::Controller ctl;         // Spiel, Info-Seiten, Menue, Ziel-Editor
static bool powerOffPending = false; // schlafen, sobald beide Tasten frei sind
// fuer Toene bei Wechseln
static game::Screen lastScreen = game::Screen::IdleGame;
static int8_t lastCountdown = -1;
static bool lastLowBatt = false;
static power::SleepPolicy sleepPolicy;
static ui::Model uiModel;
static uint32_t bootAt = 0;
static bool otaActive = false;
static int otaPercent = 0;
static bool calWasActive = false;
static uint32_t calErrorSince = 0;
static bool otaDone = false; // Update erfolgreich, Neustart steht an
// Erfolg der letzten Runde (Rekord, schnellste Zeit) fuer die Anzeige
static stats::Achievement lastAch = stats::Achievement::None;
static uint32_t lastAchSeq = 0;

static uint32_t randomWord(void *) { return esp_random(); }

// Taste beruehrt (TTP223, aktiv high)
static bool keyDown(int pin) { return digitalRead(pin) == HIGH; }

static float stableSpreadFor(const cfg::Config &c) {
  float s = c.tolerance / 5.0f;
  return s > scale::STABLE_SPREAD_MIN_G ? s : scale::STABLE_SPREAD_MIN_G;
}

// Tara-Anforderungen der Spiellogik ausfuehren
static void applyScaleReq(game::ScaleReq r, const cfg::Config &c,
                          uint32_t now) {
  scale::Core &s = scale_core();
  switch (r) {
  case game::ScaleReq::None:
    break;
  case game::ScaleReq::Tare:
    s.startTare(now);
    break;
  case game::ScaleReq::TareEmpty:
    if (s.zeroFromWindow(c.tolerance, s.stableSpread(), now))
      s.markEmpty(); // Glas abgehoben: Waage ist leer
    else
      s.startTare(now);
    break;
  case game::ScaleReq::AutoZero:
    s.zeroFromWindow(c.autoZeroThreshold, c.autoZeroThreshold, now);
    break;
  case game::ScaleReq::NegZero:
    // mit Glas tariert, Glas weg: Waage ist leer (auch nach Start mit Glas)
    if (s.zeroFromWindow(1e9f, s.stableSpread(), now))
      s.markEmpty();
    break;
  }
}

// Einziger Reset: immer mit Tara (Entscheidung 1). Bricht eine laufende
// Kalibrierung ab, damit die Tara sie nicht verfaelscht.
static void resetGame(uint32_t now) {
  if (cal.active())
    cal.cancel(scale_core());
  const cfg::Config &c = config_get();
  theGame.reset(c, now, game::ScaleReq::Tare);
  applyScaleReq(theGame.takeScaleReq(), c, now);
}

// Funk laeuft genau dann, wenn der Duell-Modus aktiv ist oder der AP laeuft.
// Ausschalten verlaesst eine laufende Runde (radio_stop).
static void syncRadio(const cfg::Config &c) {
  bool want = c.scaleMode == cfg::ScaleMode::Duel || radio_apOn();
  if (want && !radio_isOn())
    radio_start();
  else if (!want && radio_isOn())
    radio_stop();
}

bool app_isBusy() {
  return theGame.gameRunning() || theGame.ownRoundOpen() || cal.active() ||
         otaActive;
}

// ── Config ────────────────────────────────────────────────────────────────────

// classicToggle: Wechsel durch Klassik selbst, behaelt den gemerkten Zustand.
// Jede andere Aenderung an Modus, Ziel oder Zufall verwirft ihn.
static ApplyResult applyConfig(cfg::Config next, bool fromWeb,
                               bool classicToggle) {
  ApplyResult r = {};
  r.status = Apply::Ok;
  if (fromWeb) {
    cfg::Error e = cfg::validate(next);
    if (e.field) {
      r.status = Apply::Invalid;
      r.error = e;
      return r;
    }
  }
  const cfg::Config before = config_get();
  if ((cfg::diff(before, next) & cfg::CH_MODE) && fromWeb && app_isBusy()) {
    r.status = Apply::Busy;
    r.error = {"scaleMode", "Spiel läuft – erst Taste drücken"};
    return r;
  }

  uint32_t now = millis();
  uint32_t ch = config_set(next);
  const cfg::Config &c = config_get();
  r.changes = ch;
  if ((ch & cfg::CLASSIC_CHANGES) && !classicToggle)
    config_setClassicBackup({});

  if (ch & cfg::CH_ROTATION)
    ui_setRotation(c.displayRotation);
  if (ch & cfg::CH_GAME) {
    scale_core().setStableSpread(stableSpreadFor(c));
    scale_core().setEmptyTolerance(c.tolerance);
  }
  if (ch & cfg::CH_BATT)
    battery_configure(c.batteryPresent, c.battDividerRatio);
  if (ch & cfg::CH_BUTTON)
    pad.setHoldMs(c.holdMs);
  if (ch & cfg::CH_OUTPUT)
    buzzer_configure(c.soundLevel, c.soundMask);
  if (ch & cfg::CH_SCALE)
    scale_core().setFactor(c.scaleFactor);
  if ((ch & cfg::CH_SSID) && radio_apOn()) {
    uint8_t mac[6];
    char name[cfg::SSID_MAX + 1];
    WiFi.macAddress(mac);
    cfg::effectiveApName(c, mac, name);
    if (strcmp(name, radio_apName()) != 0)
      radio_requestApRestart(1000);
  }
  if (ch & cfg::CH_MODE) {
    resetGame(now); // verlaesst eine Duell-Runde (leave)
    if (radio_isOn())
      duell_flush_burst();
    syncRadio(c);
    r.appliedNow = true;
  } else if (ch & (cfg::CH_GOAL | cfg::CH_RANDOM)) {
    theGame.applyGoalSettings(c, now);
    r.appliedNow =
        cfg::playsGame(c.scaleMode) && theGame.phase() == game::Phase::Idle;
  }
  return r;
}

ApplyResult app_applyConfig(cfg::Config next, bool fromWeb) {
  return applyConfig(next, fromWeb, false);
}

// ── Klassik ───────────────────────────────────────────────────────────────────

// Wirkt wie ein Moduswechsel: eine laufende Runde endet sofort, mit Tara.
static void toggleClassic(uint32_t now) {
  const cfg::Config c = config_get();
  const cfg::ClassicBackup b = config_classicBackup();
  cfg::Config next;
  switch (cfg::classicAction(c, b)) {
  case cfg::ClassicAction::ToClassic:
    config_setClassicBackup(cfg::classicBackup(c)); // zuerst merken
    next = cfg::classic(c);
    break;
  case cfg::ClassicAction::Back:
    next = cfg::restoreClassic(c, b);
    config_setClassicBackup({});
    break;
  case cfg::ClassicAction::Already:
  default:
    uiModel.modeToast("Klassik", cfg::ScaleMode::Game, now);
    return;
  }
  ApplyResult r = applyConfig(next, false, true);
  if (!(r.changes & cfg::CH_MODE))
    resetGame(millis()); // Moduswechsel hat schon zurueckgesetzt
  const cfg::Config &n = config_get();
  if (cfg::isClassic(n))
    uiModel.modeToast("Klassik", n.scaleMode, millis());
  else
    uiModel.modeToast(n.scaleMode, millis());
}

// ── Bedienung ─────────────────────────────────────────────────────────────────

static void nextMode() {
  cfg::Config n = config_get();
  n.scaleMode = cfg::nextMode(n.scaleMode);
  app_applyConfig(n, false);
  uiModel.modeToast(n.scaleMode, millis());
}

static void toggleWifi(uint32_t now) {
  if (radio_apOn()) {
    radio_stopAP();
    syncRadio(config_get()); // Funk bleibt nur im Duell-Modus an
    uiModel.toast("WLAN aus", now);
  } else {
    radio_startAP(config_get());
    uiModel.toast(radio_apName(), millis(), AP_NAME_TOAST_MS);
  }
}

// Glas festlegen: automatisch → jedes Glas der Liste → automatisch
static void nextGlass() {
  const glass::List &l = glass_list();
  const uint16_t cur = theGame.detector().manual();
  uint16_t next = l.count() > 0 ? l.at(0).id : 0;
  if (cur != 0) {
    next = 0;
    for (int i = 0; i + 1 < l.count(); i++)
      if (l.at(i).id == cur)
        next = l.at(i + 1).id;
  }
  app_glassSelect(next);
}

static menu::Ctx menuCtx(const cfg::Config &c) {
  menu::Ctx x = {};
  const game::Phase p = theGame.phase();
  x.idle = (p == game::Phase::Idle || p == game::Phase::Result) &&
           !cal.active() && !otaActive && !otaDone && !powerOffPending;
  x.canPlay = cfg::playsGame(c.scaleMode);
  x.percent = cfg::percentGoal(c);
  x.goal = x.percent ? (float)c.goalPct : c.goal;
  x.goalMin = x.percent ? (float)cfg::GOAL_PCT_MIN : c.tolerance + 1.0f;
  x.goalMax = x.percent ? (float)cfg::GOAL_PCT_MAX : cfg::GOAL_MAX;
  x.hasRecent = stats_tracker().recentCount() > 0;
  x.apOn = radio_apOn();
  x.soundLevel = c.soundLevel;
  x.ledLevel = c.ledLevel;
  return x;
}

static void handleAction(const menu::Action &a, uint32_t now) {
  if (a.suppress)
    pad.suppress();
  cfg::Config n = config_get();
  switch (a.act) {
  case menu::Act::None:
    break;
  case menu::Act::Tare:
    resetGame(now);
    break;
  case menu::Act::NextMode:
    nextMode();
    break;
  case menu::Act::SetGoal:
    if (cfg::percentGoal(n))
      n.goalPct = (uint8_t)(a.value + 0.5f);
    else
      n.goal = a.value;
    app_applyConfig(n, false);
    break;
  case menu::Act::ToggleGoalUnit:
    n.goalPercent = !n.goalPercent;
    app_applyConfig(n, false);
    break;
  case menu::Act::ToggleRandom:
    n.randomModeEnabled = !n.randomModeEnabled;
    app_applyConfig(n, false);
    break;
  case menu::Act::Classic:
    toggleClassic(now);
    break;
  case menu::Act::NextGlass:
    nextGlass();
    break;
  case menu::Act::ToggleWifi:
    toggleWifi(now);
    break;
  case menu::Act::SetSound:
    n.soundLevel = (uint8_t)a.value;
    app_applyConfig(n, false);
    break;
  case menu::Act::SetLight:
    n.ledLevel = (uint8_t)a.value;
    app_applyConfig(n, false);
    break;
  case menu::Act::PowerOff:
    powerOffPending = true; // erst nach dem Loslassen, sonst weckt die Taste
    break;
  }
}

static void handleKeys(const cfg::Config &c, uint32_t now) {
  const keys::Ev e =
      pad.update(keyDown(pins::KEY_L), keyDown(pins::KEY_R), now);
  if (pad.takeEdge())
    sleepPolicy.activity(now);
  if (pad.takePress())
    buzzer_play(sound::Cue::Click, now);
  if ((e == keys::Ev::HoldL || e == keys::Ev::HoldR || e == keys::Ev::Both) &&
      ctl.state() != menu::State::GoalEdit)
    buzzer_play(sound::Cue::Hold, now);
  const menu::Ctx x = menuCtx(c);
  handleAction(ctl.onKey(e, x, now), now);
  handleAction(ctl.tick(menuCtx(config_get()), now), now);
}

// Toene bei Wechseln im Spiel und am Akku
static void gameSounds(uint32_t now) {
  const game::View &v = theGame.view();
  if (v.screen != lastScreen) {
    if (v.screen == game::Screen::Ready)
      buzzer_play(sound::Cue::Ready, now);
    else if (v.screen == game::Screen::FalseStart)
      buzzer_play(sound::Cue::Bad, now);
  }
  if (v.screen == game::Screen::DuelStart && v.countdown != lastCountdown &&
      v.countdown >= 0)
    buzzer_play(v.countdown == 0 ? sound::Cue::Go : sound::Cue::Count, now);
  lastScreen = v.screen;
  lastCountdown = v.countdown;

  const batt::Gauge &g = battery_gauge();
  const bool low =
      battery_present() && g.valid() && g.low() && !charge::usb(charge_state());
  if (low && !lastLowBatt)
    buzzer_play(sound::Cue::LowBatt, now);
  lastLowBatt = low;
}

static sound::Cue roundCue(const game::View &v) {
  switch (v.rating) {
  case game::Rating::Perfect:
    return sound::Cue::Good;
  case game::Rating::NotBad:
  case game::Rating::Ok:
    return sound::Cue::Ok;
  default:
    return sound::Cue::Bad;
  }
}

// ── Kalibrierung ──────────────────────────────────────────────────────────────

CalStart app_calStart() {
  if (!scale_ok())
    return CalStart::SensorError;
  if (app_isBusy())
    return CalStart::Busy;
  uint32_t now = millis();
  theGame.reset(config_get(), now, game::ScaleReq::Tare);
  theGame.takeScaleReq(); // die Kalibrierung tariert selbst
  cal.start(scale_core(), now);
  return CalStart::Ok;
}

bool app_calMeasure(float knownG) { return cal.measure(knownG, millis()); }

void app_calCancel() {
  if (cal.state() == scale::CalState::Error)
    cal.acknowledge();
  else if (cal.active())
    cal.cancel(scale_core());
}

static const char *calStateName(scale::CalState s) {
  switch (s) {
  case scale::CalState::Off:
    return "Off";
  case scale::CalState::Prepare:
    return "Prepare";
  case scale::CalState::Taring:
    return "Taring";
  case scale::CalState::WaitWeight:
    return "WaitWeight";
  case scale::CalState::Measuring:
    return "Measuring";
  case scale::CalState::Done:
    return "Done";
  case scale::CalState::RemoveWeight:
    return "RemoveWeight";
  case scale::CalState::Error:
    return "Error";
  }
  return "?";
}

static const char *calErrorText(scale::CalError e) {
  switch (e) {
  case scale::CalError::None:
    return nullptr;
  case scale::CalError::BadWeight:
    return "Gewicht ungültig";
  case scale::CalError::NoWeight:
    return "Kein Gewicht erkannt";
  case scale::CalError::BadFactor:
    return "Faktor unplausibel";
  case scale::CalError::Timeout:
    return "Zeitüberschreitung";
  case scale::CalError::Cancelled:
    return "Abgebrochen";
  }
  return nullptr;
}

void app_writeCal(web::JsonWriter &j) {
  uint32_t now = millis();
  j.beginObject();
  j.key("state").str(calStateName(cal.state()));
  j.key("error").str(calErrorText(cal.error()));
  j.key("liveDeltaCounts").num(cal.liveDeltaCounts(scale_core(), now), 0);
  j.key("oldFactor").num(cal.oldFactor(), 4);
  j.key("newFactor");
  if (cal.state() == scale::CalState::Done ||
      cal.state() == scale::CalState::RemoveWeight)
    j.num(cal.newFactor(), 4);
  else
    j.null();
  j.key("factor").num(config_get().scaleFactor, 4);
  j.endObject();
}

static void updateCalibration(const cfg::Config &c, uint32_t now) {
  if (cal.active()) {
    bool wasError = cal.state() == scale::CalState::Error;
    cal.update(scale_core(), now, c.tolerance);
    if (cal.state() == scale::CalState::WaitWeight)
      scale_core().markEmpty(); // geleert und tariert
    float f;
    if (cal.takeNewFactor(&f)) {
      cfg::Config n = c;
      n.scaleFactor = f;
      app_applyConfig(n, false);
    }
    // Fehler (Offset/Faktor sind schon zurueck) nicht ewig stehen lassen:
    // sonst kein Deep-Sleep und eingefrorenes Spiel, wenn niemand quittiert
    if (cal.state() == scale::CalState::Error) {
      if (!wasError)
        calErrorSince = now;
      else if ((uint32_t)(now - calErrorSince) >= CAL_ERROR_SHOW_MS)
        cal.acknowledge();
    }
  }
  // Kalibrierung beendet (Gewicht entfernt oder abgebrochen) → frisch tarieren
  if (calWasActive && !cal.active())
    resetGame(now);
  calWasActive = cal.active();
}

// ── Akku ──────────────────────────────────────────────────────────────────────

int app_battCal(float measuredV, bool resetDefault, const char **err) {
  *err = nullptr;
  if (!battery_present()) {
    *err = "Akku ist in den Einstellungen deaktiviert";
    return 503;
  }
  cfg::Config n = config_get();
  if (resetDefault) {
    n.battDividerRatio = cfg::BATT_RATIO_DEFAULT;
  } else {
    float ratio;
    if (!batt::calibrateRatio(measuredV, battery_pinMv(64), &ratio, err))
      return 400;
    n.battDividerRatio = ratio;
  }
  app_applyConfig(n, false);
  return 200;
}

// ── OTA ───────────────────────────────────────────────────────────────────────

void app_otaBegin() {
  otaActive = true;
  otaPercent = 0;
  ui_force("Update...", "0 %");
}

void app_otaProgress(int percent) {
  if (percent / 10 == otaPercent / 10)
    return;
  otaPercent = percent;
  char buf[8];
  snprintf(buf, sizeof(buf), "%d %%", percent);
  ui_force("Update...", buf);
}

void app_otaEnd(bool ok) {
  otaActive = false;
  if (ok) {
    otaDone = true; // Systembildschirm bis zum Neustart
    ui_force("Update OK", "Neustart...");
    radio_requestReboot(1000, true); // AP nach dem Neustart wieder an
  } else {
    uiModel.toast("Update fehlgeschlagen", millis(), 3000);
  }
}

// ── Glaeser ───────────────────────────────────────────────────────────────────

static const char *originKey(glass::Origin o) {
  switch (o) {
  case glass::Origin::Default:
    return "default";
  case glass::Origin::Modified:
    return "modified";
  case glass::Origin::Custom:
    return "custom";
  }
  return "default";
}

// Absolutes Gewicht (gegen die leere Waage) oder false
static bool absWeight(float *out) {
  scale::Core &s = scale_core();
  scale::Reading r = s.reading(millis());
  if (!r.valid || !scale_ok() || !s.emptyKnown())
    return false;
  *out = r.grams + s.load();
  return true;
}

void app_writeGlasses(web::JsonWriter &j) {
  const glass::List &l = glass_list();
  float w = 0.0f;
  const bool haveW = absWeight(&w);
  j.beginObject();
  j.key("weight");
  if (haveW)
    j.num(w, 1);
  else
    j.null();
  j.key("manual").uinteger(theGame.detector().manual());
  j.key("current");
  const glass::Glass *cur =
      theGame.glassKnown() ? l.find(theGame.glass().id) : nullptr;
  if (cur) {
    j.beginObject();
    j.key("id").uinteger(cur->id);
    j.key("name").str(cur->name);
    j.key("source").str(glass::sourceKey(theGame.glass().source));
    j.endObject();
  } else {
    j.null();
  }
  j.key("glasses").beginArray();
  for (int i = 0; i < l.count(); i++) {
    const glass::Glass &g = l.at(i);
    j.beginObject();
    j.key("id").uinteger(g.id);
    j.key("name").str(g.name);
    j.key("empty").num(g.emptyG, 1);
    j.key("nominal").num(g.nominalG, 1);
    j.key("origin").str(originKey(l.origin(i)));
    j.endObject();
  }
  j.endArray();
  j.key("deleted").beginArray();
  for (int i = 0; i < l.deletedCount(); i++) {
    const glass::Glass *g = l.deletedAt(i);
    if (!g)
      continue;
    j.beginObject();
    j.key("id").uinteger(g->id);
    j.key("name").str(g->name);
    j.endObject();
  }
  j.endArray();
  j.endObject();
}

static void glassesChanged() {
  glass_save();
  theGame.redetectGlass();
}

bool app_glassSelect(uint32_t id) {
  if (id != 0 && !glass_list().find((uint16_t)id))
    return false;
  theGame.detector().setManual((uint16_t)id);
  theGame.redetectGlass();
  return true;
}

glass::Error app_glassSave(uint32_t id, const char *name, float emptyG,
                           float nominalG) {
  glass::List &l = glass_list();
  glass::Error e = id == 0 ? l.add(name, emptyG, nominalG)
                           : l.update((uint16_t)id, name, emptyG, nominalG);
  if (!e.field)
    glassesChanged();
  return e;
}

bool app_glassDelete(uint32_t id) {
  if (!glass_list().remove((uint16_t)id))
    return false;
  glassesChanged();
  return true;
}

bool app_glassRestore(uint32_t id, bool all) {
  if (all)
    glass_list().restoreAll();
  else if (!glass_list().restore((uint16_t)id))
    return false;
  glassesChanged();
  return true;
}

size_t app_glassExport(char *out, size_t cap) {
  return glass_list().exportHeader(out, cap);
}

// ── Status fuer das Web ───────────────────────────────────────────────────────

static const char *phaseName() {
  if (cal.active())
    return "Calibration";
  if (!scale_ok())
    return "SensorError";
  if (scale_core().taring())
    return "Taring";
  switch (theGame.phase()) {
  case game::Phase::Idle:
    return "Idle";
  case game::Phase::Ready:
    return "Ready";
  case game::Phase::Drinking:
    return "Drinking";
  case game::Phase::Result:
    return "Result";
  }
  return "?";
}

void app_writeStatus(web::JsonWriter &j) {
  uint32_t now = millis();
  const cfg::Config &c = config_get();
  scale::Reading r = scale_core().reading(now);
  j.beginObject();
  j.key("fw").str(FW_VERSION);
  j.key("weight");
  if (r.valid && scale_ok())
    j.num(r.grams, 2);
  else
    j.null();
  j.key("mode").str(cfg::modeKey(c.scaleMode));
  j.key("phase").str(phaseName());
  j.key("busy").flag(app_isBusy());
  j.key("goal").num(theGame.localGoal(), 1);
  j.key("goalPercent").flag(theGame.percentMode());
  j.key("glass");
  const glass::Glass *gl =
      theGame.glassKnown() ? glass_list().find(theGame.glass().id) : nullptr;
  j.str(gl ? gl->name : nullptr);
  j.key("random").flag(c.randomModeEnabled);
  j.key("radio").flag(radio_isOn());
  j.key("ap").flag(radio_apOn());
  j.key("scaleOk").flag(scale_ok());
  j.key("charge").str(charge::key(charge_state()));
  j.key("battery");
  const batt::Gauge &g = battery_gauge();
  if (battery_present() && g.valid()) {
    j.beginObject();
    j.key("percent").integer(g.percent());
    j.key("voltage").num(g.voltage(), 2);
    j.key("pinMv").num(g.voltage() * 1000.0f / c.battDividerRatio, 0);
    j.key("ratio").num(c.battDividerRatio, 3);
    j.key("low").flag(g.low());
    j.endObject();
  } else {
    j.null();
  }
  j.endObject();
}

// ── Anzeige ───────────────────────────────────────────────────────────────────

// Systembildschirm (Update, Kalibrierung, Sensorfehler) oder false
static bool systemScreen(uint32_t now, const char *sys[3]) {
  sys[0] = sys[1] = sys[2] = nullptr;
  if (otaDone) {
    sys[0] = "Update OK";
    sys[1] = "Neustart...";
    return true;
  }
  if (cal.active()) {
    switch (cal.state()) {
    case scale::CalState::Prepare:
      sys[0] = "Kalibrierung";
      sys[1] = "Waage leeren";
      break;
    case scale::CalState::Taring:
      sys[0] = "Kalibrierung";
      sys[1] = "Tara...";
      break;
    case scale::CalState::WaitWeight:
      sys[0] = "Gewicht auflegen,";
      sys[1] = "dann im Web messen";
      break;
    case scale::CalState::Measuring:
      sys[0] = "Kalibrierung";
      sys[1] = "Messe...";
      break;
    case scale::CalState::Done:
    case scale::CalState::RemoveWeight:
      sys[0] = "Fertig!";
      sys[1] = "Gewicht entfernen";
      break;
    case scale::CalState::Error:
      sys[0] = "Kalibrierung";
      sys[1] = calErrorText(cal.error());
      break;
    case scale::CalState::Off:
      break;
    }
    return true;
  }
  if (!scale_ok() && (uint32_t)(now - bootAt) > SENSOR_GRACE_MS) {
    sys[0] = "Waage";
    sys[1] = "Sensorfehler";
    return true;
  }
  return false;
}

// Text beim Halten oder nullptr (dann kein Balken)
static const char *holdLabel(keys::Holding w, const menu::Ctx &x) {
  const menu::State st = ctl.state();
  const bool game = st == menu::State::Game || st == menu::State::Info;
  switch (w) {
  case keys::Holding::Both:
    return "Ausschalten";
  case keys::Holding::L:
    if (st == menu::State::Menu)
      return "Schließen";
    return game && x.idle && x.canPlay ? "Ziel ändern" : nullptr;
  case keys::Holding::R:
    return game && x.idle ? "Menü" : nullptr;
  case keys::Holding::None:
    break;
  }
  return nullptr;
}

static void fmtGoal(const menu::Ctx &x, float v, char *out, size_t n) {
  if (x.percent)
    snprintf(out, n, "%d %%", (int)(v + 0.5f));
  else
    snprintf(out, n, "%.1f g", v);
}

static void batteryLine(char *out, size_t n) {
  const batt::Gauge &g = battery_gauge();
  const char *chg = charge_state() == charge::State::Charging ? ", lädt"
                    : charge_state() == charge::State::Full   ? ", voll"
                                                              : "";
  if (battery_present() && g.valid())
    snprintf(out, n, "%.2f V%s", g.voltage(), chg);
  else
    snprintf(out, n, "%s", *chg ? chg + 2 : "kein Akku");
}

// Menue-, Editor- und Info-Bildschirm als Textzeilen; false = keiner
static bool menuScreen(const cfg::Config &c, const menu::Ctx &x,
                       ui::StatsScreen *stats, const char *out[3],
                       char buf[2][40]) {
  out[0] = out[1] = out[2] = nullptr;
  *stats = ui::StatsScreen::None;
  switch (ctl.state()) {
  case menu::State::Game:
    return false;
  case menu::State::GoalEdit: {
    char v[16];
    fmtGoal(x, ctl.editValue(), v, sizeof v);
    snprintf(buf[0], 40, "- %s +", v);
    out[0] = "Ziel";
    out[1] = buf[0];
    return true;
  }
  case menu::State::Info:
    switch (ctl.page()) {
    case menu::Page::Best:
      *stats = ui::StatsScreen::Best;
      return false;
    case menu::Page::Fastest:
      *stats = ui::StatsScreen::Fastest;
      return false;
    case menu::Page::Rounds:
      *stats = ui::StatsScreen::Rounds;
      return false;
    case menu::Page::Levels:
      *stats = ui::StatsScreen::Levels;
      return false;
    case menu::Page::Recent:
      *stats = ui::StatsScreen::Recent;
      return false;
    case menu::Page::Battery: {
      const batt::Gauge &g = battery_gauge();
      if (battery_present() && g.valid())
        snprintf(buf[0], 40, "Akku %d %%", g.percent());
      else
        snprintf(buf[0], 40, "Akku");
      batteryLine(buf[1], 40);
      out[0] = buf[0];
      out[1] = buf[1];
      return true;
    }
    case menu::Page::Wifi:
      out[0] = "WLAN";
      out[1] = radio_apName();
      return true;
    }
    return false;
  case menu::State::Menu:
    break;
  }
  const menu::Item it = ctl.item();
  out[0] = menu::itemTitle(it);
  out[1] = buf[0];
  buf[0][0] = 0;
  switch (it) {
  case menu::Item::Mode:
    out[1] = ui::modeName(c.scaleMode);
    break;
  case menu::Item::Goal:
    if (x.canPlay)
      fmtGoal(x, x.goal, buf[0], 40);
    else
      out[1] = "nur Game/Duell";
    break;
  case menu::Item::GoalUnit:
    out[1] = c.goalPercent ? "Prozent" : "Gramm";
    break;
  case menu::Item::Random:
    out[1] = c.randomModeEnabled ? "an" : "aus";
    break;
  case menu::Item::Classic: {
    const cfg::ClassicAction a = cfg::classicAction(c, config_classicBackup());
    out[1] = a == cfg::ClassicAction::Back      ? "L: zurück"
             : a == cfg::ClassicAction::Already ? "aktiv"
                                                : "L: an";
    break;
  }
  case menu::Item::Glass: {
    const glass::Glass *g = glass_list().find(theGame.detector().manual());
    out[1] = g ? g->name : "automatisch";
    break;
  }
  case menu::Item::Wifi:
    out[1] = radio_apOn() ? radio_apName() : "aus";
    break;
  case menu::Item::Sound:
    out[1] = menu::soundName(c.soundLevel);
    break;
  case menu::Item::Light:
    if (c.ledLevel == 0)
      out[1] = "aus";
    else
      snprintf(buf[0], 40, "%u %%", (unsigned)c.ledLevel);
    break;
  case menu::Item::Info:
    snprintf(buf[0], 40, "%s", FW_VERSION);
    batteryLine(buf[1], 40);
    out[2] = buf[1];
    break;
  case menu::Item::PowerOff:
    out[1] = "L: jetzt";
    break;
  }
  return true;
}

static void render(const cfg::Config &c, uint32_t now) {
  const batt::Gauge &g = battery_gauge();
  ui::Status st = {};
  st.apOn = radio_apOn();
  st.peers = (radio_isOn() && c.scaleMode == cfg::ScaleMode::Duel)
                 ? duell_get_peers_count()
                 : 0;
  st.battShown = battery_present() && g.valid();
  st.battPercent = g.percent();
  st.battLow = battery_present() && g.valid() && g.low();
  st.charge = charge_state();
  st.mode = c.scaleMode;
  st.stats = &stats_tracker();
  st.statsRotation = c.statsRotation;
  st.statsAfterMs = c.statsAfterS * 1000u;
  st.statsGoalMs = c.statsGoalS * 1000u;
  st.statsStepMs = c.statsStepS * 1000u;
  st.ach = lastAch;
  st.achSeq = lastAchSeq;

  const menu::Ctx x = menuCtx(c);
  const keys::Progress p = pad.progress(now);
  ui::Hold h = {};
  h.label = holdLabel(p.what, x);
  h.active = h.label != nullptr;
  h.heldMs = p.heldMs;
  h.targetMs = p.targetMs;

  const char *sys[3];
  char buf[2][40];
  bool hasSys = systemScreen(now, sys);
  if (!hasSys && powerOffPending) {
    sys[0] = "Aus";
    sys[1] = "Tasten loslassen";
    sys[2] = nullptr;
    hasSys = true;
  }
  if (!hasSys)
    hasSys = menuScreen(c, x, &st.info, sys, buf);
  ui_render(uiModel.build(theGame.view(), st, h, hasSys ? sys : nullptr, now),
            now);
}

// ── Deep-Sleep ────────────────────────────────────────────────────────────────

static void enterDeepSleep() {
  radio_stop(); // verlaesst eine finale Runde und sendet das vorher
  ui_off();
  leds_off();
  buzzer_off();
  scale_powerDown();
  esp_deep_sleep_enable_gpio_wakeup(
      (1ULL << pins::KEY_L) | (1ULL << pins::KEY_R), ESP_GPIO_WAKEUP_GPIO_HIGH);
  Serial.flush();
  esp_deep_sleep_start();
}

static void updateSleep(const cfg::Config &c, const scale::Reading &r,
                        uint32_t now) {
  power::Blockers b = {};
  b.apOn = radio_apOn();
  b.ownRoundOpen = theGame.ownRoundOpen();
  b.buttonBusy = pad.anyDown() || keyDown(pins::KEY_L) || keyDown(pins::KEY_R);
  b.calibrating = cal.active();
  b.actionPending = radio_actionPending() || otaActive;
  if (sleepPolicy.update(now, r.grams, r.valid && scale_ok(), b,
                         c.sleepTimeout))
    enterDeepSleep();
}

// ── Setup / Loop ──────────────────────────────────────────────────────────────

static void factoryResetGesture() {
  if (!RESET_CONFIG_ENABLED || !keyDown(pins::KEY_L))
    return;
  ui_force("Reset?", "Halten...");
  uint32_t t = millis();
  while (keyDown(pins::KEY_L) && millis() - t < 3000)
    delay(10);
  if (millis() - t >= 3000) {
    config_factoryReset();
    ui_force("Reset OK!", nullptr);
    delay(1500);
  }
}

void app_setup() {
  Serial.begin(115200);
  Wire.begin(pins::OLED_SDA, pins::OLED_SCL);
  pinMode(pins::KEY_L, INPUT);
  pinMode(pins::KEY_R, INPUT);
  leds_begin(); // LED-Versorgung aus, bis etwas zu zeigen ist

  config_begin();
  const cfg::Config &boot = config_get();
  ui_begin(boot.displayRotation);
  factoryResetGesture();
  const cfg::Config &c = config_get();
  Serial.print("100-Waage ");
  Serial.println(FW_VERSION);

  uint32_t now = millis();
  bootAt = now;
  // Weck-Beruehrung ignorieren
  pad.begin(keyDown(pins::KEY_L), keyDown(pins::KEY_R), now);
  pad.setHoldMs(c.holdMs);
  buzzer_begin(c.soundLevel, c.soundMask);
  scale_begin(c.scaleFactor);
  scale_core().setStableSpread(stableSpreadFor(c));
  scale_core().setEmptyTolerance(c.tolerance);
  glass_begin();
  theGame.setGlasses(&glass_list());
  GlassRtc rtc;
  if (glass_rtcRestore(&rtc)) { // aus dem Deep-Sleep: Glas und Leer-Referenz
    theGame.detector().setMemory(rtc.mem);
    theGame.detector().pause(); // Schlaf zaehlt als Pause (Tauschzeit)
    if (rtc.emptyKnown)
      scale_core().setEmptyOffset(rtc.emptyOffset);
  }
  battery_begin(c.batteryPresent, c.battDividerRatio);
  charge_begin(now);
  stats_begin();
  theGame.begin(&duell_port(), randomWord, nullptr);
  resetGame(now);
  sleepPolicy.reset(now);
  uiModel.toast(FW_VERSION, now);

  if (radio_takeApAfterBoot()) {
    radio_startAP(c);
    uiModel.toast(radio_apName(), millis(), AP_NAME_TOAST_MS);
  }
  syncRadio(c); // Duell-Modus: Funk direkt an, auch nach dem Aufwachen
}

void app_loop() {
  uint32_t now = millis();
  const cfg::Config &c = config_get();

  scale_poll(now);
  if (scale_takeRecovered())
    resetGame(now);
  battery_poll(now);
  charge_poll(now);
  if (charge_takeChanged()) {
    const charge::State cs = charge_state();
    const char *t = charge::toastText(cs);
    if (t)
      uiModel.toast(t, now);
    if (cs == charge::State::Charging)
      buzzer_play(sound::Cue::ChargeIn, now);
    else if (cs == charge::State::Full)
      buzzer_play(sound::Cue::ChargeFull, now);
  }

  switch (radio_loop(c, now)) {
  case RadioEvent::ApTimedOut:
    syncRadio(c);
    uiModel.toast("AP aus", now);
    break;
  case RadioEvent::ApRestarted:
    uiModel.toast(radio_apName(), millis(), AP_NAME_TOAST_MS);
    break;
  case RadioEvent::None:
    break;
  }
  now = millis(); // Webserver kann gedauert haben

  // Duell nur im Duell-Modus. Sonst laeuft der Funk nur fuer den AP; die Waage
  // sendet nichts (Ausstieg wurde beim Wechsel gesendet).
  const bool duelOn = radio_isOn() && c.scaleMode == cfg::ScaleMode::Duel;
  if (duelOn)
    duell_update(theGame.localGoal());
  else if (radio_isOn())
    duell_discard_rx(); // keine alten Pakete fuer spaeter aufheben

  updateCalibration(c, now);

  scale::Reading r = scale_core().reading(now);
  game::Input in = {};
  in.now = now;
  in.weightValid = r.valid && scale_ok() && !cal.active() && !otaActive;
  in.weight = r.grams;
  in.stable = r.stable;
  in.radioOn = duelOn;
  in.absValid = scale_core().emptyKnown();
  in.absWeight = r.grams + scale_core().load();
  theGame.update(c, in);
  applyScaleReq(theGame.takeScaleReq(), c, now);
  game::RoundDone round;
  if (theGame.takeRound(&round)) {
    lastAch = stats_record(round);
    lastAchSeq = theGame.view().roundSeq;
    if (!round.duel)
      buzzer_play(roundCue(theGame.view()), now);
  }
  game::DuelFinal duelFinal;
  if (theGame.takeDuelFinal(&duelFinal)) {
    stats_duelFinal(duelFinal);
    buzzer_play(duelFinal.rank == 1 && !duelFinal.forfeit ? sound::Cue::Good
                                                          : sound::Cue::Bad,
                now);
  }

  // Tasten nach dem Spiel-Update: Tara wirkt auf den aktuellen Zustand
  handleKeys(config_get(), millis());
  gameSounds(now);

  if (powerOffPending && !pad.anyDown() && !keyDown(pins::KEY_L) &&
      !keyDown(pins::KEY_R))
    enterDeepSleep();
  updateSleep(config_get(), r, now);
  render(config_get(), now);
  buzzer_poll(millis());

  const cfg::Config &cc = config_get();
  const batt::Gauge &g = battery_gauge();
  led::Input li = {};
  li.view = &theGame.view();
  li.lowBatt = battery_present() && g.valid() && g.low();
  li.mask = cc.ledMask;
  li.level = cc.ledLevel;
  li.charge = charge_state();
  li.chargeSince = charge_since();
  li.now = millis();
  leds_show(led::compute(li));
  glass_rtcStore({theGame.detector().memory(), scale_core().emptyKnown(),
                  scale_core().emptyOffset()});
}
