# Copyright 2026 The RPent Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0

from __future__ import annotations

import ast
import json
import socket
from pathlib import Path
from types import SimpleNamespace

from rpent.episode.mcp_hook import record_episode_via_mcp

REPO = Path(__file__).resolve().parents[4]


def test_disconnected_mcp_write_is_queued_without_raising(
    tmp_path, monkeypatch
) -> None:
    root = tmp_path / "memory" / "libero"
    store = SimpleNamespace(root=root)
    run = tmp_path / "run"
    run.mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    monkeypatch.setenv("MEMORY_MCP_URL", f"http://127.0.0.1:{port}/mcp")
    monkeypatch.setenv("MEMORY_MCP_TOKEN", "admin-secret")

    result = record_episode_via_mcp(
        store,
        run_state_dir=run,
        cell_tag="mock_cell",
        robot="libero",
        task_desc={"suite": "libero_mock", "task_id": 0},
        finish_result={"status": "success"},
        stats={"tool_calls": 1},
        elapsed_s=0.1,
        memory_version="e2e",
        timeout_s=0.1,
    )

    assert result["error"] == "mcp_unavailable"
    path = Path(result["outbox_path"])
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert path.parent == root / "_internal" / "outbox"
    assert payload["tool"] == "record_episode"
    assert payload["memory_version"] == "e2e"
    assert payload["arguments"]["run_state_dir"] == str(run.resolve())


def test_memory_client_does_not_import_kernel() -> None:
    for path in (REPO / "rpent" / "episode").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(
                    not alias.name.startswith("memory_kernel") for alias in node.names
                )
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("memory_kernel")
