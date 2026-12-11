import unittest
import xml.etree.ElementTree as ET

from tests import fixtures
import XsdInstanceGenerator as xsd_gen


class TestSampleXmlGenerator(unittest.TestCase):
    def setUp(self):
        self.ctx = xsd_gen.XsdContext(fixtures.SAMPLE_SCHEMA_XSD)
        self.builder = xsd_gen.XsdTreeBuilder(self.ctx, mode="required-only")

    def test_sample_xml_structure(self):
        xml_text = self.builder.build_sample_tree()
        self.assertIsNotNone(xml_text)

        root = ET.fromstring(xml_text)
        self.assertEqual(root.tag, "Shipment")

        # Required elements must exist
        header = root.find("Header")
        self.assertIsNotNone(header)
        self.assertIsNotNone(header.find("ShipmentId"))
        self.assertIsNotNone(header.find("ShipDate"))

        # Optional elements in Header must NOT exist in base required tree
        self.assertIsNone(header.find("CarrierCode"))
        self.assertIsNone(header.find("Status"))
        self.assertIsNone(header.find("Address"))

        # Items and Package must exist (Package is required inside Items)
        items = root.find("Items")
        self.assertIsNotNone(items)
        pkg = items.find("Package")
        self.assertIsNotNone(pkg)
        self.assertIsNotNone(pkg.find("PackageId"))
        self.assertIsNotNone(pkg.find("Quantity"))
        self.assertIsNone(pkg.find("TrackingNumber")) # optional

        # Summary is optional at Shipment root level, must NOT exist
        self.assertIsNone(root.find("Summary"))

        # Required attribute must exist
        self.assertIn("version", root.attrib)
        # Optional attribute must NOT exist
        self.assertNotIn("testMode", root.attrib)

    def test_sample_values_and_types(self):
        xml_text = self.builder.build_sample_tree()
        root = ET.fromstring(xml_text)

        # Appinfo example prioritization
        ship_id = root.find("Header/ShipmentId").text
        self.assertEqual(ship_id, "SHP-998877")

        # Date format
        ship_date = root.find("Header/ShipDate").text
        self.assertRegex(ship_date, r"^\d{4}-\d{2}-\d{2}$")

        # Integer quantity
        qty = root.find("Items/Package/Quantity").text
        self.assertTrue(qty.isdigit())


if __name__ == "__main__":
    unittest.main()
