import sys
import os
from unittest.mock import MagicMock

# Setup sublime and sublime_plugin mocks before any plugin import
if "sublime" not in sys.modules:
    sys.modules["sublime"] = MagicMock()

if "sublime_plugin" not in sys.modules:
    sys.modules["sublime_plugin"] = MagicMock()

plugin_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if plugin_dir not in sys.path:
    sys.path.insert(0, plugin_dir)
