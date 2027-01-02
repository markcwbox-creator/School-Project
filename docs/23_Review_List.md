# Review list: yes or no to each fix

Made on 1 January 2027 from the reports of five AI helpers. **Nothing on this list has been changed yet.** Claude confirmed the items marked ✔ in the files or on the title pages. The others are the helpers' word only.

The strict grader gave the design document **40.5 of 50**. The target is 45. This is an AI's estimate, not your teacher's grade.

## Part A: your decisions

| # | Problem | Proposed fix | Yes / no |
|---|---|---|---|
| A1 | **When is the hypothesis supported?** Still open | Only if the whole 95% interval is at or below −5%. Say next to the hypothesis that the measured saving must then be about 8.5% | |
| A2 | ✔ A result from −4% to −1% rules out a 5% saving, but the table only says "not shown". Step 94 has no 5% rule at all | Add "whole interval above −5%: not supported" and put the same table in step 94 | |
| A3 | No verdict if the two aircraft cruise at different speeds | "Hypothesis not tested"; the fuel numbers are still reported | |
| A4 | ✔ The engine fuel error (1.8%) comes from an MIT table that stops at Mach 0.5. It says nothing about Mach 1.40 | Say so, and use 5% in the uncertainty instead: the FAA/NASA figure already kept as a cross-check. It is not a supersonic figure either. Both aircraft use the same engine, so the comparison should change little | |
| A5 | The 4% weight error comes from one airliner (Boeing 737-200) | Keep 4%, and call it an assumption | |
| A6 | Starting weight 11,340 kg: the source calls it the X-59's maximum design weight | Keep it, and call it an assumption for the C608 | |
| A7 | The oblique wing is picked from many designs; the original is not improved | Say so: the study compares an optimized oblique wing with an unmodified original. List it as a bias that favors the oblique wing | |
| A8 | The document does not say that early tests missed the 1% mesh goal | Say it in one sentence, and call the 1% a goal not yet reached | |
| A9 | ✔ The medium and fine F-8 meshes need more than 128 GB, and the likely cost of the present plan ($740) is above the $700 stop | Name the coarser F-8 meshes as the plan, unless the timing test shows that the finer ones fit the budget. Say that one larger computer is needed | |
| A10 | Does any earlier study compare fuel? NASA studies by Lockheed and Boeing (1970s) did for airliners below the speed of sound | Open both, then add them to "The gap": fuel was compared for airliners, not for this supersonic aircraft. NTRS 19770003103 and 19770010094 | |

## Part B: procedure steps that lead nowhere if a check fails

| # | Step | Proposed fix | Yes / no |
|---|---|---|---|
| B1 | 32, 33, 35, 40, 46: "use a finer mesh", but none is prepared | Report the error and follow the last rule of step 33 (written permission, or a weaker claim) | |
| B2 | 80: "check the second-best wing", but there is no command | Drop it. Report the failure as a limit | |
| B3 | ✔ 75: "fly both again", but the script skips finished runs | Move both run folders to `results/not_used` first, then repeat the stage | |
| B4 | ✔ 47: "do not fly the boundary-layer runs of Stage 5", but the command flies them | Give the command for the fine meshes only | |
| B5 | 24: the mentor's permission is needed "before Stage 1", but Stage 0B already uses the rule | "Before Stage 0B", and copy the file to AWS | |
| B6 | 44: no rule if it still takes too long after both cuts | Accept the longer time and log it | |
| B7 | 95: a stranger cannot upload to your project | "To your own copy (fork)", and name the files that Git leaves out | |
| B8 | Eight smaller unclear words (steps 1, 22, 34, 40, 46, 79, 81, 93) | Use the exact number or command from the scripts | |

## Part C: plain mistakes (one yes for all)

1. ✔ Engine report: authors Davis & Stearns, August 1985, not General Electric, 1983.
2. ✔ Liew et al. (2005): two authors are missing (Mattingly and Marek).
3. ✔ McKinney (2010): pages 56–61, not 51–56.
4. ✔ MIT's engine table: that version is from 2023, not 2025.
5. ✔ Tinoco et al. (2017): published by AIAA; the DOI is missing.
6. Peahl (1986) has no publisher. Nagaraja (1998) has a wrong publisher name.
7. Source list out of alphabetical order; six DOIs missing.
8. ✔ Run matrix: wing-shaping runs say "step 5a to 8"; the real steps are 51 to 57.
9. Step 20: the expected C608 mesh sizes are old (real ones are about three times larger).
10. Step 44: "medium-mesh runs" should be "main-mesh runs".
11. Step 22 allows 25 GB, but Docker has 24 GB.
12. The design document needs citations for the fuel tank (3,946 kg), the 6 dB and 45° margins, MIT's table and the F-8 equations. All are already in the procedure's list.
13. Castner et al. (2018): write "loses pressure as speed rises", because the report does not say "faster above its design speed".
14. C608 shape: cite NASA's shape file, because Park & Carter do not say that the shape is public.

## Part D: source check sheet

Open each page and mark it. "PDF page / printed page" shows both numbers. All files are in `Cited_PDFs`.

| # | Claim in your document | File | Page | Where on the page | Helper's result | You |
|---|---|---|---|---|---|---|
| 1 | NASA flew the AD-1 between 1979 and 1982 (Liu 2026, Sec. 1) | Aerodynamic Effects of the Oblique Angle and the Asymmetric Leading-Edge Sweep on an Oblique-Wing Aircraft | 2 / "2 of 20" | Introduction; sentence beginning "Between 1979 and 1982" | SUPPORTED (Liu credits NASA and Boeing together) | |
| 2 | NASA later tested oblique wings for its F-8 research aircraft in wind tunnels (Liu 2026, Sec. 1) | Aerodynamic Effects of the Oblique Angle and the Asymmetric Leading-Edge Sweep on an Oblique-Wing Aircraft | 2 / "2 of 20" | Just after #1; "Subsequently, NASA initiated" (OWRA program) | SUPPORTED | |
| 3 | F-8 best sweep: 30° at Mach 0.80, 45° at 0.95, 60° supersonic up to 1.40 (Kennelly 1999, pp. 7–8) | Experimental Aerodynamic Characteristics of an Oblique Wing for the F-8 OWRA | 13 / 8 (discussion starts on 12 / 7) | Top of left column: "30° sweep proves best at Mach 0.80 ... 45° sweep is superior at Mach 0.95 ... 60° sweep is best at supersonic Mach numbers up to 1.40". "Base configuration", Fig. 17 | SUPPORTED, all numbers match. All numbers are on p. 8 | |
| 4 | Best lift-to-drag at 30° at Mach 0.85 and 60° at Mach 1.40 (Liu 2026, Sec. 5) | Aerodynamic Effects of the Oblique Angle and the Asymmetric Leading-Edge Sweep on an Oblique-Wing Aircraft | 19 / "19 of 20" | "5. Conclusions", first paragraph and item (1). Also Sec. 3.4, p. 8, text on Fig. 9 | SUPPORTED | |
| 5 | At Mach 0.95, little or no gain over a swept wing of the same sweep, aspect ratio and profile (Hopkins & Yee 1977, abstract) | A Comparison of the Experimental Aerodynamic Characteristics of an Oblique Wing With Those of a Swept Wing | 2 / no number (report form, box 16); repeated in "Summary", PDF p. 5 | Lower half of abstract: "At a Mach number of 0.95 ... little or no improvement in the lift/drag ratios" | SUPPORTED | |
| 6 | Thicker, curved profiles did much better in earlier tests (Hopkins & Yee 1977, abstract) | A Comparison of the Experimental Aerodynamic Characteristics of an Oblique Wing With Those of a Swept Wing | 2 / no number | Last sentence of abstract: "considerable improvement in the maximum lift/drag ratios", Mach 0.6 to 1.2 | SUPPORTED | |
| 7 | Ma & Elham review ways to design high-aspect-ratio wings (Ma & Elham 2024) | (no file) | – | – | student reads this | |
| 8 | Xu et al. optimize a variable-sweep aircraft's wing change for cruise (Xu 2023) | (no file) | – | – | student reads this | |
| 9 | Sun et al. shape an oblique wing for transonic and supersonic flight, drag and sideways turning together (Sun 2026) | (no file) | – | – | student reads this | |
| 10 | These studies report lift, drag and stability, not fuel; none compares whole-flight fuel (Liu, Kennelly, Hopkins (+ the three above)) | (no file) | – | A "nobody did it" claim cannot be proved from one page; I searched by keyword and did not read whole papers | NOT FOUND (no contrary text seen; needs the student's reading) | |
| 11 | The C608 is an early design of the X-59 (Park & Carter 2021) | Nearfield Summary and Analysis of the Third AIAA Sonic Boom Prediction Workshop C608 Low Boom Demonstrator | 3 / 3 and 4 / 4 | Slide 3 bullet and title of slide 4: "C608 (an early X-59 Prototype)" | SUPPORTED. The file is the presentation SLIDES, not the paper AIAA 2021-0345 that is cited | |
| 12 | NASA published the C608's complete outside shape for a workshop (Park & Carter 2021) | Nearfield Summary and Analysis of the Third AIAA Sonic Boom Prediction Workshop C608 Low Boom Demonstrator | 3–4, 14 | Slides show it was a workshop case and credit geometry and grids; none says the shape is public | PARTLY: workshop use yes, publication of the full shape not stated. Better evidence: NASA's file, in `docs/downloads_log.csv` (`lbpw-ftp.larc.nasa.gov/sbpw3/c608/geometry/c608_boomworkshop_v5_whole.stp`) | |
| 13 | NASA's engine data stop at Mach 1.4 (Berton 2020) | Supersonic Technology Concept Aeroplanes for Environmental Studies | 3 / "3 of 19" | Table 1: columns Mach 1.4 at 50,000 ft; Mach 0.25; sea level static | SUPPORTED. Note: only these three conditions are given; nothing between Mach 0.25 and 1.4 | |
| 14 | The C608 intake loses pressure faster above its design speed (Castner 2018) | Supersonic Inlet Test for a Quiet Supersonic Transport Technology Demonstrator | 17 / 13 (Sec. 3.2); 18 / 14 (Fig. 12c); 6 / 2 (cruise Mach 1.43) | Sec. 3.2: recovery falls from 0.98 to 0.91 between Mach 1.08 and 1.55 | PARTLY: the loss is stated; "faster" and "above its design speed" are not. Read by eye from Fig. 12(c), 0°: about 0.95 at Mach 1.35, 0.93 at 1.45, 0.91 at 1.55, so a steady fall there. Report gives an aircraft cruise Mach of 1.43, no intake design speed found. Safer: "loses pressure as speed rises" | |
| 15 | Long, slender wings have less induced drag than short, wide ones (NASA Glenn, Induced drag coefficient) | web page, opened 1 Jan 2027 (no PDF) | – | After the aspect-ratio definition: "Long, slender, high aspect ratio wings have lower induced drag than short, thick, low aspect ratio wings" | SUPPORTED (NASA says "thick", not "wide") | |
| 16 | F-8 at Mach 0.80: 0° to 45° raised the best lift-to-drag from 9.0 to 13.8 (Graham 1973, p. 5) | Wind Tunnel Tests of an F-8 Airplane Model Equipped With an Oblique Wing | 7 / 5 | "Results and Discussion", Lift-to-Drag paragraph, lower half; Fig. 3 | SUPPORTED, both numbers match | |
| 17 | Turning the wing lowers its effective aspect ratio (Liu 2026, Sec. 3.5) | Aerodynamic Effects of the Oblique Angle and the Asymmetric Leading-Edge Sweep on an Oblique-Wing Aircraft | 8 / "8 of 20" | Sec. 3.5, text on Fig. 10: falls with cos² of the angle | SUPPORTED | |
| 18 | ONERA M6 was measured in a wind tunnel (Schmitt & Charpin 1979) | Pressure Distributions on the ONERA-M6-Wing at Transonic Mach Numbers - page 01 | 1 / B1-1 | Sec. 1.1 Introduction: ONERA S2MA tunnel, Mach 0.7, 0.84, 0.88, 0.92 | SUPPORTED | |
| 19 | NASA's F-8 oblique-wing model was measured in a wind tunnel (Kennelly 1999) | Experimental Aerodynamic Characteristics of an Oblique Wing for the F-8 OWRA | 6 / 1 | "Summary", first sentences: Ames 11-Foot tunnel, June–July 1987, 0.087-scale model | SUPPORTED | |
| 20 | Starting weight 11,340 kg including cargo (Lockheed Martin, n.d.) | X-59 Quiet Supersonic Technology X-Plane (product card) | 2 / none | "X-59 CONFIGURATION": Max Design Gross Weight 25,000 lb | PARTLY: 25,000 lb = 11,340 kg is right, but the card calls it the MAXIMUM DESIGN GROSS weight of the X-59, not a C608 starting weight, and lists a 600 lb (272 kg) payload, not 200 kg. Say it is assumed | |
| 21 | NASA's 55-tonne concept engine (Berton 2020) | Supersonic Technology Concept Aeroplanes for Environmental Studies | 1 / 1 and 3 / "3 of 19" | Abstract ("55t (121klb) trijet"); Table 1 | PARTLY: the engine data are there, but 55 tonnes is the AIRCRAFT's weight. Write "the engine of NASA's 55-tonne concept aircraft". "85% of full thrust" is this study's choice | |
| 22 | U.S. Standard Atmosphere, 1976 (NOAA et al. 1976) | U.S. Standard Atmosphere, 1976 | – | – | NOT FOUND: scan, could not read (text layer is garbled). Student should open the altitude tables at 11,000 m and about 16,200 m | |
| 23 | At least four mesh levels measure the mesh error (Eça & Hoekstra 2014) | A Procedure for the Estimation of the Numerical Uncertainty of CFD Calculations Based on Grid Refinement Studies | 3 / 106 (also 4 / 107) | Sec. 2.3, second paragraph: recommends "at least four grids" when data scatter. Sec. 2.4: the procedure relies on four data points | SUPPORTED | |
| 24 | RCAIDE flies climbs, a cruise and descents (Clarke 2026) | RCAIDE - A Multidisciplinary Analysis Toolbox for Aircraft Design and Flight Simulation | 8 / 8 | Before "5. Mission Evaluation": list of mission segments | SUPPORTED (the nine parts are this study's own) | |
| 25 | At each moment RCAIDE solves for angle and thrust, and reads aerodynamics from a table (Clarke 2026 (cited in the sentence before)) | RCAIDE - A Multidisciplinary Analysis Toolbox for Aircraft Design and Flight Simulation | 9 / 9; 6 / 6 | Sec. 4.2, Eq. (50): angle of attack and throttle are solved until forces balance. P. 6, "In the second step": interpolation by angle and Mach | SUPPORTED as a capability. Reading fuel from an engine table is this study's own set-up, not in the paper's text I saw | |
| 26 | SU2 (Economon 2016) | file missing (README: sold by AIAA) | – | – | NOT FOUND: no PDF | |
| 27 | Gmsh makes shapes and meshes (Geuzaine & Remacle 2009) | Gmsh - A 3-D Finite Element Mesh Generator (authors' preprint) | 1 / 1 | "Summary", first sentence | SUPPORTED. This is the preprint, so its pages are not 1309–1331 | |
| 28 | RCAIDE-LEADS: flight and fuel (Clarke 2026) | RCAIDE - A Multidisciplinary Analysis Toolbox for Aircraft Design and Flight Simulation | 2 / 2 and 8 / 8 | Overview of modules; mission steps | SUPPORTED. Version 2.5.1 and AGPL v3 match the installed package's own METADATA file, not the paper | |
| 29 | Python, Docker, Claude: versions and licenses (software sites) | no file | – | – | NOT FOUND: non-government web pages, not opened | |
| 30 | C608 shape, v5, lbpw-ftp.larc.nasa.gov (Park & Carter 2021) | Nearfield Summary and Analysis of the Third AIAA Sonic Boom Prediction Workshop C608 Low Boom Demonstrator | – | Version and address are not in the slides | PARTLY: source of the shape is the NASA file in #12; cite that address | |
| 31 | Law of propagation of uncertainty, one input at a time (Taylor & Kuyatt 1994, Sec. 5.1) | Guidelines for Evaluating and Expressing the Uncertainty of NIST Measurement Results | 8 / 3; formula 13 / 8 | Right column, 5.1: "law of propagation of uncertainty", root-sum-of-squares; Appendix A, Eq. (A-3) | PARTLY: combining the shares is in 5.1. Moving one input up and down and halving the change is not; it is this study's numerical way to get each share | |
| 32 | Twice the combined uncertainty is the 95% uncertainty U (Taylor & Kuyatt 1994 (section not given)) | Guidelines for Evaluating and Expressing the Uncertainty of NIST Measurement Results | 9 / 4 | Right column, 6.2: U = 2u_c, about 95 percent, for a normal distribution | SUPPORTED. Add "Section 6.2"; it is not in 5.1 | |
| 33 | Four or more meshes (Eça & Hoekstra 2014) | A Procedure for the Estimation of the Numerical Uncertainty of CFD Calculations Based on Grid Refinement Studies | 3 / 106 | as #23 | SUPPORTED | |
| 34 | Weight: error of NASA's weight method, 4% (one standard deviation) (Horvath & Wells 2018) | Comparison of Aircraft Conceptual Design Weight Estimation Methods to the Flight Optimization System | 13 / none; Table 1 on 12 | First sentence of p. 13: "within four percent of the actual weight for zero fuel, operating, and empty weight"; Table 1: empty −3.6%, zero fuel −2.6% | PARTLY: it is ONE airliner (Boeing 737-200), not a standard deviation, and the authors say the method was probably calibrated on that aircraft. Single parts are much worse (wing 14.2% average error, same page) | |
| 35 | Winglets save 4 to 6% of fuel, according to their maker (National Aeronautics and Space Administration, 2010) | Web page: https://spinoff.nasa.gov/Spinoff2010/t_5.html | – | Paragraph with "100,000 gallons", and the last picture caption | SUPPORTED | |
