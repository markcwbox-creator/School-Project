# Two-day plan: finish, review and submit the experimental design

**Goal:** everything is handed in on the evening of Sunday, 3 January. The morning of Monday, 4 January stays empty as a spare.

**How the work is split:** agents (AI helpers) search, compare and point to the exact place. You open that place, judge it and decide. No agent's finding goes into a document until you have said yes to it.

**Fixed before submission:** the question, hypothesis, variables, steps, pass rules, statistics and order of work.

**Set later, in writing and before Stage 1:** the large computer, the F-8 mesh levels and the final AWS estimate. They depend on a timing test. Every later change gets a date and a reason. Ask your teacher whether changes after 4 January are allowed.

## What is ready

| File | State |
|---|---|
| `Design_Document.pdf` (new, document 21) | Full draft of every section. Yellow passages need you |
| `Full_Procedure.pdf` | Complete. 5 steps wait for your mentor |
| `Materials.pdf` | Complete |

Your pasted document still described the old study in many places. The draft uses the current one. Its last section, the revision log, lists what changed.

## Friday evening, 1 January: start what takes waiting

1. **Send the mentor message** (below), with the computer questions.
2. **Ask your teacher** two things: may the computer and mesh details be changed after 4 January, and what file type should be handed in?
3. **Download three papers yourself** (Ma & Elham 2024; Xu et al. 2023; Sun et al. 2026) and put the PDFs in `Cited_PDFs`. The sites block automated reading. If you cannot get one legally, its claim comes out of the document.
4. **Say yes to the agents.** They work while you sleep.

| Agent | What it does | What you get |
|---|---|---|
| 1. Source finder | Finds the exact place behind every cited sentence in the design document | A check sheet: sentence, PDF file, page, where on the page, and whether the source really says it |
| 2. Paper reader | Reads the three papers you downloaded | Two or three possible findings for each, with the page |
| 3. Citation checker | Compares every entry with its title page or DOI record, and matches text and list both ways | A list of errors only |
| 4. Stranger | Reads the 95 steps without knowing the project | A list of steps it could not repeat, and why |
| 5. Strict grader | Grades the document against your checklist and the old feedback | Points lost, with the sentence that lost them |
| 6. Number checker | Compares run counts, limits, prices and dates across all files | A list of mismatches only |

## Saturday, 2 January: decide and check

| Block | You do | Helpers do meanwhile |
|---|---|---|
| Morning 1 | Answer the six decisions (below) | Write your answers into every file |
| Morning 2 | Source check, part 1: open each page on the check sheet for Sections 1 to 3. Mark it yes, no or unclear | Fix or remove every "no" |
| Midday | Choose one finding from each of the three papers and write it in your own words | Check your sentence against the page |
| Afternoon 1 | Read steps 1 to 47 (setup to Stage 2B). Mark every step you could not explain | Explain or rewrite the marked steps |
| Afternoon 2 | Read steps 48 to 95. Then check five rows of the run matrix against the lists of speeds and sweeps | The same |
| Evening | Go through the lists of the stranger and the grader. Say yes or no to each fix | Make the fixes you approved, run all checks, send new PDFs |

**Saturday is finished when** all decisions are made, all sources are marked, and you can explain every stage.

## Sunday, 3 January: finish and submit

| Block | You do | Helpers do meanwhile |
|---|---|---|
| Morning 1 | Source check, part 2: Sections 4 to 8 | Fix or remove every "no" |
| Morning 2 | Read the whole design document aloud. Rewrite every sentence you would not say | Check that your edits did not change a number or a claim |
| Midday | Ask one person to read Sections 1 to 3 and tell you what the study does | Second pass of the grader and the number checker |
| Afternoon 1 | Say yes or no to the last fixes. **After this, fix mistakes only** | Make the final PDFs |
| Afternoon 2 | Copy the design document into your Google Doc. Attach the procedure and the materials list. Go through the final checklist | Compare your finished file with the original |
| Evening | Submit. Then open the submitted copy and every attachment | Nothing |

**If you fall behind,** drop in this order: the second grader pass, then the run matrix rows, then reading the steps of Stages 6 and 7 closely. Never drop the source check, the decisions or the final read.

**Monday morning, 4 January:** only for an upload problem.

## Your six decisions

| # | Decision | Recommendation | Why |
|---|---|---|---|
| 1 | Hypothesis: how much less fuel? | At least 5% | 10% came from a wrong number. 5% is above the expected error of about 3.5%, but only if the meshes meet the 1% goal |
| 2 | Use the rule "supported only if the whole 95% interval is at or below −5%"? | Yes | Your feedback asked for a rule tied to the threshold. Step 94 keeps its simpler conclusions; this adds one |
| 3 | Leave the large computer and the F-8 mesh levels open until the timing test? | Yes, with the rule: fixed in writing before Stage 1 | You may still get a free computer. On AWS, coarser F-8 meshes (below) would be needed |
| 4 | Time limit of the backup mesh: 45 or 65 days? | 65 days if one PC does it all | At 45 days, 37 runs are removed |
| 5 | Can you borrow computers? | Say "not confirmed" unless you have a written yes | With one PC the study ends in May |
| 6 | At what total does AWS spending stop for good? | $600 | The procedure says $850, and you do not want to get near $1,000. The cheaper plan is estimated at $540, so at $600 some runs may be lost |

**About decision 1:** early design tests suggest the oblique wing may not win. They used one starting wing, no friction and not the same lift, so they are not a result. Do not change the hypothesis because of them. Base it on the published sources, and report whatever happens.

## Message for the mentor

> My experimental design is due on 4 January and I have a few questions. May I:
>
> 1. Use the average of the last 1,000 steps when a simulation keeps wobbling slightly and never settles completely?
> 2. Accept a mesh error in drag of up to 3% if I cannot reach my 1% goal, as long as I report it?
> 3. For the difference between the two aircraft, accept a mesh error of 1 percentage point, or up to 3 with your permission?
>
> Also, do you or a colleague work at a U.S. college or university? The ACCESS program gives free supercomputer time to researchers there, and a high school student may work on a project they lead.
>
> Is there a Linux computer or cluster I could use? I need:
>
> - 64 or more real processor cores (Intel or AMD) and at least 128 GB of memory; 384 GB or more for one or two runs
> - very roughly 35,000 to 45,000 core-hours, over several weeks
> - Docker or Apptainer, 200 GB of disk, and jobs of 1 to 4 days
>
> Is it free, may a high school student use it, and could I run a short timing test first?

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
