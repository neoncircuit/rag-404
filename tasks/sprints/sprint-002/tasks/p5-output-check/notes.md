# Scratchpad & Notes

## Observations

- Test-first run failed on ordinary plaintiff/ruling/apostrophe/stop-word cases.
- Implemented `_text_keywords()` and updated `_check_topic_divergence()` only.
- Kept `_check_injection_influence()` and `_check_data_exfiltration()` unchanged.
- The stop word list is preserved as a module constant with the existing entries.

## Verification

- Scoped tests: 26 passed.
- Full check: 522 passed, 14 deselected.
- `_text_keywords()` is 18 lines; `_check_topic_divergence()` is 31 lines.
