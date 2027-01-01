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
| 3 | AWS spending limit | Your choice | The rough estimate is $1,400 to $5,500. It has never been measured |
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
> Also, the high-resolution runs may cost roughly $1,400 to $5,500 on AWS. What limit should I plan for?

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
- The same numbers appear in all three files: 482 runs, 95 steps, Mach 1.40, 1% mesh error.
- Nothing is left from the old plan: VSPAERO, JSBSim, Kaggle, Mach 2.0, violin plots.
- The revision log is complete.
- Your name, class and date are on the first page.

## How the AWS estimate was made

- Price: $2.856 an hour for c7i.16xlarge (Linux, eastern United States), from two price-comparison sites on 1 January 2027, not from Amazon.
- Speed: SU2's small friction example took 1.8 minutes for 450 steps on 46,417 points on this PC. The AWS computer has four times as many cores, so it is assumed to be four times faster.
- Size: ONERA 1.1 million points and F-8 3.5 million points (built). The C608 is **assumed** to need 10 million; its mesh size was not recorded.
- Steps: 5,000 (low end) or all 20,000 (high end) for each of the 34 high-resolution runs, plus about 20 hours for the 8 others.
