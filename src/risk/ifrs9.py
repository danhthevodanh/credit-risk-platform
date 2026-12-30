from __future__ import annotations


def determine_stage(max_dpd: float, pd: float, baseline_pd: float = 0.03) -> int:
    """Simplified educational staging rule, not production IFRS 9 policy."""
    if max_dpd >= 90:
        return 3
    if max_dpd >= 30 or pd >= max(0.10, baseline_pd * 3):
        return 2
    return 1


def lgd_for_product(loan_type: str) -> float:
    return {
        "mortgage": 0.30,
        "auto": 0.40,
        "personal": 0.60,
        "credit_line": 0.65,
    }.get(loan_type, 0.60)
