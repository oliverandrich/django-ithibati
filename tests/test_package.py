"""What an installed package holds: stylesheet, scripts and a current, complete German catalogue.

tox installs the wheel, so these tests fail there when the build leaves a file out.
"""

import contextlib
import gettext
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings
from django.utils import translation

import ithibati

PACKAGE = Path(ithibati.__file__).parent
CATALOGUE = PACKAGE / "locale" / "de" / "LC_MESSAGES" / "django.po"


def texts(compiled: Path) -> dict:
    with compiled.open("rb") as file:
        return gettext.GNUTranslations(file)._catalog  # ty: ignore[missing-attribute]


class PackageTest(SimpleTestCase):
    def test_the_package_serves_its_stylesheet_and_scripts(self):
        for name in ("codes.mjs", "ithibati.css", "ithibati.mjs", "passkeys.mjs"):
            with self.subTest(name=name):
                found = finders.find(f"ithibati/{name}")
                self.assertEqual(found, str(PACKAGE / "static" / "ithibati" / name))

    def test_pages_speak_german(self):
        with translation.override("de"):
            self.assertEqual(translation.gettext("Sign in"), "Anmelden")


class CatalogueTest(SimpleTestCase):
    def test_the_compiled_catalogue_matches_its_source(self):
        with tempfile.TemporaryDirectory() as scratch:
            compiled = Path(scratch) / "django.mo"
            subprocess.run(["msgfmt", "-o", compiled, CATALOGUE], check=True)
            self.assertEqual(
                texts(CATALOGUE.with_suffix(".mo")), texts(compiled), "run `mise run messages`"
            )

    def test_every_text_of_the_code_is_translated(self):
        # makemessages runs in a copy, since it rewrites the catalogue's header every time.
        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch) / "ithibati"
            shutil.copytree(PACKAGE, copy, ignore=shutil.ignore_patterns("__pycache__"))
            with contextlib.chdir(copy):
                call_command("makemessages", locale=["de"], no_obsolete=True, verbosity=0)

            # msgcmp counts a missing text, an empty translation and a fuzzy one as failures.
            result = subprocess.run(
                ["msgcmp", CATALOGUE, copy / CATALOGUE.relative_to(PACKAGE)],
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, f"run `mise run messages`:\n{result.stderr}")


class HashedNamesTest(SimpleTestCase):
    def test_every_module_imports_the_hashed_name_of_its_dependency(self):
        # A word "import" in a comment starts Django's match early, and the statement after it
        # keeps its plain name, which collectstatic does not serve.
        with tempfile.TemporaryDirectory() as root:
            storages = {"staticfiles": {"BACKEND": "tests.hashed_storage.ModuleStorage"}}
            with override_settings(STATIC_ROOT=root, STORAGES=storages):
                call_command("collectstatic", interactive=False, verbosity=0)

            hashed = re.compile(r"^[a-z_]+\.[0-9a-f]{12}\.mjs$")
            modules = [m for m in Path(root, "ithibati").iterdir() if hashed.match(m.name)]

            self.assertTrue(modules)
            for module in modules:
                for name in re.findall(r'from "(\./[^"]+)"', module.read_text()):
                    with self.subTest(module=module.name, name=name):
                        self.assertRegex(name, r"\.[0-9a-f]{12}\.mjs$")
