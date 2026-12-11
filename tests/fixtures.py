SAMPLE_SCHEMA_XSD = """<?xml version="1.0" encoding="UTF-8"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
           xmlns:spsxs="http://www.spscommerce.com/RSX/SPSSchemaDefinition"
           elementFormDefault="qualified">

  <xs:element name="Shipment" type="ShipmentType"/>

  <xs:complexType name="ShipmentType">
    <xs:sequence>
      <xs:element name="Header">
        <xs:complexType>
          <xs:sequence>
            <xs:element name="ShipmentId">
              <xs:annotation>
                <xs:appinfo>
                  <spsxs:example>SHP-998877</spsxs:example>
                </xs:appinfo>
              </xs:annotation>
              <xs:simpleType>
                <xs:restriction base="xs:string">
                  <xs:maxLength value="20"/>
                </xs:restriction>
              </xs:simpleType>
            </xs:element>
            <xs:element name="ShipDate" type="xs:date"/>
            <xs:element name="CarrierCode" minOccurs="0">
              <xs:simpleType>
                <xs:restriction base="xs:string">
                  <xs:maxLength value="4"/>
                </xs:restriction>
              </xs:simpleType>
            </xs:element>
            <xs:element name="Status" type="StatusType" minOccurs="0"/>
            <xs:element name="Address" type="DetailedAddressType" minOccurs="0"/>
          </xs:sequence>
        </xs:complexType>
      </xs:element>

      <xs:element name="Items">
        <xs:complexType>
          <xs:sequence>
            <xs:element ref="Package" maxOccurs="unbounded"/>
          </xs:sequence>
        </xs:complexType>
      </xs:element>

      <xs:element name="Summary" minOccurs="0">
        <xs:complexType>
          <xs:sequence>
            <xs:element name="TotalPackages" type="xs:integer"/>
            <xs:element name="TotalWeight" type="xs:decimal" minOccurs="0"/>
          </xs:sequence>
        </xs:complexType>
      </xs:element>
    </xs:sequence>
    <xs:attribute name="version" type="xs:string" use="required"/>
    <xs:attribute name="testMode" type="xs:boolean" use="optional"/>
  </xs:complexType>

  <xs:element name="Package">
    <xs:complexType>
      <xs:sequence>
        <xs:element name="PackageId" type="xs:string"/>
        <xs:element name="TrackingNumber" type="xs:string" minOccurs="0"/>
        <xs:element name="Quantity" type="xs:int"/>
      </xs:sequence>
    </xs:complexType>
  </xs:element>

  <xs:complexType name="BaseAddressType">
    <xs:sequence>
      <xs:element name="Street" type="xs:string"/>
      <xs:element name="City" type="xs:string"/>
    </xs:sequence>
  </xs:complexType>

  <xs:complexType name="DetailedAddressType">
    <xs:complexContent>
      <xs:extension base="BaseAddressType">
        <xs:sequence>
          <xs:element name="PostalCode" type="xs:string"/>
        </xs:sequence>
      </xs:extension>
    </xs:complexContent>
  </xs:complexType>

  <xs:simpleType name="StatusType">
    <xs:restriction base="xs:string">
      <xs:enumeration value="PENDING"/>
      <xs:enumeration value="IN_TRANSIT"/>
      <xs:enumeration value="DELIVERED"/>
    </xs:restriction>
  </xs:simpleType>

</xs:schema>
"""
