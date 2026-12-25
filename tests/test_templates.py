"""The templates style themselves through ithibati.css alone, so they fit any project."""

import re
from pathlib import Path

from django.test import SimpleTestCase

import ithibati

TEMPLATES = Path(ithibati.__file__).parent / "templates" / "ithibati"
# The pages only; the mails in email/ use no stylesheet.
PAGES = sorted(path for path in TEMPLATES.glob("*.html"))


class TemplateClassesTest(SimpleTestCase):
    def test_every_class_comes_from_ithibati_css(self):
        css = (TEMPLATES.parents[1] / "static" / "ithibati" / "ithibati.css").read_text()
        defined = set(re.findall(r"\.(ithibati[\w-]*)", css))

        for page in PAGES:
            with self.subTest(page=page.name):
                used = set()
                for value in re.findall(r'class="([^"{]*)"', page.read_text()):
                    used.update(value.split())
                self.assertEqual(used - defined, set())
