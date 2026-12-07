// Unit-Tests fuer die zwei Tasten: kurz, halten, Wiederholung, beide.
#include "check.h"
#include "keys_core.h"

using namespace keys;

// Pegel ab t bis t+ms in 10-ms-Schritten anlegen, Ereignisse sammeln
struct Run {
  Pad p;
  uint32_t t = 1000;
  Ev evs[64];
  int n = 0;
  void step(bool l, bool r, uint32_t ms) {
    for (uint32_t i = 0; i < ms; i += 10, t += 10) {
      Ev e = p.update(l, r, t);
      if (e != Ev::None && n < 64)
        evs[n++] = e;
    }
  }
  int count(Ev e) const {
    int c = 0;
    for (int i = 0; i < n; i++)
      c += evs[i] == e;
    return c;
  }
};

static void testShort() {
  Run r;
  r.p.begin(false, false, r.t);
  r.step(true, false, 200);
  r.step(false, false, 100);
  CHECK(r.n == 1 && r.evs[0] == Ev::ShortL);
  r.n = 0;
  r.step(false, true, 300);
  r.step(false, false, 100);
  CHECK(r.n == 1 && r.evs[0] == Ev::ShortR);
  // zu kurz (nach Entprellung < 50 ms) und Prellen
  r.n = 0;
  r.step(true, false, 20);
  r.step(false, false, 100);
  r.step(true, false, 40);
  r.step(false, false, 100);
  CHECK(r.n == 0);
}

static void testHoldRepeat() {
  Run r;
  r.p.begin(false, false, r.t);
  r.step(true, false, DEFAULT_HOLD_MS + 30);
  CHECK(r.n == 1 && r.evs[0] == Ev::HoldL);
  // erste Wiederholung erst nach REPEAT_DELAY_MS, dann alle REPEAT_MS
  r.step(true, false, REPEAT_DELAY_MS - 60); // Hold kam ~30 ms vorher
  CHECK(r.count(Ev::RepeatL) == 0);
  r.step(true, false, 1000);
  CHECK(r.count(Ev::RepeatL) >= 9 && r.count(Ev::RepeatL) <= 11);
  // Loslassen nach Hold: kein Short
  int before = r.n;
  r.step(false, false, 100);
  CHECK(r.n == before);
  // eigene Haltezeit
  Run q;
  q.p.begin(false, false, q.t);
  q.p.setHoldMs(1000);
  q.step(false, true, 900);
  CHECK(q.n == 0);
  q.step(false, true, 200);
  CHECK(q.n == 1 && q.evs[0] == Ev::HoldR);
}

static void testBoth() {
  Run r;
  r.p.begin(false, false, r.t);
  r.step(true, false, 100); // L zuerst, R kurz danach
  r.step(true, true, BOTH_MS - 50);
  CHECK(r.n == 0); // kein HoldL waehrend des Akkords
  Progress pr = r.p.progress(r.t);
  CHECK(pr.what == Holding::Both && pr.targetMs == BOTH_MS);
  r.step(true, true, 100);
  CHECK(r.n == 1 && r.evs[0] == Ev::Both);
  r.step(true, true, 2000); // nur einmal
  r.step(false, true, 100); // einzeln loslassen: nichts
  r.step(false, false, 100);
  CHECK(r.n == 1);
  // zu frueh losgelassen: gar nichts
  Run q;
  q.p.begin(false, false, q.t);
  q.step(true, true, 1000);
  q.step(false, false, 100);
  CHECK(q.n == 0);
  // erst L gehalten (Hold), dann R dazu: kein Akkord, R kurz
  Run h;
  h.p.begin(false, false, h.t);
  h.step(true, false, DEFAULT_HOLD_MS + 20);
  h.step(true, true, 100);
  h.step(true, false, 50);
  CHECK(h.count(Ev::HoldL) == 1 && h.count(Ev::ShortR) == 1 &&
        h.count(Ev::Both) == 0);
}

static void testBootSuppress() {
  Run r;
  r.p.begin(true, false, r.t); // Weck-Beruehrung
  r.step(true, false, 3000);
  r.step(false, false, 100);
  CHECK(r.n == 0);
  CHECK(!r.p.takePress());
  r.step(true, false, 100);
  CHECK(r.p.takePress());
  r.step(false, false, 100);
  CHECK(r.n == 1 && r.evs[0] == Ev::ShortL);
  // suppress(): laufendes Halten liefert nichts mehr
  r.n = 0;
  r.step(true, false, DEFAULT_HOLD_MS + 20);
  CHECK(r.count(Ev::HoldL) == 1);
  r.p.suppress();
  r.step(true, false, 1000);
  r.step(false, false, 100);
  CHECK(r.n == 1);
  CHECK(r.p.progress(r.t).what == Holding::None);
}

static void testProgressAndWrap() {
  Run r;
  r.t = 0xFFFFFF00u; // ueber den millis-Ueberlauf
  r.p.begin(false, false, r.t);
  r.step(false, true, 100);
  CHECK(r.p.progress(r.t).what == Holding::None); // < OVERLAY_MS
  r.step(false, true, 200);
  Progress p = r.p.progress(r.t);
  CHECK(p.what == Holding::R && p.heldMs >= 250 &&
        p.targetMs == DEFAULT_HOLD_MS);
  r.step(false, true, 400);
  CHECK(r.n == 1 && r.evs[0] == Ev::HoldR);
  CHECK(r.p.progress(r.t).what == Holding::None); // nach Hold kein Balken
  CHECK(r.p.takeEdge());
}

int main() {
  testShort();
  testHoldRepeat();
  testBoth();
  testBootSuppress();
  testProgressAndWrap();
  return finish("keys_core_test");
}
