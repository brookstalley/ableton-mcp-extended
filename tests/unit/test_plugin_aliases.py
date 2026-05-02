"""Unit tests for plugin alias resolution (T037)."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from MCP_Server.plugin_aliases import (
    resolve_alias,
    get_alias_for_param,
    get_categories,
    KNOWN_PLUGINS,
)


class TestResolveAlias:
    """Test resolve_alias function."""

    def test_known_alias_serum(self):
        # A known friendly alias for Serum should resolve to the real parameter name
        result = resolve_alias("Serum", "wavetable position")
        assert result == "Osc A WT Pos"

    def test_case_insensitive(self):
        # Alias lookup should be case-insensitive for user convenience
        result = resolve_alias("Serum", "Wavetable Position")
        assert result == "Osc A WT Pos"

    def test_unknown_alias_returns_none(self):
        # An alias that doesn't exist for the given plugin should return None
        result = resolve_alias("Serum", "nonexistent parameter")
        assert result is None

    def test_unknown_plugin_returns_none(self):
        # An unrecognized plugin name should return None even with a valid alias
        result = resolve_alias("SomeUnknownPlugin", "filter cutoff")
        assert result is None

    def test_real_name_not_resolved_as_alias(self):
        """Direct parameter names should NOT match as aliases — they are used as-is."""
        result = resolve_alias("Serum", "Osc A WT Pos")
        # "Osc A WT Pos" is a real name, not a friendly alias
        assert result is None

    def test_filter_cutoff(self):
        # The "filter cutoff" alias should resolve to Serum's internal parameter name
        result = resolve_alias("Serum", "filter cutoff")
        assert result == "Fil Cutoff"

    def test_macro(self):
        # Macro aliases should resolve correctly for Serum
        result = resolve_alias("Serum", "macro 1")
        assert result == "Macro 1"

    def test_device_name_contains_match(self):
        # Device names with extra text (e.g. "Serum FX") should still match "Serum" aliases
        result = resolve_alias("Serum FX", "filter cutoff")
        assert result == "Fil Cutoff"


class TestGetAliasForParam:
    """Test reverse alias lookup (real parameter name → friendly alias)."""

    def test_known_param(self):
        # A known real parameter name should return its friendly alias
        result = get_alias_for_param("Serum", "Osc A WT Pos")
        assert result == "wavetable position"

    def test_unknown_param(self):
        # A parameter name with no alias mapping should return None
        result = get_alias_for_param("Serum", "SomeRandomParam")
        assert result is None

    def test_unknown_plugin(self):
        # An unrecognized plugin should return None for any parameter
        result = get_alias_for_param("UnknownPlugin", "Osc A WT Pos")
        assert result is None


class TestGetCategories:
    """Test category retrieval for parameter grouping."""

    def test_serum_has_categories(self):
        # Serum should have well-known categories like Oscillator A and Filter
        cats = get_categories("Serum")
        assert cats is not None
        assert "Oscillator A" in cats
        assert "Filter" in cats

    def test_unknown_plugin_returns_none(self):
        # An unrecognized plugin should return None (no categories available)
        cats = get_categories("UnknownPlugin")
        assert cats is None

    def test_categories_have_prefixes(self):
        # Each category should contain parameter name prefixes for grouping
        cats = get_categories("Serum")
        assert "Osc A" in cats["Oscillator A"]


class TestServerImportPath:
    """Regression: server.py must self-add the repo root to sys.path so its
    deferred `from MCP_Server.plugin_aliases import ...` calls resolve when
    the server is launched as a script (`python /path/MCP_Server/server.py`).
    Without this, get_device_parameters and set_device_parameter fail at
    runtime with `No module named 'MCP_Server'` even though every other
    tool works fine on the same tracks/devices."""

    def test_repo_root_added_to_sys_path(self):
        # Importing the server module triggers the path manipulation.
        # Mock mcp framework deps the same way other test files do, so
        # importing MCP_Server.server doesn't fail on missing mcp pkg.
        from unittest.mock import MagicMock
        sys.modules.setdefault('mcp', MagicMock())
        sys.modules.setdefault('mcp.server', MagicMock())
        _fastmcp = MagicMock()
        _fastmcp.FastMCP.return_value.tool.return_value = lambda fn: fn
        sys.modules.setdefault('mcp.server.fastmcp', _fastmcp)

        from MCP_Server import server  # noqa: F401

        repo_root = os.path.abspath(os.path.join(
            os.path.dirname(__file__), '..', '..'))
        assert repo_root in sys.path, (
            "Expected repo root on sys.path after importing MCP_Server.server"
        )

    def test_deferred_plugin_aliases_import_resolves(self):
        # The exact import shape used inside get_device_parameters and
        # set_device_parameter must resolve after server.py has been loaded.
        from unittest.mock import MagicMock
        sys.modules.setdefault('mcp', MagicMock())
        sys.modules.setdefault('mcp.server', MagicMock())
        _fastmcp = MagicMock()
        _fastmcp.FastMCP.return_value.tool.return_value = lambda fn: fn
        sys.modules.setdefault('mcp.server.fastmcp', _fastmcp)

        from MCP_Server import server  # noqa: F401
        import importlib

        mod = importlib.import_module("MCP_Server.plugin_aliases")
        assert hasattr(mod, "resolve_alias")
        assert hasattr(mod, "get_alias_for_param")
        assert hasattr(mod, "get_categories")
