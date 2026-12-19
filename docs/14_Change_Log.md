# Change log

Times are US Eastern. The project owner makes the decisions. Claude, an AI assistant, writes the scripts and documents.

**How to audit a change:** click a commit in the second table. GitHub shows every line before and after. To see the whole project as it was at that moment, click *Browse files* on that page.

## What changed and why

Entries before 18 December 17:20 were written down afterwards, from the commit history and test records. Where no separate time was kept, they carry the time of the commit that contains them.

| Time | Kind | What | Why | Results affected |
|---|---|---|---|---|
| 2026-12-19 00:10 | error | Friction mesh layers were sized for one speed although two speeds share the mesh | Mach 0.90 needs layers 30% thinner than Mach 1.40. The strictest run now sets the size | No results |
| 2026-12-19 00:05 | change | Fine runs go a few at a time and friction runs one at a time | They would have needed more memory than the machine has | none |
| 2026-12-19 00:05 | error | The Stage 3B friction run would have been skipped: no stage built the mesh it grows from | Found while limiting memory use. A new test checks that every planned run gets a mesh | No results |
| 2026-12-18 23:50 | change | Added: repeat-run check, automatic Stage 3B decision that includes the friction runs, and fixed rules that turn measured errors into the uncertainty (measured_errors.py). An unused friction error setting was removed | Gaps found by comparing the procedure with the scripts | No results |
| 2026-12-18 23:50 | error | The F-8 comparison added formula friction to the friction run, which already has it | Found by the rehearsal | No results |
| 2026-12-18 23:40 | error | The wing choice rejected every design, because balance was judged at angles the aircraft does not fly | Found by a rehearsal with made-up runs. Now judged at the cruise angle. The sweep choice has the same check | No results |
| 2026-12-18 23:20 | check | AWS scripts run in Linux for the first time, inside Docker on the PC: setup, SU2's official example (6.81 orders, pass) and the RCAIDE test (11 of 11 pass) | User asked for the AWS scripts to be tested | none |
| 2026-12-18 22:40 | error | Stage 0 did not run SU2's official example or the RCAIDE test, although the procedure said so | The scripts for them existed only for the PC | No results. Both added to aws/run_stage.sh |
| 2026-12-18 22:40 | error | AWS would have skipped several runs, because finished runs from the PC were on GitHub and looked complete | Found by testing the AWS scripts from a fresh copy. Claude had not separated the two computers | No results affected. Every run now records its computer, and PC tests moved to results_pc/ |
| 2026-12-18 22:25 | source | Lockheed Martin's product card checked directly (copy supplied by the user): maximum design gross weight 25,000 lb, empty 14,990 lb, fuel 8,700 lb, payload 600 lb | User sent the PDF | none |
| 2026-12-18 22:05 | failed check | The corrected original C608 at 0 deg stops at 2.77 orders below the peak, limit 3 | Density error levels off while lift and drag are steady. Cause not confirmed. The rule was not changed | Pilot only, but the same would probably happen on AWS. Needs the user's decision |
| 2026-12-18 22:05 | check | Engine wall fix tested: the original C608 at 0 deg is now pushed sideways by 0.2% of its lift, instead of 59% | Preliminary run on the PC, coarse mesh | Lift 0.0784 to 0.0881 and drag 0.0149 to 0.0085. The earlier numbers are void |
| 2026-12-18 21:35 | change | Procedure and Materials rewritten so they can be pasted. Test notes moved to 15_Preliminary_Tests.md | User | none |
| 2026-12-18 21:35 | rule change | Goal changed from 5% to a saving large enough to measure | User asked for a goal that is measurable and realistic | Conclusion wording only. The test itself, a 95% interval, is the same |
| 2026-12-18 21:28 | rule change | New rejection rule: the symmetric C608 may not be pushed sideways by more than 1% of its lift | Catches the engine wall error and errors like it | All later C608 runs |
| 2026-12-18 21:28 | change | Stage 0B added: 8 check runs on AWS with a pass or fail list (scripts/verify_setup.py) | User: verify that the setup makes sense on real AWS runs | New stage. Never run yet |
| 2026-12-18 21:27 | error | First version of the engine fix stopped the oblique mesh build | On the oblique aircraft the shape cutter joins two mirrored nozzle panels into one. The check now compares the total inside area | No results. The mesh was rebuilt |
| 2026-12-18 21:20 | error | Some engine inside walls were counted as outside skin, on one side only | Claude's labelling used the panel directions stored in the CAD file, which differ between left and right. Found because the symmetric C608 needed 44 degrees of rudder | ALL C608 forces before this time are wrong (lift, drag and side force, both aircraft). They were pilot runs only. ONERA and F-8 have no engine and are not affected. Fixed with a listed set of panels and a permanent left-right check on every mesh |
| 2026-12-18 20:35 | user decision | Nothing from the PC counts as a verification. Preliminary only. Verification is done on AWS as its own stage | User | none |
| 2026-12-18 19:46 | change | Friction (RANS) mesh maker and runner added. Meshes pass every cell check on ONERA, F-8 and C608 | User asked for friction runs | none |
| 2026-12-18 18:54 | failed check | Pilot run of the original C608 at 0 deg missed the stopping rule: 2.95 orders, limit 3 | Lift and drag were steady. The rule was not changed | Pilot only |
| 2026-12-18 17:50 | setting | Control strength set to 3 after trying 10, 7, 5, 4, 3, 2 and 1.5 on NASA's F-8 only. Then frozen | First value gave 28 deg phase margin (limit 45). Value 3 gives 49 | Before any C608 control result |
| 2026-12-18 17:45 | check | Control method reproduces NASA's uncontrolled oblique-wing F-8: 52.25 deg of bank against 52 | Test of Claude's script on published data | none |
| 2026-12-18 17:20 | change | Main runs moved from the coarse to the medium mesh. 12 sideways runs, 4 Stage 3 runs and an F-8 friction run added | The real runs are on AWS, so PC memory is no longer the limit | Run list: 242 to 264 |
| 2026-12-18 17:20 | user decision | Pivot weight 250 kg, equal wetted wing area, 9 wing designs, Mach 1.40 limit, statute miles, one control method for every aircraft | User | The oblique wing changed from 57.7 to 45.0 m2 outline area (92.4 m2 wetted). The earlier oblique run is void and was repeated |
| 2026-12-18 04:18 | rule change | C608 mesh count limit 35% instead of 10% | Both aircraft must use the same cell sizes | C608 meshes. Waiting for the user's approval |
| 2026-12-18 04:18 | rule change | C608 stopping rule: density error 3 orders below its peak, instead of 6 below its start | Two points on a thin nozzle edge keep the error up | All C608 runs. Waiting for the user's approval |
| 2026-12-18 02:40 | failed check | Engine thrust at sea level, Mach 0.25: 11% low (limit 10%) | Simplified engine model | Takeoff only, which is not flown |
| 2026-12-18 02:40 | failed check | F-8 lift 0.04 to 0.05 too high (limit 0.03) | Missing friction suspected, not proven | Friction run added to the plan |
| 2026-12-18 02:40 | failed check | ONERA mesh error 19% (limit 2%) | Meshes too coarse: the shock still moves | Extra-fine mesh added to the plan |
| 2026-12-18 02:40 | error | Two flow runs crashed | Claude edited the settings template while runs were starting | Those runs were repeated |
| 2026-12-18 02:40 | error | C608 engine intake let air reach the fan at Mach 1.73 instead of 0.40 | Wrong kind of SU2 boundary setting chosen by Claude | All C608 runs before this. They were discarded. Drag had been 17% too high. Every run is now checked automatically |
| 2026-12-18 02:40 | error | Wrong pressure scaling in the ONERA comparison script | Claude assumed the air pressure is 1 in SU2's scaled output. It is 1/(1.4 M^2) | ONERA pressure errors changed from 0.095/0.080/0.075 to 0.080/0.066/0.061. SU2's lift and drag were not affected |
| 2026-12-17 23:25 | user decision | Oblique wing goes below the body. Two flow cases above the body test that choice | User | none |
| 2026-12-17 20:39 | error | RCAIDE test run 1: 5 of 10 checks failed | Claude set a wrong engine limit in the test rules. Corrected 20:40, run 2 passed 11 of 11 | Run 1 only. Both runs are kept |
| 2026-12-17 18:25 | change | Mission program changed from SUAVE to RCAIDE | Windows blocked SUAVE's old packages. Downloaded software is never edited | none |
| 2026-12-16 22:32 | user decision | Official C608 STEP file is the only aircraft shape | User | none |
| 2026-12-15 23:03 | change | Removed extrapolation outside tested angles | User: needs a published method | none |
| 2026-12-15 22:32 | user decision | No afterburner. Speeds an aircraft cannot reach are marked, not forced | User | none |
| 2026-12-15 22:28 | start | Project started: procedure, data flow, meshing guide | User request | none |

## Every saved version on GitHub

| Time | Commit | Message | Size of change |
|---|---|---|---|
| 2026-12-18 22:44:18 | [35d52c2](https://github.com/markcwbox-creator/School-Project/commit/35d52c294a85d0eef960499e638330f3dcf79b72d0f588d424993fcf814b2223) | Separate PC tests from real results so AWS can never reuse them; run SU2 and RCAIDE examples in Stage 0 | 89 files, 113 insertions, 93 deletions |
| 2026-12-18 21:54:09 | [b17fc44](https://github.com/markcwbox-creator/School-Project/commit/b17fc44c10139b61a589717b1082730f8cfb8ef34aa893ba60cb94634b4b778a) | Engine wall fix checked; C608 stopping rule needs a decision | 3 files, 6 insertions, 1 deletion |
| 2026-12-18 21:33:35 | [2384a82](https://github.com/markcwbox-creator/School-Project/commit/2384a82b256c374a50e0e90a500c33d4636963b6b3124d310340efdf8f678f98) | Friction runs, AWS verification stage, paste-ready Materials and Procedure; fix engine wall error | 50 files, 1885 insertions, 2056 deletions |
| 2026-12-18 19:42:45 | [b37b5d7](https://github.com/markcwbox-creator/School-Project/commit/b37b5d7ff7b779de4fa1b49afcec400fd3b3f730ecdea1fc9602c55cec6bf7bb) | Balance and automatic control for every aircraft; equal wetted wing area; 264-run plan; change log | 45 files, 2024 insertions, 739 deletions |
| 2026-12-18 04:18:49 | [5b57abc](https://github.com/markcwbox-creator/School-Project/commit/5b57abc8edd26182d99aa60412a9a1d36719c747ad600bdeed79c2d4402023b9) | First finished C608 runs for both aircraft; fixed fan-face pressure; C608 stopping rule | 21 files, 888 insertions, 38 deletions |
| 2026-12-18 02:40:05 | [382beb7](https://github.com/markcwbox-creator/School-Project/commit/382beb73c0d065d076f1a2f5cb915f366b931afa58d68cefef7b0d18c723857e) | Build the stack: shapes, meshes, runner, wind-tunnel checks, engine, mission, uncertainty, AWS package | 81 files, 7278 insertions, 76 deletions |
| 2026-12-17 23:25:14 | [f92a68c](https://github.com/markcwbox-creator/School-Project/commit/f92a68c21c27cbf810bbda03f2498274af4c58d8d9c2a967111dd10bec95a061) | Wing goes below the body; add Stage 3B above-body test of that choice (241 runs) | 7 files, 69 insertions, 11 deletions |
| 2026-12-17 23:20:22 | [d500d32](https://github.com/markcwbox-creator/School-Project/commit/d500d32f33209a50c492114586f73e2c07e825ac80886f09a3eaae6a449f90d2) | Measure NASA C608 and remove its wing; exact F-8 wind-tunnel points; engine choice and MIT table | 19 files, 2123 insertions, 82 deletions |
| 2026-12-17 22:01:46 | [b215add](https://github.com/markcwbox-creator/School-Project/commit/b215add90218a3559af30910dbb4fa5bbf1b10213979d6690434e20e37e7bd21) | Full paste-ready procedure with exact 238-run matrix; ONERA M6 benchmark passed; engine table search | 15 files, 1941 insertions, 17 deletions |
| 2026-12-17 20:55:02 | [e5efed0](https://github.com/markcwbox-creator/School-Project/commit/e5efed0f146269e29c13e0f4825ca98be868610e02443725057b4af3f46a2d62) | First RCAIDE test, run 2: 11 of 11 mission checks pass; write-up includes run 1 failure | 20 files, 875 insertions, 6 deletions |
| 2026-12-17 20:40:45 | [2e5d533](https://github.com/markcwbox-creator/School-Project/commit/2e5d533ea99eaa965ce54339d4899977974ac1a09f2529f0bb708b27de9e8dba) | First RCAIDE test: correct the engine limit (my error) and add a sharper check, before run 2 | 2 files, 46 insertions, 15 deletions |
| 2026-12-17 20:39:46 | [d20f3b3](https://github.com/markcwbox-creator/School-Project/commit/d20f3b3877a7c31180f9b967582907aa6ee74b2da54545f323fd756a66177a87) | First RCAIDE test, run 1: raw results as they came out (5 of 10 mission checks FAILED) | 17 files, 806 insertions |
| 2026-12-17 19:59:50 | [fdf7cae](https://github.com/markcwbox-creator/School-Project/commit/fdf7cae788a8783e441ffdf5b73e4135644bde3a6a8fc6425ba00e3af6cb5082) | First RCAIDE test: pass/fail rules, table reader and container recipe, committed before any run | 4 files, 282 insertions |
| 2026-12-17 19:44:46 | [f4d36b2](https://github.com/markcwbox-creator/School-Project/commit/f4d36b273e791d310d65ae66e2842b7bd3814f402b7ca32d343f9a463fcfd77c) | Add rule S8: everything must be human-auditable; correct liability statement | 1 file, 15 insertions, 1 deletion |
| 2026-12-17 19:41:07 | [2723898](https://github.com/markcwbox-creator/School-Project/commit/27238982889414b3370677cd52f7fa62a1fa1f2b3a0f5e0adb53795a62ce121a) | Record geometry decisions: 0.5% tolerance, wing area fixed, wing volume reported | 2 files, 21 insertions |
| 2026-12-17 19:36:01 | [369dc41](https://github.com/markcwbox-creator/School-Project/commit/369dc416270db689a6a766768a009de75d74b153306c3d49efa1acce0d42b892) | Record RCAIDE install test: blocked on native Windows | 7 files, 191 insertions, 12 deletions |
| 2026-12-17 18:53:06 | [b24318f](https://github.com/markcwbox-creator/School-Project/commit/b24318f566827e2caf81ce37d2a55dec7febeac39a80596b57d22b98360de951) | Add RCAIDE paper (CC BY 4.0) and check it against the code | 3 files, 15 insertions, 1 deletion |
| 2026-12-17 18:25:40 | [7d94069](https://github.com/markcwbox-creator/School-Project/commit/7d9406928a08f24fe9442d79cac266e3571c879c7a54267fbdc955f39bc75cca) | Switch mission tool to RCAIDE: review with checkable code links | 5 files, 118 insertions, 11 deletions |
| 2026-12-17 16:35:22 | [818758d](https://github.com/markcwbox-creator/School-Project/commit/818758d76ad55f86104271d71544af2dbb4e026ce0f06196bf3d1634f247497c) | SUAVE environment: plan, setup script, test and findings; F-8 calibration case plan | 9 files, 303 insertions |
| 2026-12-17 00:22:24 | [3e39dc1](https://github.com/markcwbox-creator/School-Project/commit/3e39dc18ec0b3dc895428eb3491d1edc8de16b657cd51ba0a6ae730e841bd444) | Add full printable project brief (25 pages) | 3 files, 566 insertions |
| 2026-12-17 00:14:49 | [04485b3](https://github.com/markcwbox-creator/School-Project/commit/04485b34337998e7f27d2996f43d80c4ebf5b79940078bd654cfd8a012770eca) | Add security/liability DO-NOT-DO rules with automatic check; F-8 OWRA calibration case and NASA reports | 9 files, 306 insertions |
| 2026-12-16 22:32:23 | [a2343d2](https://github.com/markcwbox-creator/School-Project/commit/a2343d2f2b92c1384481383d38721300ec910b0f4f5fa480bab56aa119a11075) | Add materials list; record stack, geometry and speed-limited decisions | 3 files, 379 insertions, 57 deletions |
| 2026-12-15 23:03:22 | [f4209e7](https://github.com/markcwbox-creator/School-Project/commit/f4209e74b9385407c4907513d87ee8e1a5ffe8253a590c8e97d6abc990adf85e) | Remove AoA extrapolation; add published justification and SUAVE option | 12 files, 275 insertions, 208 deletions |
| 2026-12-15 22:49:44 | [1e1d141](https://github.com/markcwbox-creator/School-Project/commit/1e1d141dfa7d3337a0351cc031c39065e9d2cd0de91cc9a4f38efba7b9116247) | Add printable project guide and narrow angle-of-attack scope rule | 5 files, 526 insertions, 1 deletion |
| 2026-12-15 22:37:21 | [50a8220](https://github.com/markcwbox-creator/School-Project/commit/50a82208841f7b12a6cfebd0006c020edefbdd35f6334a42e0ed1514a999b896) | Add multi-fidelity angle-of-attack curves and dry-thrust reachability | 10 files, 435 insertions, 8 deletions |
| 2026-12-15 22:32:13 | [16f115d](https://github.com/markcwbox-creator/School-Project/commit/16f115d19e42607c299a529a78085d668d343e88b780e45d7953f48a58cabcc8) | Record decision: dry thrust only, unreachable points are flagged | 5 files, 13 insertions, 6 deletions |
| 2026-12-15 22:28:02 | [73a4a6a](https://github.com/markcwbox-creator/School-Project/commit/73a4a6a0bc3d45c7e79db3939d4d2a36a041156ae39f9c618621dabaf8e3a61c) | Set up oblique-wing C608 study: procedure, data flow, meshing guide, tooling | 17 files, 1678 insertions |
