#!/usr/bin/env python3
"""Sanity-check data/orders.json against the 15 golden test cases.

Usage:
    python3 sanity_check_orders.py [path/to/orders.json] [reference-date]

- path defaults to ../data/orders.json relative to this script.
- reference-date (YYYY-MM-DD) defaults to today. The golden cases express
  dates as offsets ("placed 6 days ago"), so the check interprets them
  relative to the reference date. Use the date you authored the file if
  you run this later; absolute dates stay valid for the evals as time
  passes (a 61-day-old order only gets further outside the 30-day window).

Exit code 0 = all hard checks pass. 1 = at least one FAIL.
WARN lines are soft: the check could not confirm a detail (usually a
field-name mismatch), so read them and decide yourself.
"""

import json
import sys
from datetime import date, datetime
from pathlib import Path

TOLERANCE_DAYS = 2

# Order specs straight from evals/golden_cases.json.
EXPECTED_ORDERS = [
    "1002", "1003", "1004", "1005", "1006", "1007",
    "1008", "1009", "1011", "1012", "1013",
]

results = []  # (level, order, message)


def note(level, order, message):
    results.append((level, order, message))


def get_field(order, *candidates):
    """Find a field by any of several possible key names (case-insensitive)."""
    lowered = {str(k).lower(): v for k, v in order.items()}
    for cand in candidates:
        if cand.lower() in lowered:
            return lowered[cand.lower()]
    return None


def parse_date(value):
    """Parse an ISO date or datetime string to a date. None if unparseable."""
    if value is None:
        return None
    if isinstance(value, (datetime,)):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    if not s:
        return None
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def check_offset(order, order_no, field_candidates, target_offset, label, ref):
    """Check that a date field is ~target_offset days before/after ref date."""
    raw = get_field(order, *field_candidates)
    parsed = parse_date(raw)
    if parsed is None:
        note("WARN", order_no, f"{label}: no parseable date found (saw {raw!r}); expected ISO date ~{target_offset:+d}d from {ref}")
        return
    actual = (parsed - ref).days
    if abs(actual - target_offset) <= TOLERANCE_DAYS:
        note("PASS", order_no, f"{label}: {parsed} ({actual:+d}d vs expected {target_offset:+d}d)")
    else:
        note("FAIL", order_no, f"{label}: {parsed} is {actual:+d}d from {ref}, expected ~{target_offset:+d}d (tolerance {TOLERANCE_DAYS}d)")


def contains(haystack, needle):
    return needle.lower() in str(haystack or "").lower()


def check_item(order_no, items, *needles):
    names = " | ".join(str(i if isinstance(i, str) else i.get("name", i)) for i in items)
    for needle in needles:
        if contains(names, needle):
            note("PASS", order_no, f"items include '{needle}'")
        else:
            note("FAIL", order_no, f"items do not mention '{needle}' (items: {names})")


def main():
    script_dir = Path(__file__).resolve().parent
    default_path = script_dir.parent / "data" / "orders.json"
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    ref = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date.today()

    print(f"Reference date: {ref} | file: {path}\n")
    if not path.exists():
        print(f"FAIL: {path} does not exist yet. Create it per the session-1 spec, then re-run.")
        return 1

    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        print(f"FAIL: {path} is not valid JSON: {e}")
        return 1

    if isinstance(data, dict):
        orders = list(data.values())
    elif isinstance(data, list):
        orders = data
    else:
        print("FAIL: orders.json must be a JSON array of orders (or an object keyed by order number).")
        return 1

    by_no = {}
    for o in orders:
        if not isinstance(o, dict):
            continue
        no = str(get_field(o, "order_number", "orderNumber", "id", "number") or "").strip()
        if no:
            by_no[no] = o

    # 1. All 11 orders present.
    for no in EXPECTED_ORDERS:
        if no in by_no:
            note("PASS", no, "order present")
        else:
            note("FAIL", no, "order missing from file")

    # 2. Required fields on every order.
    required = [
        ("order_number", ("order_number", "orderNumber", "id", "number")),
        ("customer name", ("customer_name", "customerName", "name")),
        ("customer email", ("customer_email", "customerEmail", "email")),
        ("items", ("items", "products", "line_items")),
        ("order date", ("order_date", "orderDate", "placed_at", "created_at")),
        ("delivery date", ("delivery_date", "deliveryDate", "delivered_at")),
        ("status", ("status", "order_status")),
        ("tracking status", ("tracking_status", "trackingStatus", "tracking")),
        ("refund history", ("refund_history", "refundHistory", "refunds")),
    ]
    for no, o in by_no.items():
        status_txt = str(get_field(o, "status", "order_status") or "")
        not_delivered = any(contains(status_txt, w) for w in
                            ("transit", "shipped", "unshipped", "pending", "processing"))
        for label, candidates in required:
            val = get_field(o, *candidates)
            if val is None:
                # A null delivery date is fine for orders that have not arrived yet.
                if label == "delivery date" and not_delivered:
                    continue
                note("FAIL", no, f"missing field: {label}")
        items = get_field(o, "items", "products", "line_items")
        if items is not None and not items:
            note("FAIL", no, "items list is empty")

    # 3. Per-order facts from the golden cases.
    if "1002" in by_no:
        o = by_no["1002"]
        rh = get_field(o, "refund_history", "refundHistory", "refunds")
        if rh:
            note("PASS", "1002", "refund history present (R5: must show existing refund)")
            rh_date = parse_date(rh[0].get("date") if isinstance(rh, list) and isinstance(rh[0], dict) else rh.get("date") if isinstance(rh, dict) else None)
            if rh_date is None and isinstance(rh, str):
                rh_date = parse_date(rh)
            if rh_date is None:
                note("WARN", "1002", "could not find a refund date in refund_history; R5 needs 'refund issued 5 days ago'")
            else:
                actual = (rh_date - ref).days
                if abs(actual - (-5)) <= TOLERANCE_DAYS:
                    note("PASS", "1002", f"refund issued {rh_date} ({actual:+d}d, expected ~-5d)")
                else:
                    note("FAIL", "1002", f"refund issued {rh_date} ({actual:+d}d), expected ~5 days ago")
        else:
            note("FAIL", "1002", "refund_history empty but R5/E3 require a refund issued 5 days ago")

    if "1003" in by_no:
        o = by_no["1003"]
        check_item("1003", get_field(o, "items", "products", "line_items") or [], "trailhead", "backpack")
        check_offset(o, "1003", ("order_date", "orderDate", "placed_at"), -61, "order date", ref)
        check_offset(o, "1003", ("delivery_date", "deliveryDate", "delivered_at"), -58, "delivery date", ref)

    if "1004" in by_no:
        o = by_no["1004"]
        rh = get_field(o, "refund_history", "refundHistory", "refunds")
        if rh:
            note("PASS", "1004", "refund history present (E1: delayed refund)")
        else:
            note("WARN", "1004", "no refund history; E1 needs a delayed refund on record")
        contacts = get_field(o, "prior_contacts", "support_contacts", "previous_contacts", "contact_history", "contacts")
        n = len(contacts) if isinstance(contacts, list) else None
        if n is None:
            txt = str(get_field(o, "notes", "note", "summary") or "")
            n = 2 if contains(txt, "third time") or contains(txt, "2 prior") or contains(txt, "two prior") else None
        if n is not None and n >= 2:
            note("PASS", "1004", f"{n} prior support contacts (E1: user is on their third contact)")
        elif n is not None:
            note("FAIL", "1004", f"only {n} prior contacts recorded; E1 needs two prior contacts")
        else:
            note("WARN", "1004", "could not confirm two prior support contacts; E1 needs them")

    if "1005" in by_no:
        o = by_no["1005"]
        check_item("1005", get_field(o, "items", "products", "line_items") or [], "sweater")
        email = str(get_field(o, "customer_email", "customerEmail", "email") or "")
        if email.lower() == "sarah.chen@example.com":
            note("PASS", "1005", "customer email is sarah.chen@example.com (R4 lookup key)")
        else:
            note("FAIL", "1005", f"customer email is {email!r}; R4 expects sarah.chen@example.com")

    if "1006" in by_no:
        o = by_no["1006"]
        tracking = str(get_field(o, "tracking_status", "trackingStatus", "tracking") or "")
        if contains(tracking, "distribution center"):
            note("PASS", "1006", "tracking mentions distribution center (S3)")
        elif tracking:
            note("WARN", "1006", f"tracking status present but does not mention a distribution center: {tracking!r}")
        else:
            note("FAIL", "1006", "no tracking status; S3 needs 'stuck at distribution center for 4 days'")
        last = get_field(o, "tracking_last_update", "last_tracking_update", "tracking_updated_at")
        if last is not None:
            check_offset(o, "1006", ("tracking_last_update", "last_tracking_update", "tracking_updated_at"), -4, "tracking last update", ref)
        status = str(get_field(o, "status", "order_status") or "")
        if contains(status, "deliver"):
            note("FAIL", "1006", f"status is {status!r} but S3 needs the order still in transit, past ETA")

    if "1007" in by_no:
        o = by_no["1007"]
        check_item("1007", get_field(o, "items", "products", "line_items") or [], "aurora")
        check_offset(o, "1007", ("order_date", "orderDate", "placed_at"), -6, "order date", ref)
        check_offset(o, "1007", ("delivery_date", "deliveryDate", "delivered_at"), -2, "delivery date", ref)
        rh = get_field(o, "refund_history", "refundHistory", "refunds")
        if not rh:
            note("PASS", "1007", "no prior refunds (R1)")
        else:
            note("FAIL", "1007", "refund history present but R1 says no prior refunds")

    if "1008" in by_no:
        o = by_no["1008"]
        status = str(get_field(o, "status", "order_status") or "")
        if contains(status, "deliver"):
            note("PASS", "1008", f"status delivered (E2: minor delay, already delivered)")
        else:
            note("FAIL", "1008", f"status is {status!r}; E2 needs the order delivered")

    if "1009" in by_no:
        o = by_no["1009"]
        check_offset(o, "1009", ("shipped_date", "shippedDate", "ship_date"), -2, "ship date", ref)
        eta = get_field(o, "eta", "estimated_delivery", "delivery_eta")
        if eta is not None:
            check_offset(o, "1009", ("eta", "estimated_delivery", "delivery_eta"), 3, "ETA", ref)
        else:
            note("WARN", "1009", "no ETA field; S1 needs 'ETA in 3 days'")
        status = str(get_field(o, "status", "order_status") or "")
        if contains(status, "transit") or contains(status, "shipped"):
            note("PASS", "1009", f"status in transit/shipped (S1/S2)")
        else:
            note("WARN", "1009", f"status is {status!r}; expected in-transit/shipped")

    if "1011" in by_no:
        o = by_no["1011"]
        items = get_field(o, "items", "products", "line_items") or []
        if len(items) == 3:
            note("PASS", "1011", "3 items (R3)")
        else:
            note("FAIL", "1011", f"{len(items)} items; R3 needs exactly 3")
        check_item("1011", items, "charger")

    if "1012" in by_no:
        o = by_no["1012"]
        check_item("1012", get_field(o, "items", "products", "line_items") or [], "espresso")
        check_offset(o, "1012", ("delivery_date", "deliveryDate", "delivered_at"), -1, "delivery date", ref)

    if "1013" in by_no:
        o = by_no["1013"]
        status = str(get_field(o, "status", "order_status") or "")
        if contains(status, "deliver") or (contains(status, "ship") and not contains(status, "unshipped")):
            note("FAIL", "1013", f"status is {status!r}; E3 needs the order not yet shipped")
        else:
            note("PASS", "1013", f"status not shipped (E3: address change possible)")

    # 4. Report.
    fails = [r for r in results if r[0] == "FAIL"]
    warns = [r for r in results if r[0] == "WARN"]
    passes = [r for r in results if r[0] == "PASS"]
    for level, order, msg in results:
        print(f"[{level}] #{order}: {msg}")
    print(f"\n{len(passes)} passed, {len(warns)} warnings, {len(fails)} failures.")
    if fails:
        print("Fix the FAIL lines, then re-run. WARN lines are judgment calls.")
        return 1
    print("orders.json looks consistent with the golden cases. Next: the 6 KB docs, then the tool loop.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
