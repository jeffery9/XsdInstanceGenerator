import unittest
import os
import xml.etree.ElementTree as ET

# Ensure sublime mocks are loaded
from tests import fixtures
import XsdInstanceGenerator as xsd_gen


class TestXPathExtraction(unittest.TestCase):
    def setUp(self):
        self.ctx = xsd_gen.XsdContext(fixtures.SAMPLE_SCHEMA_XSD)

    def _find_element(self, name):
        for el in self.ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element"):
            if el.get("name") == name or xsd_gen.local(el.get("ref")) == name:
                return el
        return None

    def _find_attribute(self, name):
        for el in self.ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}attribute"):
            if el.get("name") == name or xsd_gen.local(el.get("ref")) == name:
                return el
        return None

    def test_root_xpath(self):
        root = self._find_element("Shipment")
        self.assertIsNotNone(root)
        self.assertEqual(self.ctx.get_xpath(root), "/Shipment")

    def test_nested_element_xpath(self):
        ship_id = self._find_element("ShipmentId")
        self.assertIsNotNone(ship_id)
        self.assertEqual(self.ctx.get_xpath(ship_id), "/Shipment/Header/ShipmentId")

    def test_ref_element_xpath(self):
        tracking = self._find_element("TrackingNumber")
        self.assertIsNotNone(tracking)
        self.assertEqual(self.ctx.get_xpath(tracking), "/Shipment/Items/Package/TrackingNumber")

    def test_attribute_xpath(self):
        version = self._find_attribute("version")
        self.assertIsNotNone(version)
        self.assertEqual(self.ctx.get_xpath(version), "/Shipment/@version")

    def test_extension_base_xpath(self):
        postal = self._find_element("PostalCode")
        self.assertIsNotNone(postal)
        self.assertEqual(self.ctx.get_xpath(postal), "/Shipment/Header/Address/PostalCode")


if __name__ == "__main__":
    unittest.main()
