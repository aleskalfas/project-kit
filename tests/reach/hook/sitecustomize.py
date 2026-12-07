"""Loads the reach recorder into every Python process of a traced run (ADR-114 point 2).

The traced run puts this folder on `PYTHONPATH`, and Python imports `sitecustomize` as
it starts. The recorder records nothing outside a traced run (`pkit_reach.py`).
"""

import pkit_reach  # noqa: F401  # imported for its effect: it starts recording
