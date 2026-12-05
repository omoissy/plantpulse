# C-MAPSS sensor channels

The source files do not name the sensors. The table below is the channel map used
throughout the C-MAPSS literature (Saxena and Goebel, 2008, and later PHM papers).
PlantPulse stores the raw channel as `s_01` through `s_21` and uses this map only
as documentation.

Operational settings are likewise unnamed in the file. They are commonly read as
altitude (setting 1, thousands of feet), Mach number (setting 2), and throttle
resolver angle (setting 3). FD001 sits near (0, 0, 100), which matches sea level.
FD002 and FD004 use six conditions and setting 1 runs from 0 to about 42.

| Column | Field | Symbol | Description | Units |
| ---: | --- | --- | --- | --- |
| 3 | setting_1 | — | Operational setting 1, commonly altitude | kft |
| 4 | setting_2 | — | Operational setting 2, commonly Mach | — |
| 5 | setting_3 | — | Operational setting 3, commonly TRA | — |
| 6 | s_01 | T2 | Total temperature at fan inlet | °R |
| 7 | s_02 | T24 | Total temperature at LPC outlet | °R |
| 8 | s_03 | T30 | Total temperature at HPC outlet | °R |
| 9 | s_04 | T50 | Total temperature at LPT outlet | °R |
| 10 | s_05 | P2 | Pressure at fan inlet | psia |
| 11 | s_06 | P15 | Total pressure in bypass-duct | psia |
| 12 | s_07 | P30 | Total pressure at HPC outlet | psia |
| 13 | s_08 | Nf | Physical fan speed | rpm |
| 14 | s_09 | Nc | Physical core speed | rpm |
| 15 | s_10 | epr | Engine pressure ratio (P50/P2) | — |
| 16 | s_11 | Ps30 | Static pressure at HPC outlet | psia |
| 17 | s_12 | phi | Ratio of fuel flow to Ps30 | pps/psi |
| 18 | s_13 | NRf | Corrected fan speed | rpm |
| 19 | s_14 | NRc | Corrected core speed | rpm |
| 20 | s_15 | BPR | Bypass ratio | — |
| 21 | s_16 | farB | Burner fuel-air ratio | — |
| 22 | s_17 | htBleed | Bleed enthalpy | — |
| 23 | s_18 | Nf_dmd | Demanded fan speed | rpm |
| 24 | s_19 | PCNfR_dmd | Demanded corrected fan speed | rpm |
| 25 | s_20 | W31 | HPT coolant bleed | lbm/s |
| 26 | s_21 | W32 | LPT coolant bleed | lbm/s |

The health index uses eight of these channels. Increasing with wear: `s_02`, `s_03`,
`s_04`, `s_11`, `s_15`, `s_17`. Decreasing with wear: `s_07`, `s_12`, `s_20`, `s_21`.
The formula is in `macros/modeled_measures.sql`. It is an engineered feature, not a
remaining-useful-life model, and it is not scored against the NASA RUL labels.
