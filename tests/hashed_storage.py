"""A manifest storage that hashes the names *.mjs modules import, as a project may configure."""

from django.contrib.staticfiles.storage import ManifestStaticFilesStorage


class ModuleStorage(ManifestStaticFilesStorage):
    def __init__(self, *args, **kwargs):
        # Django rewrites imports in *.js only; the package's modules are *.mjs.
        _extension, imports = self._js_module_import_aggregation_patterns  # ty: ignore[missing-attribute]
        self.patterns = (*self.patterns, ("*.mjs", imports))
        super().__init__(*args, **kwargs)
