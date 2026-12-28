# Invoice Reconciler

A small Python command-line tool for bookkeepers and small teams who want to compare invoice and payment CSV exports without manually matching rows in a spreadsheet. It runs locally using Python 3.9 or newer and requires no third-party packages.

## Try it

From this directory, run:

```sh
python3 reconcile.py examples/invoices.csv examples/payments.csv
```

The example includes one paid, one partially paid, one unpaid and one overpaid invoice. It also demonstrates a repeated payment row and a payment with an unknown invoice ID. All sample records are fictional.

To save the invoice report and review payment issues in separate files:

```sh
python3 reconcile.py examples/invoices.csv examples/payments.csv > report.csv 2> issues.txt
```

## Input format

| File | Required headers |
| --- | --- |
| Invoices | `invoice_id,amount` |
| Payments | `payment_id,invoice_id,amount` |

Use UTF-8 CSV files with a header row. Use one currency per run, nonnegative amounts with up to two decimal places, and IDs that match exactly after trimming surrounding whitespace. Amounts use a decimal point and omit currency symbols and thousands separators.

The tool sums distinct payments against each invoice. It flags repeated copies of a payment ID and counts the payment once. Conflicting rows with the same payment ID stop the run so they can be reviewed. Payments with an unknown invoice ID appear in the issues output. A positive balance is still due and a negative balance indicates an overpayment.

The tool compares invoice IDs and amounts. Refunds, credit notes and payments without an invoice reference are outside the current scope.
