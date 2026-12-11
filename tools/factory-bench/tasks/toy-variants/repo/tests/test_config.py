import unittest

from jobrun.config import ENV, FORMATS, SettingError, output_format


class OutputFormatTests(unittest.TestCase):
    def test_env_name(self):
        self.assertEqual(ENV, "JOBRUN_FORMAT")

    def test_formats(self):
        self.assertEqual(FORMATS, ("label", "json"))

    def test_unset_is_label(self):
        self.assertEqual(output_format({}), "label")

    def test_empty_is_label(self):
        self.assertEqual(output_format({ENV: ""}), "label")

    def test_json(self):
        self.assertEqual(output_format({ENV: "json"}), "json")

    def test_label(self):
        self.assertEqual(output_format({ENV: "label"}), "label")

    def test_values_are_case_sensitive(self):
        with self.assertRaises(SettingError):
            output_format({ENV: "JSON"})

    def test_whitespace_is_not_trimmed(self):
        with self.assertRaises(SettingError):
            output_format({ENV: " json"})

    def test_unknown_value_names_the_variable(self):
        with self.assertRaisesRegex(SettingError, "JOBRUN_FORMAT must be"):
            output_format({ENV: "xml"})

    def test_setting_error_is_value_error(self):
        self.assertTrue(issubclass(SettingError, ValueError))


if __name__ == "__main__":
    unittest.main()
