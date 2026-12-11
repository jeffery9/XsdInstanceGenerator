import unittest
import os
import xml.etree.ElementTree as ET

import XsdInstanceGenerator as xsd_gen

INVOICES_XSD = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "../../../_project/topdon/SPSCommerce-RSX/SPS_RSX_7.7.0/7.7.9/Invoices.xsd"
))


class TestNamespaceAndSubtreeExpansion(unittest.TestCase):
    def test_no_namespace_schema_deep_target(self):
        schema_no_ns = """<?xml version="1.0" encoding="utf-8"?>
<schema>
  <element name="Invoices">
    <complexType>
      <sequence>
        <element name="Invoice" maxOccurs="unbounded">
          <complexType>
            <sequence>
              <element name="Header">
                <complexType>
                  <sequence>
                    <element name="InvoiceNumber" type="string"/>
                  </sequence>
                </complexType>
              </element>
              <element name="LineItem" minOccurs="0" maxOccurs="unbounded">
                <complexType>
                  <sequence>
                    <element name="Subline" minOccurs="0">
                      <complexType>
                        <sequence>
                          <element name="Commodity" minOccurs="0">
                            <complexType>
                              <sequence>
                                <element name="CommodityCodeQualifier" type="string" minOccurs="0"/>
                                <element name="CommodityCode" type="string" minOccurs="0"/>
                              </sequence>
                            </complexType>
                          </element>
                        </sequence>
                      </complexType>
                    </element>
                  </sequence>
                </complexType>
              </element>
            </sequence>
          </complexType>
        </element>
      </sequence>
    </complexType>
  </element>
</schema>
"""
        ctx = xsd_gen.XsdContext(schema_no_ns)
        target = None
        for el in ctx.schema_root.iter():
            if xsd_gen.tag(el) == "element" and el.get("name") == "Commodity":
                target = el
                break

        self.assertIsNotNone(target)
        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        xml_text, xpaths = builder.build_for_targets([target])

        # Verify full path is preserved without falling back to <Invoices>Sample</Invoices>
        self.assertIn("<Invoices>", xml_text)
        self.assertIn("<Invoice>", xml_text)
        self.assertIn("<Header>", xml_text)
        self.assertIn("<InvoiceNumber>", xml_text)
        self.assertIn("<LineItem>", xml_text)
        self.assertIn("<Subline>", xml_text)
        self.assertIn("<Commodity>", xml_text)
        self.assertIn("<CommodityCodeQualifier>", xml_text)
        self.assertIn("<CommodityCode>", xml_text)
        self.assertNotIn("<Invoices>\n  Sample", xml_text)

    def test_target_subtree_populates_optional_children(self):
        schema = """<?xml version="1.0" encoding="utf-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:element name="Root">
    <xs:complexType>
      <xs:sequence>
        <xs:element name="Section" minOccurs="0">
          <xs:complexType>
            <xs:sequence>
              <xs:element name="ItemA" type="xs:string" minOccurs="0"/>
              <xs:element name="ItemB" type="xs:string" minOccurs="0"/>
            </xs:sequence>
          </xs:complexType>
        </xs:element>
      </xs:sequence>
    </xs:complexType>
  </xs:element>
</xs:schema>
"""
        ctx = xsd_gen.XsdContext(schema)
        section_el = next(el for el in ctx.schema_root.iter() if xsd_gen.tag(el) == "element" and el.get("name") == "Section")

        # In required-only mode for Section target:
        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        xml_text, _ = builder.build_for_targets([section_el])

        self.assertIn("<Section>", xml_text)
        self.assertIn("<ItemA>", xml_text)
        self.assertIn("<ItemB>", xml_text)

        # In fragment mode for Section target:
        builder_frag = xsd_gen.XsdTreeBuilder(ctx, mode="fragment")
        frag_xml, _ = builder_frag.build_for_targets([section_el])
        self.assertIn("<Section>", frag_xml)
        self.assertIn("<ItemA>", frag_xml)
        self.assertIn("<ItemB>", frag_xml)

    def test_nested_choice_and_group(self):
        schema = """<?xml version="1.0" encoding="utf-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <xs:group name="SharedGroup">
    <xs:sequence>
      <xs:element name="GroupField" type="xs:string"/>
    </xs:sequence>
  </xs:group>
  <xs:element name="Doc">
    <xs:complexType>
      <xs:sequence>
        <xs:element name="Branch">
          <xs:complexType>
            <xs:sequence>
              <xs:choice>
                <xs:element name="ChoiceOpt1" type="xs:string"/>
                <xs:element name="ChoiceOpt2" type="xs:string"/>
              </xs:choice>
              <xs:group ref="SharedGroup"/>
            </xs:sequence>
          </xs:complexType>
        </xs:element>
      </xs:sequence>
    </xs:complexType>
  </xs:element>
</xs:schema>
"""
        ctx = xsd_gen.XsdContext(schema)
        branch_el = next(el for el in ctx.schema_root.iter() if xsd_gen.tag(el) == "element" and el.get("name") == "Branch")
        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        xml_text, _ = builder.build_for_targets([branch_el])

        self.assertIn("<ChoiceOpt1>", xml_text)
        self.assertIn("<GroupField>", xml_text)

    @unittest.skipUnless(os.path.exists(INVOICES_XSD), "Invoices.xsd not found")
    def test_real_invoices_commodity_target(self):
        with open(INVOICES_XSD, "r", encoding="utf-8") as f:
            content = f.read()

        ctx = xsd_gen.XsdContext(content)
        target = None
        for el in ctx.schema_root.iter():
            if xsd_gen.tag(el) == "element" and el.get("name") == "Commodity":
                if ctx.get_xpath(el) == "/Invoices/Invoice/LineItem/Subline/Commodity":
                    target = el
                    break

        self.assertIsNotNone(target)
        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        xml_text, xpaths = builder.build_for_targets([target])

        self.assertIn("<Invoices>", xml_text)
        self.assertIn("<Invoice>", xml_text)
        self.assertIn("<Header>", xml_text)
        self.assertIn("<InvoiceHeader>", xml_text)
        self.assertIn("<TradingPartnerId>", xml_text)
        self.assertIn("<LineItem>", xml_text)
        self.assertIn("<Subline>", xml_text)
        self.assertIn("<Commodity>", xml_text)
        self.assertIn("<CommodityCodeQualifier>A</CommodityCodeQualifier>", xml_text)
        self.assertIn("<CommodityCode>P2512</CommodityCode>", xml_text)
        self.assertNotIn("<Invoices>\n  Sample", xml_text)

    def test_deeply_nested_schema_no_maxdepth(self):
        # Construct an XML schema nested 15 levels deep
        layers = 15
        schema_parts = ['<?xml version="1.0" encoding="utf-8"?><xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema">']
        for i in range(layers):
            schema_parts.append(f'<xs:element name="Level{i}"><xs:complexType><xs:sequence>')
        schema_parts.append('<xs:element name="Leaf" type="xs:string"/>')
        for i in range(layers):
            schema_parts.append('</xs:sequence></xs:complexType></xs:element>')
        schema_parts.append('</xs:schema>')
        schema = "".join(schema_parts)

        ctx = xsd_gen.XsdContext(schema)
        leaf = next(el for el in ctx.schema_root.iter() if xsd_gen.tag(el) == "element" and el.get("name") == "Leaf")

        builder = xsd_gen.XsdTreeBuilder(ctx, mode="required-only")
        xml_text, _ = builder.build_for_targets([leaf])
        self.assertNotIn("<MaxDepth>", xml_text)
        self.assertIn("<Leaf>Sample</Leaf>", xml_text)
        self.assertIn("<Level0>", xml_text)
        self.assertIn(f"<Level{layers - 1}>", xml_text)


if __name__ == "__main__":
    unittest.main()
