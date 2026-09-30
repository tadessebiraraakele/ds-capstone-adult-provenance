# Data dictionary

| Column | Type | Description | Missing encoding | Value range |
|---|---|---|---|---|
| `age` | int | Age in years | None | 17-90 (90 may be top-coded) |
| `workclass` | categorical | Employment type | '?' (~5.6% in train) | 8 levels |
| `fnlwgt` | int | Final sampling weight (people the row represents) | None | > 1 |
| `education` | categorical | Highest education level (label) | None | 16 levels |
| `education-num` | int | Ordinal code of education (1:1 with education) | None | 1-16 |
| `marital-status` | categorical | Marital status | None | 7 levels |
| `occupation` | categorical | Occupation group | '?' (~5.7% in train) | 14 levels |
| `relationship` | categorical | Household relationship (Husband/Wife encode sex) | None | 6 levels |
| `race` | categorical | Race | None | 5 levels |
| `sex` | categorical | Sex recorded (binary in this file) | None | Male, Female |
| `capital-gain` | int | Capital gains | None | 0-99999 (99999 = suspected top-code) |
| `capital-loss` | int | Capital losses | None | 0-4356 |
| `hours-per-week` | int | Usual weekly hours worked | None | 1-99 |
| `native-country` | categorical | Country of origin | '?' (~1.8% in train) | 41 levels |
| `income` | categorical | TARGET: income class | None | <=50K, >50K |
