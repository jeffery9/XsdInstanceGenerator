import unittest

from tests import fixtures
import XsdInstanceGenerator as xsd_gen


class TestDataTypeCompliance(unittest.TestCase):
    def setUp(self):
        self.ctx = xsd_gen.XsdContext(fixtures.SAMPLE_SCHEMA_XSD)

    def _find_node(self, name):
        for el in self.ctx.schema_root.iter():
            if el.get("name") == name or xsd_gen.local(el.get("ref")) == name:
                return el
        return None

    def test_enumeration_compliance(self):
        status_node = self._find_node("Status")
        val = self.ctx.get_sample_value(status_node)
        self.assertIn(val, ["PENDING", "IN_TRANSIT", "DELIVERED"])

    def test_appinfo_example_compliance(self):
        ship_id_node = self._find_node("ShipmentId")
        val = self.ctx.get_sample_value(ship_id_node)
        self.assertEqual(val, "SHP-998877")

    def test_max_length_truncation(self):
        carrier_node = self._find_node("CarrierCode")
        val = self.ctx.get_sample_value(carrier_node)
        # CarrierCode has maxLength = 4
        self.assertLessEqual(len(val), 4)

    def test_date_type_format(self):
        date_node = self._find_node("ShipDate")
        val = self.ctx.get_sample_value(date_node)
        self.assertRegex(val, r"^\d{4}-\d{2}-\d{2}$")

    def test_boolean_type(self):
        bool_node = self._find_node("testMode")
        val = self.ctx.get_sample_value(bool_node)
        self.assertIn(val, ["true", "false"])

    def test_integer_type(self):
        int_node = self._find_node("Quantity")
        val = self.ctx.get_sample_value(int_node)
        self.assertTrue(val.isdigit())

    def test_decimal_type(self):
        decimal_node = self._find_node("TotalWeight")
        val = self.ctx.get_sample_value(decimal_node)
        # Check it is a valid floating point representation
        float(val)


if __name__ == "__main__":
    unittest.main()
