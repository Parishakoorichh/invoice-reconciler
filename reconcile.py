"""Reconcile invoice and payment CSV exports by invoice ID."""

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path


def read_rows(path, required_columns):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        if len(set(headers)) != len(headers) or not required_columns <= set(headers):
            raise ValueError(f"{path}: expected columns {', '.join(sorted(required_columns))}")
        for row in reader:
            if None in row or any(row[column] is None for column in headers):
                raise ValueError(f"{path}:{reader.line_num}: wrong number of fields")
            yield f"{path}:{reader.line_num}", {key: value.strip() for key, value in row.items()}


def amount_in_cents(value, location):
    whole, dot, fraction = value.partition(".")
    if not whole.isascii() or not whole.isdecimal() or (
        dot and (len(fraction) not in (1, 2) or not fraction.isascii() or not fraction.isdecimal())
    ):
        raise ValueError(f"{location}: expected a nonnegative amount with up to two decimal places")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def money(cents):
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole}.{fraction:02d}"


def reconcile(invoices_path, payments_path):
    invoices = {}
    for location, row in read_rows(invoices_path, {"invoice_id", "amount"}):
        invoice_id = row["invoice_id"]
        if not invoice_id or invoice_id in invoices:
            raise ValueError(f"{location}: invoice_id must be present and unique")
        invoices[invoice_id] = amount_in_cents(row["amount"], location)

    payments = defaultdict(int)
    seen = {}
    issues = []
    for location, row in read_rows(payments_path, {"payment_id", "invoice_id", "amount"}):
        payment_id, invoice_id = row["payment_id"], row["invoice_id"]
        if not payment_id or not invoice_id:
            raise ValueError(f"{location}: payment_id and invoice_id are required")
        amount = amount_in_cents(row["amount"], location)
        payment = (invoice_id, amount)
        if payment_id in seen:
            if seen[payment_id] != payment:
                raise ValueError(f"{location}: conflicting records for payment_id {payment_id!r}")
            issues.append(("duplicate_payment", invoice_id, payment_id, money(amount)))
            continue
        seen[payment_id] = payment
        if invoice_id not in invoices:
            issues.append(("unknown_invoice", invoice_id, payment_id, money(amount)))
            continue
        payments[invoice_id] += amount

    report = []
    for invoice_id, expected in invoices.items():
        received = payments[invoice_id]
        balance = expected - received
        if balance == 0:
            status = "paid"
        elif balance < 0:
            status = "overpaid"
        elif received == 0:
            status = "unpaid"
        else:
            status = "partially_paid"
        report.append((invoice_id, money(expected), money(received), money(balance), status))
    return report, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("invoices", type=Path)
    parser.add_argument("payments", type=Path)
    args = parser.parse_args()
    try:
        report, issues = reconcile(args.invoices, args.payments)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("invoice_id", "invoiced", "received", "balance", "status"))
    writer.writerows(report)
    for issue, invoice_id, payment_id, amount in issues:
        print(f"{issue}: invoice {invoice_id!r}, payment {payment_id!r}, amount {amount}", file=sys.stderr)


if __name__ == "__main__":
    main()
