# Data Lineage, Cleaning & Reconciliation Log

**Author:** Bùi Nhất Phong (`bnphongdata`)  
**Dataset:** `ab_test.csv` (Gamelytics Mobile Analytics)

## 1. Ingestion & Defensive Checks

| Check | Specification / Result |
|---|---|
| Source File | `ab_test.csv` (4,350,908 bytes) |
| Delimiter & Encoding | Semicolon (`;`), `utf-8-sig` |
| Schema | `user_id` (int64), `revenue` (float64/integer values), `testgroup` (`a`, `b`) |
| Row Count (Raw → Clean) | `404,770` → `404,770` (0 dropped) |
| Unique Users | `404,770` (`user_id` contiguous `1` to `404,770`) |
| Null Values | `0` across all 3 columns |
| Duplicate `user_id` / Cross-Group Contamination | `0` duplicates, `0` users appearing in both `a` and `b` |
| Negative / Non-Integer Revenue | `0` negative rows, `0` fractional values |
| Total Revenue (Raw == Clean) | `10,557,792` (`5,136,189` in `a` + `5,421,603` in `b`) |

## 2. Derived Forensic Segmentation

No records were deleted during cleaning. To expose bimodal distribution risk without discarding valid observations, paying users (`revenue > 0`) were tagged into analytical segments:

```python
if revenue == 0:
    segment = f"{testgroup}_non_payer"
elif testgroup == "a" and revenue > 1000:
    segment = "a_whale"           # 123 users: 37,293 – 37,433 (Sum: 4,590,252)
elif testgroup == "a":
    segment = "a_standard_payer"  # 1,805 users: 200 – 400 (Sum: 545,937)
else:
    segment = "b_payer"           # 1,805 users: 2,000 – 4,000 (Sum: 5,421,603)
```

## 3. Reconciliation Gates

- `Group A Standard (545,937) + Group A Whales (4,590,252) == Group A Total (5,136,189)` → **PASS**
- `Group A Total (5,136,189) + Group B Total (5,421,603) == Grand Total (10,557,792)` → **PASS**
- `ARPU == Conversion Rate × ARPPU` for both Group A (`25.4137`) and Group B (`26.7513`) → **PASS**
- **PII Check:** Dataset contains only anonymized numeric `user_id`s (`1..404,770`), no emails, names, phones, or addresses.
