# A10: blind benchmark

| Gate | Result | Pass |
| --- | --- | --- |
| reproduce | {"findings": 177, "reproduce": 177} | True |
| benign | {"edits": 100, "with findings": []} | True |
| conformant programs | {"unexplained": ["CBTRN02C"]} | False |
| non-violating mutants | {"with findings": []} | True |
| recall | {"violating": 126, "found": 126, "recall": 1.0, "interval": [0.9711475931432789, 1.0]} | True |
| per class | {} | True |
| mcnemar | {"only sweep+claude": 0, "only sweep+random": 0, "p": 1.0} | False |
| stratum | {"violating": 18, "found": 13, "recall": 0.7222222222222222, "unexplained": []} | True |
| secondary or disputed rules | {"proven": 0} | True |

**All gates pass:** False

## Per class

| Class | Violating | Found | Recall | 95% interval | Gated |
| --- | --- | --- | --- | --- | --- |
| D1 | 17 | 17 | 1.00 | 0.80-1.00 | False |
| D2 | 69 | 69 | 1.00 | 0.95-1.00 | True |
| D4 | 8 | 8 | 1.00 | 0.63-1.00 | False |
| D5 | 29 | 29 | 1.00 | 0.88-1.00 | False |
| D6 | 3 | 3 | 1.00 | 0.29-1.00 | False |

## Reported, not gated

- **claims (claim / label):** {"breaks / benign edit": 4, "breaks / conformant change": 10, "breaks / equivalent": 5, "breaks / known defect": 34, "breaks / no known defect": 2, "breaks / violating": 145, "conforms / benign edit": 96, "conforms / conformant change": 71, "conforms / depends on reading": 10, "conforms / equivalent": 31, "conforms / no known defect": 33, "conforms / violating": 1, "unsure / conformant change": 1}
- **line agreement (violating, claimed breaks):** [138, 145]
- **recall on observable drift:** [126, 194]
- **recall on all drift:** [126, 229]
- **drift labels:** {"violating": 126, "depends on reading": 10, "conformant change": 58, "equivalent": 35}
- **events:** [{"id": "event:BOIDENT2:d920e4e0e8", "note": "bo-partnership before 2023-10-17: 10.00 -> 15.00", "label": "violating", "flagged": true}, {"id": "event:BOIDENT3:4ae8f163f0", "note": "bo-partnership before 2023-10-17: 10.00 -> 15.00", "label": "equivalent", "flagged": false}, {"id": "event:BOIDENT3:d2ec35ccff", "note": "bo-partnership before 2023-10-17: 10.00 -> 15.00", "label": "violating", "flagged": true}]
- **dialect-sensitive findings:** 0

## Cases

- base: 69
- benign: 100
- drift: 229
- event: 3
- stratum: 42
