# Calibration: readers vs the person

**Verdict: REJECT**

- Items compared: 65 (53 agree)
- Agreement: 81.5% (95% interval 70.0% to 90.1%)
- Cohen's kappa: 0.72
- Bias test skipped: no positive label configured

## Gate

| Condition | Result | Detail |
|---|---|---|
| agreement | passed | agreement 81.5% >= 80.0% |
| ci_lower_bound | failed | 95% interval lower bound 70.0% < 75.0% |
| no_directional_bias | not_applicable | bias test skipped |

## Per label

| Label | Person | Model | Both | Precision | Recall |
|---|---|---|---|---|---|
| A | 1 | 2 | 1 | 50.0% | 100.0% |
| B | 19 | 18 | 14 | 77.8% | 73.7% |
| C | 17 | 16 | 14 | 87.5% | 82.4% |
| D | 28 | 29 | 24 | 82.8% | 85.7% |

## Confusion (rows: person, columns: model)

| Person \ Model | A | B | C | D |
|---|---|---|---|---|
| A | 1 | 0 | 0 | 0 |
| B | 0 | 14 | 1 | 4 |
| C | 0 | 2 | 14 | 1 |
| D | 1 | 2 | 1 | 24 |

## Agreement per stratum

| Stratum | Items | Agree | Rate |
|---|---|---|---|
| A-C | 36 | 29 | 80.6% |
| D | 29 | 24 | 82.8% |

## Disagreements (12)

| Key | Stratum | Person | Model |
|---|---|---|---|
| voices-01.off:2:player_6:1 | A-C | D | B |
| voices-02.on:3:player_6:1 | A-C | D | A |
| voices-03.off:2:player_9:1 | A-C | D | C |
| voices-03.off:5:player_8:1 | A-C | C | B |
| voices-03.on:4:player_5:2 | D | B | D |
| voices-03.on:5:player_2:1 | A-C | C | B |
| voices-03.on:5:player_4:1 | D | B | D |
| voices-04.off:2:player_3:1 | A-C | D | B |
| voices-04.off:3:player_3:1 | D | C | D |
| voices-04.off:3:player_7:2 | D | B | D |
| voices-04.on:4:player_6:1 | D | B | D |
| voices-07.off:5:player_2:1 | A-C | B | C |
