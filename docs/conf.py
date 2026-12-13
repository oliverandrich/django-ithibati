"""Sphinx configuration for the django-ithibati documentation."""

import django
from django.conf import settings

# autodoc imports the package, whose modules need configured settings and loaded apps.
settings.configure(
    INSTALLED_APPS=[
        "django.contrib.admin",
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "django.contrib.messages",
        "django.contrib.sessions",
        "ithibati",
    ],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ITHIBATI={"ORIGIN": "https://example.com"},
)
django.setup()

project = "django-ithibati"
copyright = "2026, Oliver Andrich"  # noqa: A001
author = "Oliver Andrich"

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx_copybutton",
]

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

# The docstrings mark code with single backticks, as Markdown does.
default_role = "code"

autodoc_member_order = "bysource"
autodoc_typehints = "description"

html_theme = "furo"
html_title = "django-ithibati"
html_theme_options = {
    "source_repository": "https://github.com/oliverandrich/django-ithibati",
    "source_branch": "main",
    "source_directory": "docs/",
}

myst_enable_extensions = ["colon_fence", "deflist"]
myst_heading_anchors = 3

source_suffix = {".md": "markdown"}
