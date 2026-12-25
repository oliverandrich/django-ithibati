"""The docs render the API from docstrings and list every setting, so both must stay complete."""

import importlib
import inspect
import pkgutil
import re
from pathlib import Path

from django.test import SimpleTestCase

import ithibati
from ithibati import conf

DOCS = Path(__file__).parents[1] / "docs"


def resolve(dotted: str):
    """The object a dotted path names, such as ithibati.mail.send."""

    module, _, name = dotted.rpartition(".")
    try:
        return getattr(importlib.import_module(module), name)
    except ModuleNotFoundError:
        return importlib.import_module(dotted)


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
        names = re.findall(r"^\.\. auto(?:function|class|decorator|module):: (\S+)$", page, re.M)
        self.assertNotEqual(names, [])
        missing = [name for name in names if not inspect.getdoc(resolve(name))]
        self.assertEqual(missing, [])

    def test_every_data_entry_of_the_api_page_exists(self):
        page = (DOCS / "api.md").read_text()
        for name in re.findall(r"^\.\. autodata:: (\S+)$", page, re.M):
            with self.subTest(name=name):
                resolve(name)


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
