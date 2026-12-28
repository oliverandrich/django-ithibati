"""The docs render the API from docstrings and list every setting, so both must stay complete."""

import ast
import importlib
import inspect
import pkgutil
import re
from pathlib import Path

from django.test import SimpleTestCase

import ithibati
from ithibati import conf

DOCS = Path(__file__).parents[1] / "docs"


def docstring(dotted: str) -> str | None:
    """The docstring mkdocstrings shows for a class, a function or an attribute of a module."""

    item = pkgutil.resolve_name(dotted)
    if inspect.isclass(item) or inspect.isroutine(item):
        return inspect.getdoc(item)

    # An attribute's docstring is the string below it, which only the source holds.
    module, _, name = dotted.rpartition(".")
    body = ast.parse(inspect.getsource(importlib.import_module(module))).body
    for node, following in zip(body, body[1:], strict=False):
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == name:
            match following:
                case ast.Expr(value=ast.Constant(value=str(text))):
                    return text
    return None


class DocstringTest(SimpleTestCase):
    """The API reference renders from docstrings, so every documented name needs one."""

    def test_every_module_has_a_docstring(self):
        names = [info.name for info in pkgutil.walk_packages(ithibati.__path__, "ithibati.")]
        missing = [
            name
            for name in names
            if ".migrations" not in name and not inspect.getdoc(importlib.import_module(name))
        ]

        self.assertEqual(missing, [])

    def test_every_name_of_the_api_page_has_a_docstring(self):
        page = (DOCS / "api.md").read_text()
        entries = re.findall(
            r"^::: (\S+)$(?:\n    options:\n      members: \[(.+)\]$)?", page, re.M
        )
        self.assertNotEqual(entries, [])

        names = [name for name, _ in entries]
        names += [
            f"{name}.{member}"
            for name, members in entries
            for member in re.findall(r"\w+", members)
        ]

        missing = [name for name in names if not docstring(name)]
        self.assertEqual(missing, [])


class SettingsPageTest(SimpleTestCase):
    """docs/settings.md is the one page that lists every ITHIBATI key."""

    def test_every_setting_is_documented_with_its_default(self):
        page = (DOCS / "settings.md").read_text()
        parts = re.split(r"^### `(\w+)`$", page, flags=re.M)
        sections = dict(zip(parts[1::2], parts[2::2], strict=True))

        self.assertEqual(sorted(sections), sorted(conf.DEFAULTS))
        for key, default in conf.DEFAULTS.items():
            expected = f"Default: `{default!r}`".replace("'", '"')
            self.assertIn(expected, sections[key], key)
