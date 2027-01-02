"""The files the runner (`run-agent.py`) loads or starts from its own folder, for each probe
that copies the runner elsewhere. A test holds the list to what the runner imports.
"""

from __future__ import annotations

MODULES = (
    "_carried_rules.py",
    "_checks_sandbox.py",
    "_code_hosts.py",
    "_held_process.py",
    "_process_gate.py",
    "_sandbox_processes.py",
    "_shared_folders.py",
    "_sign_in.py",
    "_sign_in_links.py",
    "_sign_in_transcripts.py",
    "_sign_in_working.py",
    "_temp_link.py",
    "_working_run.py",
    "_working_settings.py",
)
