# XsdInstanceGenerator

A Sublime Text 3 & 4 plugin for XML Schema (XSD) analysis, cursor-based XPath resolution, and schema-ordered XML instance generation.

---

## Key Features

* **Root Sample Target XML Generation**: Generates a valid sample XML document containing all mandatory (`minOccurs >= 1`) elements and required attributes starting from the document root.
* **Schema-Ordered Element Injection**: Injects any selected optional element from the XSD into the sample XML at the exact position dictated by `<xs:sequence>` and schema definition.
* **Cursor-to-XPath Resolution**: Resolves the exact target XML XPath corresponding to the selected XSD element or attribute and copies it directly to the clipboard.
* **Multi-Mode Instance Generation**:
  * **Required Tree (For Selection)**: Generates the minimal XML hierarchy containing required nodes down to the selected element.
  * **Fragment (For Selection)**: Generates an isolated XML fragment for the selected element.
  * **Full Tree**: Recursively expands all child elements (both required and optional).
* **Intelligent Value Synthesis**:
  * Maps standard XSD types (`xs:string`, `xs:int`, `xs:decimal`, `xs:dateTime`, `xs:boolean`, `xs:base64Binary`, etc.) to realistic placeholder values.
  * Heuristic detection based on element name patterns (`id`, `uuid`, `price`, `qty`, `date`, `email`, `currency`, etc.).
  * Honors schema `<xs:enumeration>` constraints and extracts `<xs:appinfo>` example values when available.
* **Context-Aware Activation**: Commands are automatically enabled/visible when inspecting `.xsd` or `.xml` schemas, preventing palette and context menu pollution.
* **Zero External Dependencies**: Pure Python standard library implementation (`xml.etree.ElementTree`, `minidom`, `collections.deque`).

---

## Architectural Workflow

```
[ XSD Buffer in Sublime Text ]
              │
              ├──► [ Generate Sample Target XML ]
              │       │
              │       └─► Creates root_sample.xml with required skeleton
              │
              ├──► Select optional element/attribute in XSD
              │       │
              │       ├─► [ Copy XML XPath ] ────────► XPath copied to clipboard
              │       │
              │       └─► [ Add Selected Element ] ──► Injected at schema-ordered position
              │
              └──► [ Generate XML Tree / Fragment ] ─► Standalone instance buffer
```

---

## Installation

### Manual Installation

1. Open Sublime Text.
2. In the menu bar, navigate to **Preferences** -> **Browse Packages...**.
3. Clone or copy this repository into the `Packages` directory:

```bash
cd "<Packages directory>"
git clone https://github.com/jeffery9/XsdInstanceGenerator.git
```

4. Restart Sublime Text or let the plugin auto-reload.

---

## Available Commands

| Command Title | Command Name | Arguments | Description |
| :--- | :--- | :--- | :--- |
| `XSD: Generate Sample Target XML (From Root)` | `xsd_generate_sample_xml` | None | Builds a complete sample XML containing all mandatory elements and attributes. |
| `XSD: Add Selected Element to Sample XML` | `xsd_add_element_to_sample_xml` | None | Injects the currently selected XSD element into the active sample XML buffer at its schema-ordered location. |
| `XSD: Copy XML XPath for Selected Element` | `xsd_get_xpath` | None | Computes and copies the target XPath for the element under the cursor. |
| `XSD: Generate XML Required Tree (For Selection)` | `xsd_instance_generator` | `{"mode": "required-only"}` | Generates the XML branch for the current selection with required siblings and children. |
| `XSD: Generate XML Fragment (For Selection)` | `xsd_instance_generator` | `{"mode": "fragment"}` | Generates an isolated XML fragment for the selected node. |
| `XSD: Generate XML Full Tree` | `xsd_instance_generator` | `{"mode": "full"}` | Generates a fully expanded XML tree for the selection. |

---

## Running Tests

The test suite runs against Python standard `unittest`:

```bash
cd /path/to/XsdInstanceGenerator
PYTHONPATH=. python3 -m unittest discover -s tests
```

---

## Compatibility

* Sublime Text 3 (Build 3143+) and Sublime Text 4
* Python 3.8+ runtime bundled in Sublime Text
