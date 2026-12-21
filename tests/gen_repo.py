"""Deterministically builds the `ledger` repository with a hidden rounding regression."""
import os
import subprocess
import sys
from pathlib import Path

CULPRIT_MSG = "Refactor: simplify money helpers"

MONEY_V1 = '''from decimal import ROUND_HALF_UP, Decimal


def to_cents(amount):
    return int(Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
'''
MONEY_V2 = '''def to_cents(amount):
    return round(float(amount))
'''
MONEY_V3 = '''from decimal import Decimal


def to_cents(amount: "float | Decimal") -> int:
    """Convert a fractional number of cents to whole cents."""
    return round(float(amount))
'''
INVOICE_V1 = '''from decimal import Decimal

from ledger.money import to_cents


def line_total(qty, unit_cents, tax_rate):
    return to_cents(Decimal(qty) * Decimal(unit_cents) * (1 + Decimal(str(tax_rate))))


def invoice_total(lines):
    return sum(line_total(*line) for line in lines)
'''
INVOICE_V2 = INVOICE_V1.replace("Decimal(qty)", "Decimal(str(qty))")
INVOICE_V3 = INVOICE_V2.replace('''def invoice_total(lines):
    return sum(line_total(*line) for line in lines)
''', '''DISCOUNTS = {"SPRING10": Decimal("0.10"), "VIP25": Decimal("0.25")}


def invoice_total(lines, discount_code=None):
    subtotal = sum(line_total(*line) for line in lines)
    if discount_code is None:
        return subtotal
    return subtotal - to_cents(Decimal(subtotal) * DISCOUNTS[discount_code])
''')
INVOICE_V4 = INVOICE_V3.replace("def invoice_total(lines, discount_code=None):",
                                "def invoice_total(lines, discount_code=None, shipping_cents=0):"
                                ).replace("        return subtotal\n    return subtotal - ",
                                          "        return subtotal + shipping_cents\n"
                                          "    return shipping_cents + subtotal - ")
FORMAT_V1 = '''def format_cents(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def format_rate(rate):
    return f"{rate * 100}%"
'''
FORMAT_V2 = FORMAT_V1.replace('f"{rate * 100}%"', 'f"{rate * 100:.1f}%"')
TESTS_V1 = '''import unittest

from ledger.invoice import invoice_total, line_total


class InvoiceTests(unittest.TestCase):
    def test_line(self):
        self.assertEqual(line_total(2, 1000, 0.1), 2200)

    def test_invoice(self):
        self.assertEqual(invoice_total([(1, 500, 0), (3, 199, 0.2)]), 1216)


if __name__ == "__main__":
    unittest.main()
'''
TESTS_V2 = TESTS_V1.replace('''

if __name__''', '''
    def test_fractional_qty(self):
        self.assertEqual(line_total(1.5, 1000, 0), 1500)


if __name__''')
TESTS_V3 = TESTS_V2.replace('''

if __name__''', '''
    def test_discount(self):
        self.assertEqual(invoice_total([(1, 10000, 0)], "SPRING10"), 9000)


if __name__''')
TESTS_V4 = TESTS_V3.replace('''

if __name__''', '''
    def test_shipping(self):
        self.assertEqual(invoice_total([(1, 1000, 0)], shipping_cents=499), 1499)


if __name__''')
FMT_TESTS = '''import unittest

from ledger.format import format_cents


class FormatTests(unittest.TestCase):
    def test_cents(self):
        self.assertEqual(format_cents(1205), "$12.05")
'''

# (message, author index, {path: content or None to delete}, tag)
HISTORY = [
    ("Initial ledger package", 0, {"README.md": "# ledger\n\nInvoice maths.\n",
                                   "ledger/__init__.py": "", "ledger/money.py": MONEY_V1,
                                   "ledger/invoice.py": INVOICE_V1,
                                   "tests/__init__.py": "", "tests/test_invoice.py": TESTS_V1}, None),
    ("Add currency formatting", 1, {"ledger/format.py": FORMAT_V1,
                                    "tests/test_format.py": FMT_TESTS}, "v2.0"),
    ("Support fractional quantities", 0, {"ledger/invoice.py": INVOICE_V2,
                                          "tests/test_invoice.py": TESTS_V2}, None),
    ("Docs: usage examples", 1, {"README.md": "# ledger\n\nInvoice maths.\n\n"
                                 "    invoice_total([(2, 1000, 0.1)])\n"}, "v2.1"),
    ("Fix rounding in tax display", 0, {"ledger/format.py": FORMAT_V2}, None),
    ("Add CI workflow", 1, {".github/workflows/ci.yml":
                            "on: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n"
                            "    steps:\n      - uses: actions/checkout@v4\n"
                            "      - run: python -m unittest\n"}, "v2.2"),
    (CULPRIT_MSG, 0, {"ledger/money.py": MONEY_V2}, None),
    ("Add discount codes", 1, {"ledger/invoice.py": INVOICE_V3,
                               "tests/test_invoice.py": TESTS_V3}, None),
    ("Type hints for money helpers", 0, {"ledger/money.py": MONEY_V3}, "v2.3"),
    ("Add shipping to invoices", 1, {"ledger/invoice.py": INVOICE_V4,
                                     "tests/test_invoice.py": TESTS_V4}, None),
    ("Changelog", 0, {"CHANGELOG.md": "## 2.4\n- Shipping\n## 2.3\n- Discounts\n"}, None),
]
AUTHORS = [("Priya Nair", "priya@ledger-demo.dev"), ("Tom Becker", "tom@ledger-demo.dev")]


def build(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)

    def git(*args, env=None):
        subprocess.run(["git", *args], cwd=repo, env=env, check=True,
                       stdout=subprocess.DEVNULL)

    git("init", "-q", "-b", "main")
    git("config", "user.name", AUTHORS[0][0])
    git("config", "user.email", AUTHORS[0][1])
    for i, (msg, who, files, tag) in enumerate(HISTORY):
        for path, text in files.items():
            p = repo / path
            if text is None:
                p.unlink()
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        name, email = AUTHORS[who]
        date = f"2026-0{4 + i // 6}-{1 + (i % 6) * 4:02d}T10:00:00+0000"
        env = {**os.environ, "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email,
               "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email,
               "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        git("add", "-A")
        git("commit", "-q", "-m", msg, env=env)
        if tag:
            git("tag", tag)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
