import unittest
from decimal import Decimal as D

from ledger import Ledger


def make():
    led = Ledger({"USD": 2, "JPY": 0, "BHD": 3})
    for name, cur in (("cash", "USD"), ("sales", "USD"), ("fees", "USD"), ("yen", "JPY"), ("yen2", "JPY"), ("dinar", "BHD"), ("dinar2", "BHD")):
        led.open(name, cur)
    return led


def bad_amount(amount):
    led = make()
    try:
        led.post([("cash", amount), ("sales", "-5")], when=10)
    except ValueError:
        return
    raise AssertionError(f"accepted {amount!r}")


class Amounts(unittest.TestCase):
    def test_leading_newline_invalid(self):
        bad_amount("\n5")

    def test_trailing_newline_invalid(self):
        bad_amount("5\n")

    def test_trailing_newline_after_fraction_invalid(self):
        bad_amount("5.00\n")

    def test_crlf_invalid(self):
        bad_amount("5\r\n")

    def test_trailing_space_invalid(self):
        bad_amount("5 ")

    def test_leading_space_invalid(self):
        bad_amount(" 5")

    def test_tab_invalid(self):
        bad_amount("5\t")

    def test_negative_side_trailing_newline_invalid(self):
        led = make()
        with self.assertRaises(ValueError):
            led.post([("cash", "5"), ("sales", "-5\n")], when=10)

    def test_non_numeric_text_is_value_error(self):
        bad_amount("abc")

    def test_empty_text_invalid(self):
        bad_amount("")

    def test_trailing_point_invalid(self):
        bad_amount("5.")

    def test_leading_point_invalid(self):
        bad_amount(".5")

    def test_thousands_separator_invalid(self):
        bad_amount("1,000")

    def test_double_sign_invalid(self):
        bad_amount("--5")

    def test_negative_exponent_form_invalid(self):
        bad_amount("5e-1")


class Keys(unittest.TestCase):
    def test_post_equal_to_reversal_lines_with_its_key_raises(self):
        led = make()
        a = led.post([("cash", "5"), ("sales", "-5")], when=10)
        led.reverse(a, when=12, key="r")
        with self.assertRaises(ValueError):
            led.post([("cash", "-5"), ("sales", "5")], when=12, key="r")


class Precedence(unittest.TestCase):
    def test_unknown_account_wins_over_closed_account(self):
        led = make()
        led.close("fees")
        with self.assertRaises(KeyError):
            led.post([("fees", "5"), ("nope", "-5")], when=10)

    def test_unknown_account_wins_over_unbalanced_entries(self):
        with self.assertRaises(KeyError):
            make().post([("cash", "5"), ("nope", "-4")], when=10)

    def test_invalid_amount_before_unknown_account_is_key_error(self):
        with self.assertRaises(KeyError):
            make().post([("cash", "abc"), ("nope", "-5")], when=10)


class ExactSums(unittest.TestCase):
    def test_balanced_31_digit_amounts_are_accepted(self):
        led = make()
        big = "1" + "0" * 30 + ".01"
        self.assertEqual(led.post([("cash", big), ("sales", "-" + big)], when=1), 1)
        self.assertEqual(led.balance("cash"), D(big))

    def test_balanced_28_digit_amounts_are_accepted(self):
        led = make()
        big = "9" * 26 + ".99"
        self.assertEqual(led.post([("cash", big), ("sales", "-" + big)], when=1), 1)

    def test_hundredth_off_at_31_digits_is_rejected(self):
        led = make()
        with self.assertRaises(ValueError):
            led.post([("cash", "1" + "0" * 30 + ".01"), ("sales", "-1" + "0" * 30 + ".02")], when=1)
        self.assertEqual(led.balances(), {})

    def test_reversal_of_31_digit_post_zeroes_balances(self):
        led = make()
        big = "1" + "0" * 30 + ".01"
        a = led.post([("cash", big), ("sales", "-" + big)], when=1)
        led.reverse(a, when=2)
        self.assertEqual(led.balances(), {})

    def test_statement_running_is_exact_at_31_digits(self):
        led = make()
        big = "1" + "0" * 30 + ".01"
        led.post([("cash", big), ("sales", "-" + big)], when=1)
        led.post([("cash", "0.01"), ("sales", "-0.01")], when=2)
        self.assertEqual(led.statement("cash", 0, 10)[-1][3], D("1" + "0" * 30 + ".02"))


class Lines(unittest.TestCase):
    def test_same_account_entries_give_one_statement_line_of_seven(self):
        led = make()
        led.post([("cash", "5"), ("cash", "2"), ("sales", "-7")], when=10)
        self.assertEqual(led.statement("cash", 0, 100), [(10, 1, D("7"), D("7"))])
