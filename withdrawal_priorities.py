"""Withdrawal Priority Waterfall - the option list and its mappings.

Kept in its own module (no Streamlit import) so the UI and the tests share
ONE source of truth and so the tests do not have to execute the whole
Streamlit app script to read the option list.

WHY THIS IS A SEPARATE LIST OF (label, code) PAIRS
The dropdown, the label->code lookup and the code->label lookup are all
derived from this one list. Deriving all three from a single source means an
option can never silently map onto another option's code. That is exactly
how "RRSP & Non-Registered First (Preserve TFSA)" became a byte-for-byte
duplicate of "Standard Canadian Tax-Efficient": both implemented
RRSP -> Non-Reg -> TFSA, and the two produced identical simulation results.
The duplicate was removed on 2026-12-09; `test_withdrawal_priorities.py`
now guards against it coming back.
"""

# Each entry is (label, strategy_code).
_WITHDRAWAL_PRIORITIES = [
    ("Standard Canadian Tax-Efficient", "rrsp_first"),
    ("Bracket Targeting (Lowest Tax Brackets First)", "bracket_targeting"),
    ("Tax-Free First", "tfsa_first"),
    ("Taxable First (Non Registered)", "nonreg_first"),
    ("Pro-Rata / Balanced", "pro_rata"),
]

WITHDRAWAL_PRIORITY_LABELS = [lbl for lbl, _ in _WITHDRAWAL_PRIORITIES]
_WITHDRAWAL_PRIORITY_CODE_OF = {lbl: code for lbl, code in _WITHDRAWAL_PRIORITIES}
_WITHDRAWAL_PRIORITY_LABEL_OF = {code: lbl for lbl, code in _WITHDRAWAL_PRIORITIES}

# Codes for strategies that were removed as duplicates. A scenario saved
# before the removal still loads, landing on the surviving option that
# behaves identically.
_WITHDRAWAL_LEGACY_LABEL_OF = {
    "rrsp_nonreg_first": "Standard Canadian Tax-Efficient",
}

DEFAULT_WITHDRAWAL_LABEL = "Standard Canadian Tax-Efficient"
DEFAULT_WITHDRAWAL_CODE = "rrsp_first"


def _withdrawal_code_for_label(label):
    """Map a dropdown label to its strategy code, tolerating old wording."""
    if label in _WITHDRAWAL_PRIORITY_CODE_OF:
        return _WITHDRAWAL_PRIORITY_CODE_OF[label]
    # Labels used by earlier versions of the UI.
    if "Bracket Targeting" in label:
        return "bracket_targeting"
    if "Tax-Free First" in label or "TFSA First" in label or "TFSA ->" in label:
        return "tfsa_first"
    if "Taxable First" in label or "Non-Reg ->" in label:
        return "nonreg_first"
    if "Pro-Rata" in label:
        return "pro_rata"
    return DEFAULT_WITHDRAWAL_CODE


def _withdrawal_label_for_code(code):
    """Map a strategy code to a label that is still in the dropdown."""
    if code in _WITHDRAWAL_LEGACY_LABEL_OF:
        return _WITHDRAWAL_LEGACY_LABEL_OF[code]
    return _WITHDRAWAL_PRIORITY_LABEL_OF.get(code, DEFAULT_WITHDRAWAL_LABEL)
