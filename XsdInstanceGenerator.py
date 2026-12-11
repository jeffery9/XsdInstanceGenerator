import sublime
import sublime_plugin
import xml.etree.ElementTree as ET
from xml.dom import minidom
from collections import deque
import re
import random
import uuid
import datetime

NS = {
    "xsd": "http://www.w3.org/2001/XMLSchema",
    "xs": "http://www.w3.org/2001/XMLSchema"
}

# ============================================================
# SAMPLE VALUES & TYPE DICTIONARIES
# ============================================================

TYPE_VAL = {
    "string": "Sample",
    "token": "Token",
    "normalizedString": "Sample",

    "int": "1",
    "integer": "1",
    "short": "1",
    "long": "1001",
    "positiveInteger": "1",
    "nonNegativeInteger": "0",
    "negativeInteger": "-1",
    "nonPositiveInteger": "0",
    "unsignedInt": "1",
    "unsignedShort": "1",
    "unsignedByte": "1",
    "byte": "1",

    "float": "1.0",
    "double": "1.0",
    "decimal": "100.00",

    "boolean": "true",

    "date": "2026-01-01",
    "dateTime": "2026-01-01T00:00:00",
    "time": "00:00:00",

    "base64Binary": "AQID",
    "hexBinary": "010203",

    "anyURI": "https://example.com"
}

NAME_HINTS = {
    r"id$|identifier$": "1001",
    r"guid$|uuid$": lambda: str(uuid.uuid4()),
    r"email$": "test@example.com",
    r"code$": "00",
    r"status$": "ACTIVE",
    r"qty$|quantity$": "1",
    r"price$|amount$|total$|cost$|fee$": "100.00",
    r"date$": lambda: "2026-01-01",
    r"time$": lambda: "00:00:00",
    r"phone$|fax$": "+1-800-555-0199",
    r"url$|uri$": "https://example.com",
    r"currency$": "USD",
    r"country$": "US",
    r"state$": "IL",
    r"zip$|postal$": "60601"
}


# ============================================================
# HELPERS
# ============================================================

def local(name):
    if not name:
        return None
    return name.split(":")[-1]


def tag(node):
    if node is None or not hasattr(node, "tag"):
        return ""
    if "}" in node.tag:
        return node.tag.split("}")[-1]
    return node.tag


def find_child_by_tag(node, tags):
    if node is None:
        return None
    for child in node:
        if tag(child) in tags:
            return child
    return None


def find_children_by_tag(node, tags):
    if node is None:
        return []
    return [child for child in node if tag(child) in tags]


def find_descendant_by_tag(node, tags):
    if node is None:
        return None
    for el in node.iter():
        if el is not node and tag(el) in tags:
            return el
    return None


def find_descendants_by_tag(node, tags):
    if node is None:
        return []
    return [el for el in node.iter() if el is not node and tag(el) in tags]


def get_effective_children(ctx, container):
    items = []
    if container is None:
        return items
    for child in container:
        t = tag(child)
        if t == "element":
            items.append(child)
        elif t == "group":
            ref = local(child.get("ref"))
            if ref and ref in ctx.global_groups:
                items.extend(get_effective_children(ctx, ctx.global_groups[ref]))
        elif t == "choice":
            choice_elems = get_effective_children(ctx, child)
            items.append(("choice", choice_elems))
        elif t in ("sequence", "all"):
            items.extend(get_effective_children(ctx, child))
    return items


def find_first(node, paths, ns=None):
    if node is None:
        return None
    for p in paths:
        found = node.find(p, ns) if ns else node.find(p)
        if found is not None:
            return found
    return None


# ============================================================
# SCHEMA CONTEXT & GRAPH RESOLVER
# ============================================================

class XsdContext:
    def __init__(self, content):
        self.content = content
        self.schema_root = ET.fromstring(content)
        self.parent_map = {}
        for parent in self.schema_root.iter():
            for child in parent:
                self.parent_map[child] = parent

        self.global_types = {}
        self.global_elements = {}
        self.global_groups = {}
        self.ref_users = {}
        self.type_users = {}
        self.group_users = {}

        for el in self.schema_root:
            name = el.get("name")
            if not name:
                continue
            t = tag(el)
            if t in ("complexType", "simpleType"):
                self.global_types[name] = el
            elif t == "element":
                self.global_elements[name] = el
            elif t == "group":
                self.global_groups[name] = el

        for node in self.schema_root.iter():
            r = local(node.get("ref"))
            if r:
                t = tag(node)
                if t == "element":
                    self.ref_users.setdefault(r, []).append(node)
                elif t == "group":
                    self.group_users.setdefault(r, []).append(node)
            tp = local(node.get("type"))
            if tp:
                self.type_users.setdefault(tp, []).append(node)
            b = local(node.get("base"))
            if b:
                self.type_users.setdefault(b, []).append(node)

        # Document root elements: global elements not referenced by any other element
        self.doc_roots = [el for name, el in self.global_elements.items() if name not in self.ref_users]
        if not self.doc_roots and self.global_elements:
            self.doc_roots = list(self.global_elements.values())[:1]

        self._build_position_index()

    def _build_position_index(self):
        self.position_index = []
        # Replace comments with space padding to maintain character offsets
        clean_content = re.sub(r'<!--.*?-->', lambda m: ' ' * len(m.group(0)), self.content, flags=re.S)
        pattern = re.compile(
            r'<(?:[a-zA-Z0-9_-]+:)?(element|complexType|simpleType|attribute|enumeration)\b',
            re.I
        )
        matches = list(pattern.finditer(clean_content))
        xml_nodes = [
            el for el in self.schema_root.iter()
            if tag(el) in ("element", "complexType", "simpleType", "attribute", "enumeration")
        ]
        limit = min(len(matches), len(xml_nodes))
        for i in range(limit):
            self.position_index.append({
                "start": matches[i].start(),
                "node": xml_nodes[i]
            })

    def find_node_by_pos(self, pos):
        best = None
        for item in self.position_index:
            if item["start"] <= pos:
                best = item["node"]
            else:
                break
        return self.normalize_target_node(best)

    def normalize_target_node(self, node):
        if node is None:
            return None
        cur = node
        while cur is not None:
            t = tag(cur)
            if t in ("element", "attribute"):
                return cur
            cur = self.parent_map.get(cur)
        return node

    def get_parent_candidates(self, node):
        parents = []
        p = self.parent_map.get(node)
        if p is not None:
            if p == self.schema_root:
                name = node.get("name")
                t = tag(node)
                if t == "element":
                    for user in self.ref_users.get(name, []):
                        parents.append(user)
                elif t in ("complexType", "simpleType"):
                    for user in self.type_users.get(name, []):
                        parents.append(user)
                elif t == "group":
                    for user in self.group_users.get(name, []):
                        parents.append(user)
            else:
                parents.append(p)
        return parents

    def find_path_to_root(self, target_node):
        if target_node is None:
            return []
        queue = deque([(target_node, [target_node])])
        visited = {target_node}
        while queue:
            curr, path = queue.popleft()
            if curr in self.doc_roots:
                return path[::-1] # return from root down to target
            for parent in self.get_parent_candidates(curr):
                if parent not in visited:
                    visited.add(parent)
                    queue.append((parent, path + [parent]))
        return path[::-1]

    def get_xpath(self, target_node):
        raw_path = self.find_path_to_root(target_node)
        if not raw_path:
            return "/"
        xpath_parts = []
        for n in raw_path:
            t = tag(n)
            name = n.get("name") or local(n.get("ref"))
            if t == "element" and name:
                if not xpath_parts or xpath_parts[-1] != name:
                    xpath_parts.append(name)
            elif t == "attribute" and name:
                xpath_parts.append("@" + name)
        return "/" + "/".join(xpath_parts)

    def get_element_children_order(self, element_node):
        ref_name = local(element_node.get("ref"))
        if ref_name and ref_name in self.global_elements:
            element_node = self.global_elements[ref_name]

        ct = find_child_by_tag(element_node, ("complexType",))
        t_ref = local(element_node.get("type"))
        if ct is None and t_ref and t_ref in self.global_types:
            tn = self.global_types[t_ref]
            if tag(tn) == "complexType":
                ct = tn
        if ct is None:
            return []

        seq = find_descendant_by_tag(ct, ("sequence", "choice", "all"))
        if seq is None:
            return []

        order = []
        effective = get_effective_children(self, seq)
        for item in effective:
            if isinstance(item, tuple) and item[0] == "choice":
                choices = item[1]
            else:
                choices = [item]
            for c in choices:
                if tag(c) == "element":
                    name = c.get("name") or local(c.get("ref"))
                    if name and name not in order:
                        order.append(name)
        return order

    def get_sample_value(self, el):
        # 1. Appinfo example (highest authority in SPS Commerce RSX)
        for app in find_descendants_by_tag(el, ("appinfo",)):
            for ex in app:
                if "example" in tag(ex).lower() and ex.text:
                    return ex.text.strip()

        # 2. Enumeration in local element or simpleType
        enums = find_descendants_by_tag(el, ("enumeration",))
        if len(enums) > 0:
            return enums[0].get("value", "Sample")

        # 3. Restriction base or type attribute
        r = find_descendant_by_tag(el, ("restriction",))
        base = local(r.get("base")) if r is not None else None
        if not base:
            base = local(el.get("type"))

        if base and base in self.global_types:
            tn = self.global_types[base]
            g_enums = find_descendants_by_tag(tn, ("enumeration",))
            if len(g_enums) > 0:
                return g_enums[0].get("value", "Sample")
            r2 = find_descendant_by_tag(tn, ("restriction",))
            if r2 is not None:
                base = local(r2.get("base")) or base

        t = (base or "string").lower()
        if t in ("date",):
            return "2026-01-01"
        if t in ("time",):
            return "00:00:00"
        if t in ("datetime",):
            return "2026-01-01T00:00:00"
        if t in ("boolean",):
            return "true"
        if t in ("int", "integer", "short", "long", "positiveinteger", "nonnegativeinteger", "unsignedint"):
            return "1"
        if t in ("decimal", "float", "double"):
            return "100.00"

        # String restrictions
        name = (el.get("name") or local(el.get("ref")) or "").lower()
        for pat, val in NAME_HINTS.items():
            if re.search(pat, name, re.I):
                if callable(val):
                    return str(val())
                return val

        if r is not None:
            max_len = find_descendant_by_tag(r, ("maxLength",))
            if max_len is not None:
                ml = int(max_len.get("value"))
                val = "Sample"
                if len(val) > ml:
                    return val[:ml]

        return TYPE_VAL.get(base, "Sample")


# ============================================================
# XML TREE BUILDER
# ============================================================

class XsdTreeBuilder:
    MAX_DEPTH = 20
    MAX_OCCURS = 3

    def __init__(self, ctx, mode="required-only"):
        self.ctx = ctx
        self.mode = mode # 'required-only', 'path', 'fragment', 'full'
        self.active_keys = set()
        self.target_keys = set()

    def build_sample_tree(self):
        """Generates the base sample target XML starting from Document Root."""
        if not self.ctx.doc_roots:
            return None
        root_node = self.ctx.doc_roots[0]
        self.active_keys = set()
        self.target_keys = set()
        xml_root = self._build_element(root_node, depth=0, visited=set(), is_target_subtree=False)
        if xml_root is None:
            return None

        raw = ET.tostring(xml_root, encoding="unicode")
        pretty = minidom.parseString(raw).toprettyxml(indent="  ")
        return "\n".join(line for line in pretty.splitlines() if line.strip())

    def build_for_targets(self, targets):
        if not targets:
            return None, []

        xpaths = []
        all_active_nodes = set()
        roots = []

        for target in targets:
            raw_path = self.ctx.find_path_to_root(target)
            if raw_path:
                for n in raw_path:
                    all_active_nodes.add(n)
                first_elem = next((n for n in raw_path if tag(n) == "element"), raw_path[0])
                if first_elem not in roots:
                    roots.append(first_elem)
            xpaths.append(self.ctx.get_xpath(target))

        self.active_keys = {self._node_key(n) for n in all_active_nodes}
        self.target_keys = {self._node_key(t) for t in targets}

        if self.mode == "fragment":
            fragments = []
            for t in targets:
                frag = self._build_element(t, depth=0, visited=set(), is_target_subtree=True)
                if frag is not None:
                    fragments.append(frag)
            merged = self._merge(fragments)
        else:
            fragments = []
            for r in roots:
                frag = self._build_element(r, depth=0, visited=set(), is_target_subtree=False)
                if frag is not None:
                    fragments.append(frag)
            merged = self._merge(fragments)

        # Inject Target XPath comment at the top
        comment_lines = ["", "  Target XPath(s):"]
        for xp in xpaths:
            comment_lines.append(f"    {xp}")
        comment_lines.append("")
        comment_node = ET.Comment("\n".join(comment_lines))
        merged.insert(0, comment_node)

        raw = ET.tostring(merged, encoding="unicode")
        pretty = minidom.parseString(raw).toprettyxml(indent="  ")
        cleaned_xml = "\n".join(line for line in pretty.splitlines() if line.strip())
        return cleaned_xml, xpaths

    def _node_key(self, node):
        if node is None:
            return None
        return (tag(node), node.get("name"), node.get("ref"), id(node))

    def _is_active(self, node):
        if self._node_key(node) in self.active_keys:
            return True
        ref_name = local(node.get("ref"))
        if ref_name and ref_name in self.ctx.global_elements:
            if self._node_key(self.ctx.global_elements[ref_name]) in self.active_keys:
                return True
        return False

    def _is_target(self, node):
        if self._node_key(node) in self.target_keys:
            return True
        ref_name = local(node.get("ref"))
        if ref_name and ref_name in self.ctx.global_elements:
            if self._node_key(self.ctx.global_elements[ref_name]) in self.target_keys:
                return True
        return False

    def _build_element(self, node, depth, visited, is_target_subtree=False):
        is_active = self._is_active(node)
        if depth > self.MAX_DEPTH and not is_active:
            return None

        if tag(node) != "element":
            x = ET.Element("Value")
            x.text = "Sample"
            return x

        ref_name = local(node.get("ref"))
        if ref_name and ref_name in self.ctx.global_elements:
            key = ("ref", ref_name)
            if key in visited:
                x = ET.Element(ref_name)
                x.text = "recursive"
                return x
            return self._build_element(self.ctx.global_elements[ref_name], depth, visited | {key}, is_target_subtree)

        name = node.get("name") or ref_name or "Element"
        el = ET.Element(name)

        if self._is_target(node):
            is_target_subtree = True

        self._append_attributes(el, node, is_target_subtree)

        ct = find_child_by_tag(node, ("complexType",))
        if ct is not None:
            sc = find_child_by_tag(ct, ("simpleContent",))
            if sc is not None:
                el.text = self.ctx.get_sample_value(node)
                return el
            self._process_complex(el, ct, depth, visited, is_target_subtree)
            return el

        st = find_child_by_tag(node, ("simpleType",))
        if st is not None:
            el.text = self.ctx.get_sample_value(node)
            return el

        t_ref = local(node.get("type"))
        if t_ref:
            if t_ref in self.ctx.global_types:
                type_node = self.ctx.global_types[t_ref]
                if tag(type_node) == "complexType":
                    key = ("type", t_ref)
                    if key in visited:
                        el.text = "recursive"
                        return el
                    sc = find_child_by_tag(type_node, ("simpleContent",))
                    if sc is not None:
                        el.text = self.ctx.get_sample_value(node)
                        return el
                    self._process_complex(el, type_node, depth, visited | {key}, is_target_subtree)
                    return el

        el.text = self.ctx.get_sample_value(node)
        return el

    def _process_complex(self, parent, ct, depth, visited, is_target_subtree):
        ext = find_descendant_by_tag(ct, ("extension",))
        if ext is not None:
            base = local(ext.get("base"))
            if base in self.ctx.global_types:
                self._process_complex(parent, self.ctx.global_types[base], depth, visited, is_target_subtree)
            container = find_child_by_tag(ext, ("sequence", "choice", "all"))
        else:
            container = find_child_by_tag(ct, ("sequence", "choice", "all"))

        if container is None:
            container = find_descendant_by_tag(ct, ("sequence", "choice", "all"))

        if container is None:
            return

        items = get_effective_children(self.ctx, container)
        if not items:
            return

        for item in items:
            if isinstance(item, tuple) and item[0] == "choice":
                choices = item[1]
                if not choices:
                    continue
                child = next((c for c in choices if self._is_active(c)), choices[0])
            else:
                child = item

            min_occurs = int(child.get("minOccurs", "1"))
            is_active = self._is_active(child)

            if self.mode == "path":
                if not is_active:
                    continue
            elif self.mode in ("required-only", "fragment"):
                if not is_active:
                    # Inside the target's subtree, generate the direct fields so target is not an empty shell
                    if not is_target_subtree and min_occurs == 0:
                        continue

            max_occurs = child.get("maxOccurs", "1")
            if max_occurs == "unbounded":
                cnt = max(1, min_occurs)
            else:
                cnt = max(1, int(max_occurs))
            cnt = min(cnt, self.MAX_OCCURS)

            # In required-only mode, only the target node itself expands all its direct fields;
            # subsequent descendants only expand required fields to avoid runaway tree growth.
            next_is_target_subtree = False
            if self.mode == "full":
                next_is_target_subtree = True

            for _ in range(cnt):
                child_el = self._build_element(child, depth + 1, visited, next_is_target_subtree)
                if child_el is not None:
                    parent.append(child_el)

    def _append_attributes(self, parent, node, is_target_subtree):
        ct = find_child_by_tag(node, ("complexType",))
        t_ref = local(node.get("type"))
        if ct is None and t_ref and t_ref in self.ctx.global_types:
            tn = self.ctx.global_types[t_ref]
            if tag(tn) == "complexType":
                ct = tn

        if ct is None:
            return

        attrs = find_descendants_by_tag(ct, ("attribute",))
        for attr in attrs:
            name = attr.get("name") or local(attr.get("ref"))
            if not name:
                continue
            use = attr.get("use", "optional")
            is_attr_active = self._is_active(attr)

            if self.mode == "required-only":
                if use != "required" and not is_attr_active and not is_target_subtree:
                    continue
            elif self.mode == "path":
                if not is_attr_active:
                    continue

            val = self.ctx.get_sample_value(attr)
            parent.set(name, val)

    def _merge(self, fragments):
        if not fragments:
            return ET.Element("Empty")

        if len(fragments) == 1:
            return fragments[0]

        if all(x.tag == fragments[0].tag for x in fragments):
            root = ET.Element(fragments[0].tag)
            for f in fragments:
                for c in f:
                    if not any(e.tag == c.tag for e in root):
                        root.append(c)
            return root

        wrapper = ET.Element("MultiSelection")
        for f in fragments:
            wrapper.append(f)
        return wrapper


# ============================================================
# XML NODE INJECTOR
# ============================================================

def add_element_to_xml_tree(ctx, root_xml, target_node):
    """
    Injects target_node (and any missing ancestor containers) into root_xml
    according to schema sequence ordering and with correct data types.
    """
    raw_path = ctx.find_path_to_root(target_node)
    if not raw_path:
        return False, "Could not determine path to schema root."

    # Deduplicate consecutive nodes with identical name (ref vs name definition)
    elem_path_nodes = []
    for n in raw_path:
        t = tag(n)
        if t in ("element", "attribute"):
            name = n.get("name") or local(n.get("ref"))
            if not elem_path_nodes or (elem_path_nodes[-1].get("name") or local(elem_path_nodes[-1].get("ref"))) != name:
                elem_path_nodes.append(n)

    if not elem_path_nodes:
        return False, "No element nodes in path."

    root_tag = elem_path_nodes[0].get("name") or local(elem_path_nodes[0].get("ref"))
    if root_xml.tag != root_tag:
        return False, f"Root tag mismatch: XML root is <{root_xml.tag}>, expected <{root_tag}>."

    current_xml = root_xml

    for i in range(1, len(elem_path_nodes)):
        curr_schema_node = elem_path_nodes[i]
        curr_tag = curr_schema_node.get("name") or local(curr_schema_node.get("ref"))
        is_attr = (tag(curr_schema_node) == "attribute")
        is_last = (i == len(elem_path_nodes) - 1)

        if is_attr:
            val = ctx.get_sample_value(curr_schema_node)
            current_xml.set(curr_tag, val)
            break

        child_xml = current_xml.find(curr_tag)
        if child_xml is None:
            child_xml = ET.Element(curr_tag)
            if is_last:
                # If target has required children, generate them
                builder = XsdTreeBuilder(ctx, mode="required-only")
                built = builder._build_element(curr_schema_node, depth=0, visited=set(), is_target_subtree=True)
                if built is not None:
                    child_xml = built
            else:
                # Intermediary container
                pass

            parent_schema_node = elem_path_nodes[i - 1]
            child_order = ctx.get_element_children_order(parent_schema_node)

            insert_idx = len(current_xml)
            if curr_tag in child_order:
                target_rank = child_order.index(curr_tag)
                for c_idx, existing_c in enumerate(current_xml):
                    if existing_c.tag in child_order:
                        if child_order.index(existing_c.tag) > target_rank:
                            insert_idx = c_idx
                            break
            current_xml.insert(insert_idx, child_xml)
        elif is_last:
            # Already exists, refresh value
            child_xml.text = ctx.get_sample_value(curr_schema_node)

        current_xml = child_xml

    return True, elem_path_nodes[-1].get("name") or local(elem_path_nodes[-1].get("ref"))


# ============================================================

def is_xsd_view(view):
    """
    Checks if the active view contains XSD/XML schema content or has an XSD syntax/file extension.
    """
    if not view:
        return False
    try:
        fn = view.file_name() if callable(getattr(view, "file_name", None)) else None
        if fn and isinstance(fn, str) and fn.lower().endswith(".xsd"):
            return True

        settings = view.settings() if callable(getattr(view, "settings", None)) else None
        syntax = (settings.get("syntax") if settings and callable(getattr(settings, "get", None)) else "") or ""
        if isinstance(syntax, str) and "XSD" in syntax:
            return True

        size = view.size() if callable(getattr(view, "size", None)) else 0
        if isinstance(size, int) and size > 0:
            limit = min(size, 2048)
            head = view.substr(sublime.Region(0, limit))
            if isinstance(head, str):
                if "http://www.w3.org/2001/XMLSchema" in head or "<xs:schema" in head or "<xsd:schema" in head:
                    return True
                if ("XML" in syntax or (fn and isinstance(fn, str) and fn.lower().endswith(".xml"))) and "<schema" in head:
                    return True
    except Exception:
        return False
    return False

# COMMAND 1: GENERATE SAMPLE TARGET XML
# ============================================================

class XsdGenerateSampleXmlCommand(sublime_plugin.TextCommand):
    """
    Generates a complete, valid sample target XML with all mandatory elements and correct types.
    """
    def is_visible(self, **kwargs):
        return is_xsd_view(self.view)

    def is_enabled(self, **kwargs):
        return is_xsd_view(self.view)

    def run(self, edit):
        content = self.view.substr(
            sublime.Region(0, self.view.size())
        ).lstrip("\ufeff")

        try:
            ctx = XsdContext(content)
        except Exception as e:
            sublime.error_message(f"XSD parse failed:\n\n{e}")
            return

        builder = XsdTreeBuilder(ctx, mode="required-only")
        xml_text = builder.build_sample_tree()

        if not xml_text:
            sublime.status_message("Failed to generate sample target XML.")
            return

        window = self.view.window()
        if not window:
            return

        v = window.new_file()
        root_name = ctx.doc_roots[0].get("name") if ctx.doc_roots else "target"
        v.set_name(f"{root_name}_sample.xml")
        v.set_syntax_file("Packages/XML/XML.sublime-syntax")
        v.run_command("append", {"characters": xml_text})
        sublime.status_message(f"Generated sample target XML: <{root_name}>")


# ============================================================
# COMMAND 2: GET ELEMENT TARGET XPATH
# ============================================================

class XsdGetXpathCommand(sublime_plugin.TextCommand):
    """
    Returns and copies the target XML XPath of the selected XSD element(s).
    """
    def is_visible(self, **kwargs):
        return is_xsd_view(self.view)

    def is_enabled(self, **kwargs):
        return is_xsd_view(self.view)

    def run(self, edit):
        content = self.view.substr(
            sublime.Region(0, self.view.size())
        ).lstrip("\ufeff")

        try:
            ctx = XsdContext(content)
        except Exception as e:
            sublime.error_message(f"XSD parse failed:\n\n{e}")
            return

        targets = []
        for sel in self.view.sel():
            node = ctx.find_node_by_pos(sel.begin())
            if node is not None and node not in targets:
                targets.append(node)

        if not targets:
            sublime.status_message("No XSD element or attribute selected.")
            return

        xpaths = [ctx.get_xpath(t) for t in targets]
        xpath_text = "\n".join(xpaths)
        sublime.set_clipboard(xpath_text)

        if len(xpaths) == 1:
            msg = f"XPath copied: {xpaths[0]}"
        else:
            msg = f"{len(xpaths)} XPaths copied to clipboard."
        sublime.status_message(msg)

        window = self.view.window()
        if window:
            window.show_quick_panel(xpaths, None)


# ============================================================
# COMMAND 3: ADD SELECTED ELEMENT TO SAMPLE XML
# ============================================================

class XsdAddElementToSampleXmlCommand(sublime_plugin.TextCommand):
    """
    Adds the selected XSD element to the sample target XML at its schema-ordered position.
    """
    def is_visible(self, **kwargs):
        return is_xsd_view(self.view)

    def is_enabled(self, **kwargs):
        return is_xsd_view(self.view)

    def run(self, edit):
        content = self.view.substr(
            sublime.Region(0, self.view.size())
        ).lstrip("\ufeff")

        try:
            ctx = XsdContext(content)
        except Exception as e:
            sublime.error_message(f"XSD parse failed:\n\n{e}")
            return

        targets = []
        for sel in self.view.sel():
            node = ctx.find_node_by_pos(sel.begin())
            if node is not None and node not in targets:
                targets.append(node)

        if not targets:
            sublime.status_message("No XSD element selected.")
            return

        target_node = targets[0]
        target_name = target_node.get("name") or local(target_node.get("ref"))
        target_xpath = ctx.get_xpath(target_node)

        window = self.view.window()
        if not window:
            return

        # Find existing open sample XML view
        target_view = None
        for v in window.views():
            v_name = v.name() or ""
            syntax = v.settings().get("syntax") or ""
            if "_sample.xml" in v_name or v_name == "sample_target.xml" or "XML" in syntax:
                if v != self.view: # Not the XSD itself
                    target_view = v
                    break

        if target_view is not None:
            xml_content = target_view.substr(sublime.Region(0, target_view.size()))
            try:
                root_xml = ET.fromstring(xml_content)
            except Exception:
                # If existing content unparseable, regenerate
                builder = XsdTreeBuilder(ctx, mode="required-only")
                xml_content = builder.build_sample_tree()
                root_xml = ET.fromstring(xml_content)
        else:
            # Generate new sample XML view
            builder = XsdTreeBuilder(ctx, mode="required-only")
            xml_content = builder.build_sample_tree()
            root_xml = ET.fromstring(xml_content)
            target_view = window.new_file()
            root_tag = root_xml.tag
            target_view.set_name(f"{root_tag}_sample.xml")
            target_view.set_syntax_file("Packages/XML/XML.sublime-syntax")

        # Inject selected element into root_xml
        ok, res = add_element_to_xml_tree(ctx, root_xml, target_node)
        if not ok:
            sublime.error_message(f"Failed to add element:\n\n{res}")
            return

        # Serialize & format
        raw = ET.tostring(root_xml, encoding="unicode")
        pretty = minidom.parseString(raw).toprettyxml(indent="  ")
        formatted_xml = "\n".join(line for line in pretty.splitlines() if line.strip())

        # Update target view
        target_view.run_command("select_all")
        target_view.run_command("insert", {"characters": formatted_xml})
        window.focus_view(target_view)

        sublime.set_clipboard(target_xpath)
        sublime.status_message(f"Added <{target_name}> to sample XML. XPath: {target_xpath}")


# ============================================================
# COMPATIBILITY COMMAND: INSTANCE GENERATOR
# ============================================================

class XsdInstanceGeneratorCommand(sublime_plugin.TextCommand):
    """
    Generates the complete XML tree containing required nodes for the selected XSD node(s).
    """
    def is_visible(self, **kwargs):
        return is_xsd_view(self.view)

    def is_enabled(self, **kwargs):
        return is_xsd_view(self.view)

    def run(self, edit, mode="required-only"):
        content = self.view.substr(
            sublime.Region(0, self.view.size())
        ).lstrip("\ufeff")

        try:
            ctx = XsdContext(content)
        except Exception as e:
            sublime.error_message(f"XSD parse failed:\n\n{e}")
            return

        targets = []
        for sel in self.view.sel():
            node = ctx.find_node_by_pos(sel.begin())
            if node is not None and node not in targets:
                targets.append(node)

        if not targets:
            sublime.status_message("No XSD element selected.")
            return

        builder = XsdTreeBuilder(ctx, mode=mode)
        xml_text, xpaths = builder.build_for_targets(targets)

        if not xml_text:
            sublime.status_message("Failed to generate XML instance.")
            return

        if xpaths:
            sublime.set_clipboard(xpaths[0])
            sublime.status_message(f"XML generated. XPath copied: {xpaths[0]}")

        self._show(xml_text)

    def _show(self, content):
        window = self.view.window()
        if not window:
            return
        v = window.new_file()
        v.set_name("xml_instance.xml")
        v.set_syntax_file("Packages/XML/XML.sublime-syntax")
        v.run_command("append", {"characters": content})
