"""Select an isolated runtime before pytest imports any application module."""

import os
import tempfile


os.environ["SMART_WARDROBE_DATA_DIR"] = tempfile.mkdtemp(prefix="smart-wardrobe-pytest-")
os.environ["SMART_WARDROBE_AI_MODE"] = "development"
os.environ["SMART_WARDROBE_ALLOW_DEV_IDENTITY"] = "true"

# app.main normally reads the developer's private backend/.env at import time.
# That defeated this file's isolated-runtime contract: unrelated active feature
# selectors leaked into legacy fixtures, and output-path selectors could target
# private historical evidence. Test fixtures select their own feature profiles.
# Explicit environment-parser tests may still supply a temporary file path.
from app.infrastructure import environment

_load_explicit_environment = environment.load_local_environment


def isolated_environment(path=None):
    if path is not None:
        _load_explicit_environment(path)


environment.load_local_environment = isolated_environment
