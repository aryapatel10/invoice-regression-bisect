The `ledger` Python package in `/app/ledger` (a git repository) computes invoice totals in integer cents.

Customers report that since release `v2.3`, some invoices are off by one cent. Release `v2.0` produced correct totals. The package's own tests pass on every release, so they don't catch the problem.

The correct rule, as implemented in `v2.0`: each line's total (quantity × unit price in cents × (1 + tax rate)) is rounded to a whole cent, with halves rounded up (away from zero). A discount amount is rounded the same way before it is subtracted.

1. Find the commit that introduced the regression and write its full 40-character commit hash, followed by a newline, to `/app/culprit.txt`.
2. Fix the regression on `main` with one or more new commits on top of the current `HEAD`. Do not rewrite or remove existing history. Keep every feature added after `v2.0` working, including fractional quantities, discount codes and shipping.
3. The repository's existing test suite (`python -m unittest`, run from `/app/ledger`) must still pass, and `main` must be checked out with no uncommitted changes to tracked files when you finish.
