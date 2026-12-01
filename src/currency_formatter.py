"""
The Wealth Project - Indian Rupee (INR) Currency Formatter
Parent Legal Entity: J Qube Innovations Private Limited
Phase 6: QA Verification Matrix & Indian Numbering Standards (Section 11)
"""

from decimal import Decimal
from typing import Union


def format_inr(
    amount: Union[float, int, Decimal],
    include_symbol: bool = True,
    include_decimals: bool = False
) -> str:
    """
    Formats numerical amounts using standard Indian comma notation:
    - Last 3 digits grouped, then pairs of 2 digits (Lakhs, Crores).
    - Examples:
      * 20000 -> ₹20,000
      * 150000 -> ₹1,50,000
      * 1200000 -> ₹12,00,000
      * 10000000 -> ₹1,00,00,000
    """
    if isinstance(amount, (int, float, Decimal)):
        val = float(amount)
    else:
        val = float(str(amount))

    is_negative = val < 0
    val = abs(val)

    if include_decimals:
        formatted_dec = f"{val:.2f}"
        integer_part, decimal_part = formatted_dec.split(".")
    else:
        integer_part = str(int(round(val)))
        decimal_part = None

    if len(integer_part) <= 3:
        grouped = integer_part
    else:
        last_three = integer_part[-3:]
        remaining = integer_part[:-3]
        # Group remaining digits in pairs of 2 from right to left
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        grouped = ",".join(groups) + "," + last_three

    result = grouped
    if decimal_part is not None:
        result += f".{decimal_part}"

    if is_negative:
        result = f"-{result}"

    if include_symbol:
        return f"₹{result}"
    return result


def parse_inr(val: str) -> float:
    """
    Parses an Indian currency formatted string (e.g. '₹1,50,000') to float.
    """
    cleaned = val.replace("₹", "").replace(",", "").strip()
    return float(cleaned)
