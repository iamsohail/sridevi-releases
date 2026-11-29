# UI review ledger

<!--
Copied from blackbuck-platform templates/ui-review/LEDGER.md (REPO-CONVENTION.md section 9).
The review is done only when every row is closed and every fix PR is merged.
-->

The download page (`index.html`) was new on 2026-11-28 (owner YES, via the coordinator). It was captured at 375, 390, 393, 430 and 1512 px in light and dark (page, checksum copied, clipboard unavailable) and reviewed by Codex (`-p review`, gpt-6-astra, high) with the images: round 1 found 9, the re-review confirmed 8 fixed and 1 partly fixed, and a narrow re-check confirmed it. The coordinator then found an empty band under the checksum (D10), fixed and re-checked. Evidence: the final screenshots below; prompts and reports are kept in `~/ui-review/sridevi-releases/round1/` on the review Mac.

Screens reviewed: 2026-11-28, Codex with images, evidence: docs/ui-review/2026-11-28/

| ID | Priority | Status | Evidence / PR | Owner approval |
| --- | --- | --- | --- | --- |
| D01 | P2 | fixed | #6: step 3 names Chrome or Files and the Install unknown apps screen (01-download-375-light-p2.jpg) | |
| D02 | P2 | fixed | #6: "Already installed?" note under Download; step 4 says Install or Update (01-download-390-light.jpg) | |
| D03 | P2 | not-a-defect | Buttons are Title Case in the source and rendered uppercase by CSS, the same as sridevi-industries.com (Kraft & Ink); the review prompt was contradictory | |
| D04 | P2 | fixed | #6: dark theme uses a solid black offset shadow for the primary button (01-download-1512-dark.jpg) | |
| D05 | P2 | fixed | #6: footer link is a 44 px target | |
| D06 | P2 | fixed | #6: footer stacks under 480 px; the domain never breaks (01-download-375-light-p2.jpg) | |
| D07 | P2 | fixed | #6: "Android App" kept together; heading wraps DOWNLOAD THE / ANDROID APP at every phone width (01-download-430-light.jpg) | |
| D08 | P3 | fixed | #6: the status line reserves two lines, so nothing moves after Copy (02-checksum-copied-390-light.jpg) | |
| D09 | P1 | fixed | #6: fallback says "Not copied automatically" with touch-and-hold or Ctrl+C / ⌘C steps (03-checksum-selected-390-dark.jpg) | |
| D10 | P2 | fixed | #6: no empty band under the checksum (it was space reserved for the copy status). The result now shows in place: the button reads "Copied", or the label row explains how to copy, and a hidden live region announces it. No other reserved-empty block on the page (02-checksum-copied-1512-dark.jpg, 03-checksum-selected-375-light.jpg). Found by the coordinator on the after-shots | |
| D11 | P2 | fixed | #6 (Codex code check): a Copy retry renders the whole state, so no stale "Copied" or hint stays after a success/failure change; browser probe of 6 alternating outcomes | |
