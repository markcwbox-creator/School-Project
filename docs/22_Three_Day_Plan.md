# Three-day plan: finish, review and submit the experimental design

**Goal:** everything is handed in on the evening of Sunday, 3 January. The morning of Monday, 4 January stays empty as a spare.

## What is ready

| File | State |
|---|---|
| `Design_Document.pdf` (new, document 21) | Full draft of every section. Yellow passages need you |
| `Full_Procedure.pdf` | Complete. 5 steps wait for your mentor |
| `Materials.pdf` | Complete |

Your pasted document still described the old study in many places. The draft uses the current one. Its last section, the revision log, lists what changed.

## Friday, 1 January: decide

1. **Send the mentor message** (below). Do this first, because you cannot control how fast they answer.
2. **Answer the five decisions** (below) in the chat. Short answers are enough, for example "1 yes, 2 yes, 3 $500".
3. **Read Sections 1 to 3** of the design document. Change any sentence you would not say or could not explain.
4. **Open the three papers Claude could not open** (Ma & Elham; Xu; Sun). Write one finding and its page for each.

*Claude then writes in your answers and sends new PDFs.*

## Saturday, 2 January: check

1. **Read the 95 steps** (`Full_Procedure.pdf`, pages 1 to 27). For each stage, ask: could a stranger do this? Write down every step that is unclear.
2. **Read Sections 4 to 8** of the design document.
3. **Check the sources you lean on most** (below). Open each page and confirm the sentence.
4. **Skim the run matrix** (from page 33). Check five rows of your choice against the lists of speeds and sweeps.

*Claude fixes everything you wrote down and sends the final PDFs.*

## Sunday, 3 January: finish and submit

1. **Morning:** copy `Design_Document.html` into your Google Doc. Attach `Full_Procedure.pdf` and `Materials.pdf`.
2. **Read it once from start to end**, out loud. Ask one other person to read Sections 1 to 3 and tell you what the study does.
3. **Afternoon:** go through the final checklist. After this, fix mistakes only. Do not add anything new.
4. **Evening:** submit, then open the submitted copy to make sure every file opens.

## Your five decisions

| # | Decision | Recommendation | Why |
|---|---|---|---|
| 1 | Hypothesis: how much less fuel? | At least 5% | 10% came from a wrong number. 5% is above the expected error of about 3.5%, but only if the meshes meet the 1% goal |
| 2 | Use the rule "supported only if the whole 95% interval is at or below −5%"? | Yes | Your feedback asked for a rule tied to the threshold. Step 94 keeps its simpler conclusions; this adds one |
| 3 | F-8 meshes on AWS | One skin level coarser (below) | The smaller AWS plan is approved, but the F-8 meshes are larger than assumed: about $740 instead of $445 |
| 4 | Time limit of the backup mesh: 45 or 65 days? | 65 days if one PC does it all | At 45 days, 37 runs are removed |
| 5 | Can you borrow computers? | Say "not confirmed" unless you have a written yes | With one PC the study ends in May |

**About decision 1:** early design tests suggest the oblique wing may not win. They used one starting wing, no friction and not the same lift, so they are not a result. Do not change the hypothesis because of them. Base it on the published sources, and report whatever happens.

## Message for the mentor

> My experimental design is due on 4 January and I have three questions. May I:
>
> 1. Use the average of the last 1,000 steps when a simulation keeps wobbling slightly and never settles completely?
> 2. Accept a mesh error in drag of up to 3% if I cannot reach my 1% goal, as long as I report it?
> 3. For the difference between the two aircraft, accept a mesh error of 1 percentage point, or up to 3 with your permission?
>
> Also, do you or a colleague work at a U.S. college or university? The ACCESS program gives free supercomputer time to researchers there, and a high school student may work on a project they lead.

**If there is no answer by Sunday afternoon:** submit with the five steps still marked DRAFT. Without permission the procedure already uses the strict rules, so it is still complete.

## Sources to check yourself

| Sentence in the draft | Open | Look at |
|---|---|---|
| Best sweep 30°, 45°, 60° as speed rises | Kennelly et al. (1999) | Pages 7–8 |
| Best sweep 30° at Mach 0.85, 60° at Mach 1.40; AD-1 flew 1979–1982 | Liu et al. (2026) | Sections 5 and 1 |
| Little or no gain at Mach 0.95 | Hopkins & Yee (1977) | Abstract |
| Lift-to-drag ratio rose from 9.0 to 13.8 | Graham et al. (1973) | Page 5 |
| Long wings have less induced drag | NASA Glenn Research Center (n.d.) | Paragraph on aspect ratio |
| How the uncertainty is combined | Taylor & Kuyatt (1994) | Section 5.1 |

Claude read all of these. The PDFs are in the `Cited_PDFs` folder on your PC, except the NASA Glenn web page. Write each one you check into the revision log.

## Final checklist

- No yellow text is left, except the five steps waiting for the mentor.
- Every source in the text is in the list, and every source in the list is in the text.
- The same numbers appear in all three files: 448 runs, 95 steps, Mach 1.40, 1% mesh error.
- Nothing is left from the old plan: VSPAERO, JSBSim, Kaggle, Mach 2.0, violin plots.
- The revision log is complete.
- Your name, class and date are on the first page.

## AWS: fitting $1,000, aiming for $400

The smaller plan was approved on 1 January and is in the procedure: 8 high-resolution runs of the C608 instead of 24, on the coarse skin, on spot computers.

**Second correction, 1 January:** the cost given with that plan ($235, $445 or $865) was too low. It assumed 35 million points for the six F-8 friction runs, based on an old, smaller mesh. The F-8 meshes were then built with today's rules (meshes only, no flights):

| F-8 skin | Triangles | Friction mesh (estimate) | Memory (estimate) |
|---|---|---|---|
| Coarse | 443,100 | 9 million points | 66 GB |
| Between | not built; about 610,000 | 12 million | 90 GB |
| Medium | 840,924 | 17 million | 124 GB |
| Fine | 1,616,324 | 32 million | 239 GB |

The six runs add up to about 104 million points. The medium and fine ones do not fit the 128 GB computer.

| Plan | Steps per run: 5,000 | 10,000 | 20,000 (most allowed) |
|---|---|---|---|
| In the procedure now | $380 | $740 | $1,450 |
| **PROPOSED: F-8 one skin level coarser** | **$280** | **$540** | **$1,050** |
| The same, without the two Mach 1.05 runs | $250 | $475 | $925 |

**The proposal (not in the procedure yet):** the F-8 mesh test uses an extra-coarse, coarse, between and medium skin instead of coarse to fine. The F-8 runs at Mach 0.80 and 1.20 use the coarse skin, the same level as the C608. All six F-8 runs stay. Only the medium one needs a 256 GB computer. What it costs: the finest F-8 mesh is less fine, so the measured mesh error is probably larger and may fail the limit of step 33.

**What the approved plan gives up:** the C608 is not checked at high resolution at Mach 0.50, 0.80 and 1.20, at +4°, or at aspect ratios 1 and 20. Its high-resolution mesh error is borrowed from the F-8. Both must be stated as limits.

**How it was worked out:** points = skin triangles × 20 (old F-8 mesh: 19.3); 7.4 GB for each million points. C608: 84 million points for 8 runs. ONERA: 15 million for 4 runs (only its coarse mesh was built with today's rules). Speed = SU2's small friction example on this PC (5.2 seconds per step per million points), 6 times faster on c7a (assumed). Prices per hour: about $1.00 for spot c7a.16xlarge (comparison sites showed $0.74 to $1.38); $1.30 assumed for a 256 GB spot computer. 20 hours added for the friction-free fine runs, then 30% for stops, setup and mistakes. Nothing was timed on AWS, so this can still be wrong by a factor of two. The stops at $400 and $850 (steps 7 and 47) hold whatever the estimate says.
