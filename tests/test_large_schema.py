import unittest
import os
import xml.etree.ElementTree as ET

from tests import fixtures
import XsdInstanceGenerator as xsd_gen

ORDERS_XSD = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "../../../_project/topdon/SPSCommerce-RSX/scripts/Orders.xsd"
))
SHIPMENTS_MEGA_XSD = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "../../../_project/topdon/SPSCommerce-RSX/SPS_RSX_7.7.0/7.7.9/Shipments.xsd"
))


class TestLargeSchemaValidation(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(ORDERS_XSD), "Orders.xsd not found")
    def test_orders_xsd_5k_lines(self):
        with open(ORDERS_XSD, "r", encoding="utf-8") as f:
            content = f.read()

        ctx = xsd_gen.XsdContext(content)
        self.assertEqual(ctx.doc_roots[0].get("name"), "Orders")

        # Test XPath extraction
        target_po_num = next(
            el for el in ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element")
            if el.get("name") == "PurchaseOrderNumber"
        )
        xpath = ctx.get_xpath(target_po_num)
        self.assertEqual(xpath, "/Orders/Order/Header/OrderHeader/PurchaseOrderNumber")

        # Test Sample XML generation
        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        sample_xml = builder.build_sample_tree()
        self.assertIn("<Orders>", sample_xml)
        self.assertIn("<TradingPartnerId>", sample_xml)

        # Test Element Injection
        root_xml = ET.fromstring(sample_xml)
        target_tset = next(
            el for el in ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element")
            if el.get("name") == "TsetPurposeCode"
        )
        ok, name = xsd_gen.add_element_to_xml_tree(ctx, root_xml, target_tset)
        self.assertTrue(ok)
        self.assertIsNotNone(root_xml.find(".//TsetPurposeCode"))

    @unittest.skipUnless(os.path.exists(SHIPMENTS_MEGA_XSD), "Shipments.xsd 16MB not found")
    def test_shipments_mega_xsd_230k_lines(self):
        with open(SHIPMENTS_MEGA_XSD, "r", encoding="utf-8") as f:
            content = f.read()

        ctx = xsd_gen.XsdContext(content)
        self.assertEqual(ctx.doc_roots[0].get("name"), "Shipments")

        # Test XPath on 16MB XSD
        target_sid = next(
            el for el in ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element")
            if el.get("name") == "ShipmentIdentification"
        )
        xpath = ctx.get_xpath(target_sid)
        self.assertEqual(xpath, "/Shipments/Shipment/Header/ShipmentHeader/ShipmentIdentification")

        # Test Sample generation
        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        sample_xml = builder.build_sample_tree()
        self.assertIn("<Shipments>", sample_xml)
        self.assertIn("<Shipment>", sample_xml)

        # Test Injection on 16MB XSD
        root_xml = ET.fromstring(sample_xml)
        target_bol = next(
            el for el in ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element")
            if el.get("name") == "BillOfLadingNumber"
        )
        ok, name = xsd_gen.add_element_to_xml_tree(ctx, root_xml, target_bol)
        self.assertTrue(ok)
        self.assertIsNotNone(root_xml.find(".//BillOfLadingNumber"))

        # Test PackLevel and deep Commodity targets do not contain MaxDepth
        target_comm = next(
            el for el in ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element")
            if el.get("name") == "Commodity" and "PackLevel" in ctx.get_xpath(el)
        )
        comm_xml, _ = builder.build_for_targets([target_comm])
        self.assertNotIn("<MaxDepth>", comm_xml)
        self.assertIn("<CommodityCodeQualifier>", comm_xml)
        self.assertIn("<CommodityCode>", comm_xml)

        target_pack = next(
            el for el in ctx.schema_root.iter("{http://www.w3.org/2001/XMLSchema}element")
            if el.get("name") == "PackLevel" and "OrderLevel" in ctx.get_xpath(el)
        )
        full_builder = xsd_gen.XsdTreeBuilder(ctx, mode="full")
        pack_xml, _ = full_builder.build_for_targets([target_pack])
        self.assertNotIn("<MaxDepth>", pack_xml)
        self.assertIn("<PackLevel>", pack_xml)
        self.assertIn("<Pack>", pack_xml)
        self.assertIn("<PackLevelType>", pack_xml)


if __name__ == "__main__":
    unittest.main()
