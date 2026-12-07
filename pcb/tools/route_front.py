"""Front-Platine routen (wenige Netze, 2 Lagen). Im Ordner pcb/frontplatine: cad run ../tools/route_front.py"""
from cad import kicad_pcb
from cad.kicad import route

with kicad_pcb.edit("frontplatine.kicad_pcb") as b:
    r = route(b, [
        "SDA", "SCL", "TOUCH_L", "TOUCH_R",
        {"net": "+3V3", "width": 0.4},
        {"net": "GND", "width": 0.4},
    ], layers={"F.Cu": 1, "B.Cu": 1}, via_cost=3)
print("\n".join(r.human_lines()))
