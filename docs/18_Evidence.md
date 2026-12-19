# Evidence: where each number came from

**How to read this page**

- Paragraphs are counted from the top of the named section. Page numbers are the ones printed on the page.
- NASA reports are U.S. government work, so short quotes are given. Journal papers are described in our own words, with the place to look.
- **Read** means the text was read for this table. **Check first** means the place is not confirmed: do not cite a page until you have looked.

## The oblique wing

| Choice in this study | Source | Where | What it says | Status |
|---|---|---|---|---|
| Wing outline: tapered, with a break at 85% | Kennelly et al. (1999) | p. 3, Model Description, paragraph 2 | "Lofting of the wing surface was linear from root to the planform break at 85% semispan." | Read |
| Airfoils | Kennelly et al. (1999) | p. 3, Model Description, paragraph 2; points in Figures 3(a) and 3(b), "Ames oblique wing airfoil OW 70-10-12" and "OW 70-10-14" | "Airfoil section OW 70-10-14, of 14% thickness, was used at the wing root and the 12% thick OW 70-10-12 from 85% semispan to the wing tip." | Read |
| What the airfoils were designed for | Kennelly et al. (1999) | p. 3, Model Description, paragraph 2 | "Both airfoils were designed for efficient high lift, with cl near 1.0 at Mach 0.70." | Read |
| Twist of −2° | Kennelly et al. (1999) | p. 3, Model Description, paragraph 2 | "There were 2° of washout between wing root and the planform break" | Read |
| Center of the wing mounted at 0° | Kennelly et al. (1999) | pp. 3–4, Model Description, paragraph 3 | "a wing root incidence (of the airfoil reference axis) of 0.0° at both the 0° and 65° sweep angles" | Read |
| Dimensions | Kennelly et al. (1999) | p. 15, Table 1 | Span 58.524 in, area 326.97 sq in, aspect ratio 10.47, chords 8.193, 3.933 and 1.844 in | Read |
| Wing close to the body (small gap) | Kennelly et al. (1999) | p. 5, Effects of Wing Height, paragraph 2 | The raised wing "adds a drag penalty at all flight conditions amounting to 5% to 10% in L/D." | Read |
| Same finding on a second wing | Kennelly et al. (1990) | p. 1, Summary, paragraph 3 | "The raised wing position proved detrimental overall" | Read |
| Why this wing and not NASA's other F-8 wing | Kennelly et al. (1990) | p. 1, Summary, paragraph 3 | The other wing is "generally inferior to those obtained for a previously tested wing designed at Ames." | Read |
| 30° at Mach 0.80, 45° at Mach 0.95, 60° from Mach 1.20 to 1.40 | Kennelly et al. (1999) | p. 8, first paragraph; Figure 17, "Effect of sweep on aerodynamic efficiency" | "60° sweep is best at supersonic Mach numbers up to 1.40" | Read |
| 60° at Mach 1.40, second source | Liu et al. (2026) | Abstract; Section 3.4, paragraph 1; Figure 9 | Best lift-to-drag is at a 60° oblique angle at Mach 1.40, and at 30° at Mach 0.85 | Read online (no page numbers) |
| Usual aspect ratio | Liu et al. (2026) | Section 2, paragraph 1 | Most oblique-wing aircraft are between 9.5 and 13; they chose 11 | Read online |
| Usual pivot position | Kennelly et al. (1999) | p. 4, Test Procedure and Data Reduction, paragraph 2 | "the longitudinal position of the wing pivot (at 0.4croot)" | Read |
| Pivot position, second source | Liu et al. (2026) | Section 3.5, paragraph 1; Figure 10 | Pivot at 50% of the center chord | Read online |

## Is it a fair wing?

**In its favor:** it is a real NASA wing, built for an oblique-wing research aircraft, tested to Mach 1.40, and used without redesign. Stage 2 checks our simulation against that same wing. It is neither a made-up wing nor one tuned to win.

**Where our version differs from published oblique wings:**

| Our version | Published | Possible effect | Decision |
|---|---|---|---|
| Aspect ratios 6, 8, 10 | 9.5 to 13 is usual. NASA's wing: 10.47 | Two of our three are below the usual range, which may put the oblique wing at a disadvantage | D14 |
| Pivot at 50%, 75% and 90%, measured from the back edge | 60% (F-8) and 50% (Liu), measured the same way | 75% and 90% have no source here | D15 |
| Wing below the body | The F-8 wing is above it (Kennelly et al., 1999, p. 3, paragraph 1) | Unknown. Stage 3B tests this | You chose this |
| Wing mounted at 0° on the C608 | 0° on the F-8 | The C608 is a different body. On the PC the outer wing carried only about 21% of the lift | D13 |
| Vertical pivot | Tilted 7.894° forward and 5.0° right (p. 3, paragraph 3), to reduce side force | More side force, so more balance drag | D4 |
| Wing lifts less per area than its airfoils are designed for | Airfoil design lift coefficient about 1.0 | At Mach 1.40 ours needs about 0.74 if the wing carries all the weight (our calculation). Some unused camber and thickness | Follows from equal skin area |

No source was found for the best mounting angle on a C608 body. That number has to come from a test, not a citation.

## The other sources

| Used for | Source | Where | Status |
|---|---|---|---|
| Wind-tunnel forces for Stage 2 | Kennelly et al. (1999) | Figures 8 and 9 (described on p. 5) | Read. Points taken from the line drawings by `f8_wind_tunnel_data.py` |
| Pressure correction in the tunnel data | Kennelly et al. (1999) | p. 4, Test Procedure and Data Reduction, paragraph 1 | Read |
| Engine thrust, fuel use and pressure ratios | Berton et al. (2020) | p. 3, Table 1, "Performance summary for the 55t trijet engine" | Read |
| Engine is public, not secret | Berton et al. (2020) | p. 1, Introduction | Read. "entirely with information from the public domain" |
| RCAIDE: SU2 results can be used in the mission | Clarke et al. (2026) | p. 5, Section 3.2 | Read |
| RCAIDE: how the flight is solved | Clarke et al. (2026) | p. 9, Section 4.2 | Read |
| RCAIDE: limits | Clarke et al. (2026) | p. 16, Section 7 | Read |
| F-8 equations for testing the control script | Alag et al. (1986) | Table 1(a) and Figure 3 | Read earlier. Page number: check first |
| Handling limits (MIL-F-8785C values) | Peahl et al. (1986) | Tables 2, 4 and 5 | Read earlier. Page numbers: check first |
| Weights | Lockheed Martin (n.d.) | Product card, specifications list | Read |
| Grid Convergence Index | Celik et al. (2008) | – | **Check first.** The publisher's site refused the request |
| Handling limits, original | U.S. Department of Defense (1980) | – | **Check first.** Only read through Peahl et al. |
| Stability margins (6 dB, 45°) | SAE International | – | **Check first.** Paid document |
| ONERA M6 pressures | Schmitt & Charpin (1979) | – | **Check first.** Data came from SU2's and NASA's copies |
| Friction formulas | White (2006) | – | **Check first.** Textbook |
| Air model | U.S. Standard Atmosphere (1976) | – | **Check first** |
| Gas properties | McBride et al. (2002) | – | **Check first** |
| C608 shape, area, engine settings | Park & Carter (2021) | – | **Check first.** Values came from NASA's C608 case files |
| Turbulence model | Spalart & Allmaras (1992) | – | **Check first.** Cited as the source of the model |
| SU2, Gmsh, NumPy, SciPy | Economon (2016); Geuzaine (2009); Harris (2020); Virtanen (2020) | Whole paper | Cited as the software itself, so no page is needed |

**arXiv:** one search found no paper there about oblique-wing aircraft. Three NASA reports that may help were refused to automatic readers, so a person has to open them:

- Graham, Jones & Boltz (1973): https://ntrs.nasa.gov/citations/19730024193
- Van der Velden & Kroo: https://ntrs.nasa.gov/citations/19900019224
- Jones & Nisbet: https://ntrs.nasa.gov/citations/19770047158
