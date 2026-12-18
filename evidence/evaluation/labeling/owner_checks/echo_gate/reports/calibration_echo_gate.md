# Calibration: echo_gate vs the person

**Verdict: REJECT**

- Items compared: 65 (47 agree)
- Agreement: 72.3% (95% interval 59.8% to 82.7%)
- Cohen's kappa: 0.39
- Saying 'D': person 43.1%, model 15.4%

## Gate

| Condition | Result | Detail |
|---|---|---|
| agreement | failed | agreement 72.3% < 80.0% |
| ci_lower_bound | failed | 95% interval lower bound 59.8% < 75.0% |
| no_directional_bias | failed | McNemar p = 0.000 < 0.05 (false alarms: 0, misses: 18): the model says 'D' less often than the person |

## Per label

| Label | Person | Model | Both | Precision | Recall |
|---|---|---|---|---|---|
| D | 28 | 10 | 10 | 100.0% | 35.7% |
| not D | 37 | 55 | 37 | 67.3% | 100.0% |

## Confusion (rows: person, columns: model)

| Person \ Model | D | not D |
|---|---|---|
| D | 10 | 18 |
| not D | 0 | 37 |

## Agreement per stratum

| Stratum | Items | Agree | Rate |
|---|---|---|---|
| A-C | 36 | 32 | 88.9% |
| D | 29 | 15 | 51.7% |

## Disagreements (18)

| Key | Stratum | Person | Model |
|---|---|---|---|
| voices-01.off:2:player_6:1 | A-C | D | not D |
| voices-01.on:2:player_1:1 | D | D | not D |
| voices-02.off:3:player_3:1 | D | D | not D |
| voices-02.off:4:player_5:1 | D | D | not D |
| voices-02.on:3:player_6:1 | A-C | D | not D |
| voices-03.off:2:player_9:1 | A-C | D | not D |
| voices-03.off:3:player_10:1 | D | D | not D |
| voices-03.off:5:player_3:2 | D | D | not D |
| voices-03.on:3:player_5:1 | D | D | not D |
| voices-04.off:2:player_3:1 | A-C | D | not D |
| voices-04.off:4:player_2:2 | D | D | not D |
| voices-05.on:4:player_5:1 | D | D | not D |
| voices-06.off:2:player_7:1 | D | D | not D |
| voices-07.off:2:player_3:1 | D | D | not D |
| voices-07.off:2:player_6:2 | D | D | not D |
| voices-07.on:2:player_1:1 | D | D | not D |
| voices-07.on:5:player_9:1 | D | D | not D |
| voices-08.on:2:player_6:1 | D | D | not D |
