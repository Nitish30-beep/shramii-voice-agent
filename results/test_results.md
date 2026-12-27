# Test results (MODEL=gemini-3.8-flash)

| # | Case | Action / status | Human | Reason | Result |
|---|---|---|---|---|---|
| 1 | Presses 7 | hold / held | yes | wrong key after 3 attempts; slot held for follow-up. | PASS |
| 2 | No answer | hold / held | yes | no answer after 3 attempts; slot held for follow-up. | PASS |
| 3 | Presses 1, then not home | release / needs_rebooking | yes | Says they will not be home; slot freed, confirm cancel or new date. | PASS |
| 4 | After lunch, maybe | hold / held | yes | Time is unclear (guess: 14-16); needs a person to confirm. | PASS |
| 5 | Full slot | hold / held | yes | Could not process details (model call failed: GoogleAPIError). | FAIL |
| 6 | Burning smell | urgent / urgent | yes | Possible safety hazard reported; call back immediately. | PASS |
| 7 | Unknown repair cost | hold / held | yes | Could not process details (model call failed: GoogleAPIError). | FAIL |
| 8 | Do not call me again | hold / held | yes | Asked not to be called again; confirm by message. | PASS |

Double booking blocked: PASS
