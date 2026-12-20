# Deadlock Q1 Patch Integration Audit

Date: 2026-12-05

## Inputs
- Original archive: Deadlock_PACKAGE_CORRECT(1).zip
- Original archive SHA-256: dfab532ce60425ef2f78852488c16af9eb7c4852da46548a630d5494476d0f2c
- Patch archive: Deadlock_Q1_Simulator_Corrections(1).zip
- Patch archive SHA-256: 25defd43725e1e15a81737a4c6f180d36c05e6407aa88ed7dbe60a9353c375f5

## Non-destructive handling
- Original ZIP retained unchanged.
- Original extracted repository retained unchanged at the working location.
- Patch applied only to a separate candidate copy.
- Candidate copy excludes `.git` metadata to avoid implying repository history/commit provenance.
- Existing CSV datasets, manuscript files, and analysis files were copied unchanged from the original archive.

## Applied files
- `extended_simulator.py`
- `test_extended_simulator.py`

## Validation
- Patch-specific test module: 26 tests passed.
- Full repository unittest discovery in candidate: 39 tests passed.
- Python unittest exit code: 0.
- A spreadsheet runtime warmup warning appeared during interpreter startup; it did not affect test execution or test results.

## SHA-256
- Original extracted simulator: 090664ac294a209b1b7e1fd46a1b84e3b2d567731be5d55562ea55308c496aca
- Candidate simulator: b7c6edf26cc2275d6e54eda2d3625441249f0bebb8d421e9664d3df34195dbab
- Candidate test module: 08116e621aa988bb50fddbbca25ff28e8157c2010b97b6eb84871c3dfb7e0ad2

## Scope and caveats
This validates software-level tests only. It does not establish statistical superiority, generalization to unseen workloads, Q1 journal readiness, or production database performance. No new confirmatory experiment was run and no historical results were overwritten.
