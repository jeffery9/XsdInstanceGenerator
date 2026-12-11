import unittest
import xml.etree.ElementTree as ET

from tests import fixtures
import XsdInstanceGenerator as xsd_gen


class TestElementInjection(unittest.TestCase):
    def setUp(self):
        self.ctx = xsd_gen.XsdContext(fixtures.SAMPLE_SCHEMA_XSD)
        self.builder = xsd_gen.XsdTreeBuilder(self.ctx, mode="required-only")
        base_xml = self.builder.build_sample_tree()
        self.root_xml = ET.fromstring(base_xml)

    def _find_schema_node(self, name):
        for el in self.ctx.schema_root.iter():
            if el.get("name") == name or xsd_gen.local(el.get("ref")) == name:
                return el
        return None

    def test_insert_optional_sibling_preserves_sequence_order(self):
        header_before = self.root_xml.find("Header")
        self.assertEqual([c.tag for c in header_before], ["ShipmentId", "ShipDate"])

        # Insert CarrierCode (which follows ShipDate in sequence: ShipmentId, ShipDate, CarrierCode, Status, Address)
        carrier_node = self._find_schema_node("CarrierCode")
        ok, name = xsd_gen.add_element_to_xml_tree(self.ctx, self.root_xml, carrier_node)
        self.assertTrue(ok)

        header_after = self.root_xml.find("Header")
        self.assertEqual([c.tag for c in header_after], ["ShipmentId", "ShipDate", "CarrierCode"])

        # Insert Status (which follows CarrierCode)
        status_node = self._find_schema_node("Status")
        ok, name = xsd_gen.add_element_to_xml_tree(self.ctx, self.root_xml, status_node)
        self.assertTrue(ok)
        self.assertEqual([c.tag for c in header_after], ["ShipmentId", "ShipDate", "CarrierCode", "Status"])

    def test_insert_into_missing_ancestor_creates_container(self):
        # Summary does not exist in root_xml yet
        self.assertIsNone(self.root_xml.find("Summary"))

        total_weight_node = self._find_schema_node("TotalWeight")
        ok, name = xsd_gen.add_element_to_xml_tree(self.ctx, self.root_xml, total_weight_node)
        self.assertTrue(ok)

        summary = self.root_xml.find("Summary")
        self.assertIsNotNone(summary)
        self.assertIsNotNone(summary.find("TotalWeight"))

    def test_insert_attribute(self):
        test_mode_attr = self._find_schema_node("testMode")
        self.assertNotIn("testMode", self.root_xml.attrib)

        ok, name = xsd_gen.add_element_to_xml_tree(self.ctx, self.root_xml, test_mode_attr)
        self.assertTrue(ok)
        self.assertIn("testMode", self.root_xml.attrib)
        self.assertEqual(self.root_xml.attrib["testMode"], "true")


if __name__ == "__main__":
    unittest.main()
