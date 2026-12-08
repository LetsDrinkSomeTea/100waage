# JLCPCB-Bestückung (PCBA) der Hauptplatine

Erzeugt mit `python3 tools/jlc_pcba.py` am 2026-12-08. Teileklasse und Bestand bei JLC aus der JLC-Teiledatenbank (jlcsearch), Preise ohne Gewähr.

Hochladen bei JLCPCB: `hauptplatine-gerber.zip` → PCB Assembly (Top, Standard) → BOM `hauptplatine-jlc-bom.csv`, CPL `hauptplatine-jlc-cpl.csv`. Nicht enthalten: J1, J6, SW1 (Durchsteckteile, von Hand löten) und JP1 (Lötbrücke).

| LCSC      | Wert               | Referenzen                             | Bauform                                               | Klasse   | JLC-Lager | Preis USD |
| --------- | ------------------ | -------------------------------------- | ----------------------------------------------------- | -------- | --------: | --------: |
| C7525446  | 10440 Li-Ion       | BT1                                    | BAT-SMD_BH-AAA-B5BA021                                | Extended |         ? |    1.0507 |
| C94599    | MLT-8530           | BZ1                                    | BUZ-SMD_4P-L8.5-W8.5-P8.50-BR                         | Extended |         ? |    0.2097 |
| C15849    | 1uF                | C1 C2 C13                              | C_0603_1608Metric                                     | Basic    |         ? |    0.0152 |
| C14663    | 100nF              | C3 C5 C6 C7 C9 C11 C15 C16 C17 C18 C21 | C_0603_1608Metric                                     | Basic    |         ? |    0.0141 |
| C15850    | 10uF               | C4 C8 C10 C12 C19 C20                  | C_0805_2012Metric                                     | Basic    |         ? |    0.0692 |
| C45783    | 22uF               | C14                                    | C_0805_2012Metric                                     | Basic    |         ? |    0.2384 |
| C81598    | 1N4148W            | D4                                     | D_SOD-123                                             | Basic    |   3627882 |    0.0124 |
| C8598     | B5819W             | D5                                     | D_SOD-123                                             | Basic    |   1841537 |    0.0284 |
| C52917433 | WS2812B-V6         | D6 D7                                  | LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm                    | Extended |    135739 |    0.1017 |
| C304323   | 120R@100MHz        | FB1                                    | L_0805_2012Metric                                     | Extended |    541459 |    0.0181 |
| C19330    | 600R@100MHz        | FB2                                    | L_0603_1608Metric                                     | Extended |    406022 |    0.0128 |
| C165948   | TYPE-C-31-M-12     | J5                                     | USB_C_Receptacle_HRO_TYPE-C-31-M-12                   | Extended |    358540 |    0.1872 |
| C2830320  | FS8205A            | Q1                                     | SOT-23-6                                              | Extended |         ? |      0.05 |
| C2145     | MMBT5551           | Q2 Q7                                  | SOT-23                                                | Basic    |         ? |    0.0154 |
| C8326     | MMBT5401           | Q4                                     | SOT-23                                                | Basic    |         ? |    0.0152 |
| C15127    | AO3401A            | Q5 Q6                                  | SOT-23                                                | Basic    |         ? |    0.1025 |
| C23186    | 5k1                | R2 R7 R15                              | R_0603_1608Metric                                     | Basic    |         ? |    0.0015 |
| C25819    | 47k                | R3 R4                                  | R_0603_1608Metric                                     | Basic    |         ? |    0.0021 |
| C21190    | 1k                 | R5                                     | R_0603_1608Metric                                     | Basic    |         ? |     0.002 |
| C22775    | 100                | R6 R8 R9 R27                           | R_0603_1608Metric                                     | Basic    |         ? |    0.0026 |
| C25804    | 10k                | R10 R12 R16 R21 R22 R23 R24 R30        | R_0603_1608Metric                                     | Basic    |         ? |    0.0052 |
| C25981    | 8.2K               | R11                                    | R_0603_1608Metric                                     | Basic    |         ? |    0.0035 |
| C23178    | 470k               | R13 R14                                | R_0603_1608Metric                                     | Basic    |         ? |     0.003 |
| C23179    | 470                | R17                                    | R_0603_1608Metric                                     | Basic    |         ? |    0.0023 |
| C25803    | 100k               | R18 R19 R25 R26 R28 R29 R31            | R_0603_1608Metric                                     | Basic    |         ? |    0.0031 |
| C318884   | BOOT               | SW2                                    | SW_Push_1P1T_XKB_TS-1187A                             | Basic    |    426948 |    0.0207 |
| C841192   | RT9080-33GJ5       | U1                                     | TSOT-23-5                                             | Extended |     16375 |    0.1199 |
| C725790   | TP4056             | U2                                     | SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias | Extended |    232246 |     0.085 |
| C351410   | DW01A              | U3                                     | SOT-23-6                                              | Extended |     63740 |    0.0533 |
| C6705483  | HX711              | U5                                     | SOIC-16_3.9x9.9mm_P1.27mm                             | Extended |    193272 |    0.5044 |
| C2934569  | ESP32-C3-MINI-1-H4 | U6                                     | ESP32-C3-MINI-1                                       | Extended |      2908 |    3.0734 |
| C7519     | USBLC6-2SC6        | U7                                     | SOT-23-6                                              | Extended |         ? |    0.1781 |
| C100024   | SN74LV1T34DBVR     | U8                                     | SOT-23-5                                              | Extended |     13482 |    0.3567 |

**33 Positionen, davon 14 Extended** (JLC berechnet je Extended-Teil eine Rüstgebühr).

„?“ beim Lager: Bestand unbekannt, bei JLC nachsehen. JLC bestückt aus dem eigenen Lager; fehlt ein Teil, lässt es sich dort vorbestellen (Global Sourcing / Parts Pre-order).

**Drehung in der JLC-Vorschau prüfen**, korrigiert sind SOT-23 (+180), SOIC (+270) und WS2812B (+180), ohne gesicherte Korrektur: BT1 (BAT-SMD_BH-AAA-B5BA021), BZ1 (BUZ-SMD_4P-L8.5-W8.5-P8.50-BR), D4 (D_SOD-123), D5 (D_SOD-123), J5 (USB_C_Receptacle_HRO_TYPE-C-31-M-12), SW2 (SW_Push_1P1T_XKB_TS-1187A), U1 (TSOT-23-5), U6 (ESP32-C3-MINI-1).
