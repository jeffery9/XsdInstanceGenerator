import unittest
from unittest.mock import MagicMock
import json
import os

from tests import fixtures
import XsdInstanceGenerator as xsd_gen


class TestCommandEnhancements(unittest.TestCase):
    def test_is_xsd_view_by_filename(self):
        v = MagicMock()
        v.file_name.return_value = "/path/to/schema.xsd"
        self.assertTrue(xsd_gen.is_xsd_view(v))

        v.file_name.return_value = "/path/to/script.py"
        v.settings().get.return_value = "Packages/Python/Python.sublime-syntax"
        v.size.return_value = 100
        v.substr.return_value = "print('hello')"
        self.assertFalse(xsd_gen.is_xsd_view(v))

    def test_is_xsd_view_by_syntax(self):
        v = MagicMock()
        v.file_name.return_value = None
        v.settings().get.return_value = "Packages/XML/XSD.sublime-syntax"
        self.assertTrue(xsd_gen.is_xsd_view(v))

    def test_is_xsd_view_by_content(self):
        v = MagicMock()
        v.file_name.return_value = None
        v.settings().get.return_value = "Packages/XML/XML.sublime-syntax"
        v.size.return_value = 500
        v.substr.return_value = '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">'
        self.assertTrue(xsd_gen.is_xsd_view(v))

        v.substr.return_value = '<catalog><book id="1"/></catalog>'
        self.assertFalse(xsd_gen.is_xsd_view(v))

    def test_command_json_order_and_captions(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cmd_path = os.path.join(base_dir, "Default.sublime-commands")
        with open(cmd_path, encoding="utf-8") as f:
            cmds = json.load(f)

        self.assertEqual(cmds[0]["command"], "xsd_generate_sample_xml")
        self.assertEqual(cmds[0]["caption"], "XSD: Generate Sample Target XML (From Root)")
        self.assertEqual(cmds[1]["command"], "xsd_add_element_to_sample_xml")
        self.assertEqual(cmds[2]["command"], "xsd_get_xpath")

    def test_menu_json_order(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        menu_path = os.path.join(base_dir, "Context.sublime-menu")
        with open(menu_path, encoding="utf-8") as f:
            menu = json.load(f)

        self.assertEqual(menu[0]["command"], "xsd_generate_sample_xml")
        self.assertEqual(menu[1]["command"], "xsd_add_element_to_sample_xml")
        self.assertEqual(menu[2]["command"], "xsd_get_xpath")


if __name__ == "__main__":
    unittest.main()
