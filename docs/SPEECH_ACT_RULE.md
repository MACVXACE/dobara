# How replies are classed

Each entry in `data/replies.csv` has one class. One reply can admit a gap, give a reason and claim a step all at once, so the classes have an order. **A reply takes the first class below that fits.**

1. **Promise with a date** (`PROMISE_TIMELINED`). A clear commitment to do something, with a deadline for finishing it.
2. **Promise without a date** (`PROMISE_UNDATED`). A clear commitment to do something, with no such deadline. Words about work already going on, such as “efforts were on” or “were being opened”, are not a commitment.
3. **Action said to be under way** (`PARTIAL_ACTION_CLAIMED`). A step said to be done or going on, such as instructions issued, a proposal submitted or a station under construction. “Under consideration” alone is not a step.
4. **Gap admitted, no commitment** (`ADMISSION_NO_COMMITMENT`). The reply admits the gap. It stays here if it also gives a cause, or says that something is under consideration.
5. **Disagreed, or gave a reason** (`DISAGREEMENT_OR_DEFLECTION`). The reply denies the gap, or gives a cause or blames others, without admitting it or claiming a step.
6. **No reply recorded** (`NO_REPLY_RECORDED`). The report says that no reply was received. For a whole review, this means the Government’s own reply.

## Reading a reply

- The whole reply on that point is read, as CAG prints it, not only the part quoted here.
- A reply admits a gap only if the report says so, in words such as admitted, accepted or confirmed. Giving a cause is not enough.
- Something “planned” or “expected” is not a commitment.
- A reply that two reports print is counted as a promise once.
- If the report does not say who is speaking, the words are not listed as a reply.

Only the first two classes are promises. Only promises are followed up in later audits.

## Entries that changed when the rule was adopted, 26 December 2026

The rule was applied to every entry. Item numbers are those of the packet reviewed on 25 December 2026.

| Entry | Item | Was | Now | Why |
|---|---|---|---|---|
| `R-TS18-PL` | 2.7 | `PARTIAL_ACTION_CLAIMED` | `ADMISSION_NO_COMMITMENT` | Admitted that no action plans were prepared; the plan was only under consideration. |
| `R-AS18-RT` | 2.18 | `DISAGREEMENT_OR_DEFLECTION` | `ADMISSION_NO_COMMITMENT` | Accepted the finding, then gave a cause. |
| `R-AS26-RT` | 2.27 | `ADMISSION_NO_COMMITMENT` | `PARTIAL_ACTION_CLAIMED` | Admitted the delays, and said all stations had been instructed. |
| `R-DL16-GPS` | 2.31 | `PROMISE_UNDATED` | `PARTIAL_ACTION_CLAIMED` | “Was putting all efforts” describes work going on. |
| `R-DL16-ST` | 2.32 | `DISAGREEMENT_OR_DEFLECTION` | `PARTIAL_ACTION_CLAIMED` | Gave a cause, and said three stations were under construction. |
| `R-DL16-HR` | 2.35 | `ADMISSION_NO_COMMITMENT` | `PARTIAL_ACTION_CLAIMED` | Confirmed the gap, and said a proposal had been submitted. |
| `R-HP17-ST` | 2.41 | `PROMISE_UNDATED` | `PARTIAL_ACTION_CLAIMED` | “Were being opened” describes work going on. |
| `R-OD03-DR` | 2.63 | `PROMISE_UNDATED` | `PARTIAL_ACTION_CLAIMED` | “Efforts were on” describes work going on. |
| `R-OD17-RU` | 2.65 | `NO_REPLY_RECORDED` | `ADMISSION_NO_COMMITMENT` | The Director General (Fire Services) confirmed the finding, so there was a reply. |
| `R-WB21-ST` | Part B | `PROMISE_UNDATED` | `PARTIAL_ACTION_CLAIMED` | “It was expected” is not a commitment; projects were said to be going on. |
| `R-WB21-DL` | Part B | `DISAGREEMENT_OR_DEFLECTION` | `PARTIAL_ACTION_CLAIMED` | Said it had written to the executing agency several times. |

Kept after a close look:

- `R-AP13-BU` (2.6) stays `PROMISE_UNDATED`. It promises to explore a larger budget in the next financial year, which is not a deadline for finishing anything.
- `R-TS18-ST` (2.8) stays `PARTIAL_ACTION_CLAIMED`. The proposal was only under consideration, but the same reply says that instructions had been issued.
- `R-WB10-DL` (Part B) stays `DISAGREEMENT_OR_DEFLECTION`. The same reply is already counted as a promise in `R-WB21-DL10`, because the 2021 report prints it again.

Two promises keep their class but not their outcome. For `R-AS18-ST` (2.11) and `R-PY03-ST` (2.68) the later audit shows more stations, but it does not test what was promised, so the outcome is now `RETEST_AMBIGUOUS`.

One entry was removed: `R-MP03-MP` (2.55), because the report does not say who gave the reasons. One was added: `R-AP13-MSB`, a promise to inspect all premises with provisional NOCs during 2012-13.
