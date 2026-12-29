"""UT-BE-06 (AC-179, AC-180): architectural boundaries of the core and plugins.

The checks parse the source trees with ``ast`` so no module is imported.
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "src" / "mailquery"
PLUGINS = ROOT / "src" / "mailquery_plugins"
CLIENT_DRIVER_NAMES = ("apple_mail", "outlook")
PLATFORM_ALLOWED = {"_platform.py", "init_wizard.py"}
VERSION_FUNCTION = "_version_line"


def _modules(root: Path) -> list[Path]:
    """Python modules under ``root``, excluding caches."""
    return sorted(
        path
        for path in root.rglob("*.py")
        if "__pycache__" not in path.parts
    )


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _imported_modules(tree: ast.AST) -> list[tuple[int, str]]:
    """Every absolute module named by an import statement."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.append((node.lineno, node.module or ""))
    return found


_CONTROL_BLOCKS = (
    ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith, ast.Match,
)


def _block_depth(node: ast.AST, current: int) -> int:
    """Deepest control-flow nesting inside one function body."""
    deepest = current
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        step = 1 if isinstance(child, _CONTROL_BLOCKS) else 0
        deepest = max(deepest, _block_depth(child, current + step))
    return deepest


def _function_nesting(node: ast.AST) -> int:
    """Deepest control-flow nesting of any function in the tree."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return _block_depth(node, 0)
    return max((_function_nesting(child) for child in ast.iter_child_nodes(node)), default=0)


class _PlatformUses(ast.NodeVisitor):
    """Collect references to ``sys.platform`` and ``platform.system``."""

    def __init__(self, skip_version_function: bool) -> None:
        self.skip_version_function = skip_version_function
        self.sys_names: set[str] = set()
        self.platform_names: set[str] = set()
        self.system_names: set[str] = set()
        self.found: list[int] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            name = alias.asname or alias.name
            if alias.name == "sys":
                self.sys_names.add(name)
            elif alias.name == "platform":
                self.platform_names.add(name)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module == "sys":
            for alias in node.names:
                if alias.name == "platform":
                    self.platform_names.add(alias.asname or alias.name)
        elif node.module == "platform":
            for alias in node.names:
                if alias.name == "system":
                    self.system_names.add(alias.asname or alias.name)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if self.skip_version_function and node.name == VERSION_FUNCTION:
            return
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        holder = node.value
        if (
            isinstance(holder, ast.Name)
            and holder.id in self.sys_names
            and node.attr == "platform"
        ):
            self.found.append(node.lineno)
        if (
            isinstance(holder, ast.Name)
            and holder.id in self.platform_names
            and node.attr == "system"
        ):
            self.found.append(node.lineno)
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in self.system_names:
            self.found.append(node.lineno)


class _ClientNameUses(ast.NodeVisitor):
    """Collect control constants and comparisons naming a mail client."""

    def __init__(self) -> None:
        self.found: list[tuple[int, str]] = []
        self._function_depth = 0

    def _literals(self, node: ast.AST) -> list[str]:
        names: list[str] = []
        for child in ast.walk(node):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                if child.value in CLIENT_DRIVER_NAMES:
                    names.append(child.value)
        return names

    def _assignment(self, node: ast.Assign | ast.AnnAssign) -> None:
        if self._function_depth:
            return
        value = node.value
        if value is None:
            return
        for name in self._literals(value):
            self.found.append((node.lineno, name))

    def visit_Assign(self, node: ast.Assign) -> None:
        self._assignment(node)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._assignment(node)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._function_depth += 1
        self.generic_visit(node)
        self._function_depth -= 1

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._function_depth += 1
        self.generic_visit(node)
        self._function_depth -= 1

    def visit_Compare(self, node: ast.Compare) -> None:
        operands = [node.left, *node.comparators]
        for operand in operands:
            for name in self._literals(operand):
                self.found.append((node.lineno, name))
        self.generic_visit(node)


class ArchitectureTests(unittest.TestCase):
    """UT-BE-06: boundary rules between the core and the plugin packages."""

    def test_ut_be_06_01_core_never_imports_the_plugin_package(self) -> None:
        """AC-179: no module under ``src/mailquery`` imports ``mailquery_plugins``."""
        modules = _modules(CORE)
        self.assertIn(CORE / "cli.py", modules)
        violations: list[str] = []
        for path in modules:
            for lineno, module in _imported_modules(_tree(path)):
                if module == "mailquery_plugins" or module.startswith("mailquery_plugins."):
                    violations.append(f"{path.relative_to(ROOT)}:{lineno}: {module}")
        self.assertEqual(violations, [], "core imports a plugin module")

    def test_ut_be_06_02_plugins_only_import_the_public_plugin_package(self) -> None:
        """AC-180: plugins import only ``mailquery.plugins`` from ``mailquery``."""
        modules = _modules(PLUGINS)
        self.assertTrue(modules, "no plugin modules found")
        violations: list[str] = []
        for path in modules:
            for lineno, module in _imported_modules(_tree(path)):
                if module != "mailquery" and not module.startswith("mailquery."):
                    continue
                if module == "mailquery.plugins" or module.startswith("mailquery.plugins."):
                    continue
                violations.append(f"{path.relative_to(ROOT)}:{lineno}: {module}")
        self.assertEqual(violations, [], "plugin imports a private core module")

    def test_ut_be_06_03_platform_queries_stay_in_the_allowed_modules(self) -> None:
        """AC-179: ``sys.platform``/``platform.system`` only in the allowed places."""
        violations: list[str] = []
        for path in _modules(CORE):
            if path.name in PLATFORM_ALLOWED:
                continue
            visitor = _PlatformUses(skip_version_function=path.name == "cli.py")
            visitor.visit(_tree(path))
            for lineno in visitor.found:
                violations.append(f"{path.relative_to(ROOT)}:{lineno}")
        self.assertEqual(violations, [], "platform query outside the allowed modules")

    def test_ut_be_06_04_core_has_no_client_name_control_constants(self) -> None:
        """AC-179: no module under ``src/mailquery`` controls behavior by client name."""
        violations: list[str] = []
        for path in _modules(CORE):
            visitor = _ClientNameUses()
            visitor.visit(_tree(path))
            for lineno, name in visitor.found:
                violations.append(f"{path.relative_to(ROOT)}:{lineno}: {name}")
        self.assertEqual(violations, [], "client name used as a control constant")

    def test_ut_be_06_05_telemetry_modules_keep_the_core_boundary_lazily(self) -> None:
        """AC-191, AC-196: telemetry stays in the core and imports lazily."""
        telemetry = CORE / "telemetry.py"
        hooks = CORE / "telemetry_hooks.py"
        self.assertTrue(telemetry.is_file())
        self.assertTrue(hooks.is_file())
        for path in (telemetry, hooks):
            tree = _tree(path)
            for lineno, module in _imported_modules(tree):
                self.assertFalse(
                    module == "mailquery_plugins" or module.startswith("mailquery_plugins."),
                    f"{path.name}:{lineno} imports {module}",
                )
            platform_uses = _PlatformUses(skip_version_function=False)
            platform_uses.visit(tree)
            self.assertEqual(platform_uses.found, [], f"{path.name} queries the platform")
            client_uses = _ClientNameUses()
            client_uses.visit(tree)
            self.assertEqual(client_uses.found, [], f"{path.name} names a client")
        top_level = [
            module
            for node in _tree(hooks).body
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for _, module in _imported_modules(node)
        ]
        self.assertEqual(
            [module for module in top_level if module.startswith("mailquery")], [],
            "telemetry_hooks imports a mailquery module at import time",
        )

    def test_ut_be_06_06_version_is_unchanged_and_telemetry_fits_limits(self) -> None:
        """AC-196: ``__version__`` stays 3.0.0a9 and the new modules obey the limits."""
        versions = [
            node.value.value
            for node in ast.walk(_tree(CORE / "__init__.py"))
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "__version__"
                    for target in node.targets)
            and isinstance(node.value, ast.Constant)
        ]
        self.assertEqual(versions, ["3.0.0a9"])
        for name in ("telemetry.py", "telemetry_hooks.py"):
            path = CORE / name
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertLessEqual(len(lines), 800, name)
            self.assertLessEqual(max(len(line) for line in lines), 120, name)
            self.assertLessEqual(_function_nesting(_tree(path)), 4, name)


if __name__ == "__main__":  # pragma: no cover - manual runs
    unittest.main()
