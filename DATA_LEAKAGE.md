# Data Leakage Guardrail

The PD model uses an explicit observation window and a later outcome window.

- Behavioural observation window: first six generated payment months (through 2026-02-28).
- Target window: subsequent generated months, when simulated defaults can occur.
- `current_dpd` is retained for current portfolio staging/reporting but is **not** a PD model feature.

This matters because using 90+ DPD from the same period that defines default would give the model direct knowledge of the outcome and produce unrealistically strong performance.
