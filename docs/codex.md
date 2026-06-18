# Codex Setup

This fork supports Codex by using Codex's `config.toml` MCP configuration instead of Claude's `.mcp.json`.

## 1. Install Python dependencies

From this repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 2. Start the listener in UEFN

In UEFN, run `uefn_listener.py` from **Tools > Execute Python Script**.

If your UEFN build does not expose that menu item, use the auto-start path below and reopen the project.

The listener binds to `127.0.0.1` only and auto-selects a port in the `8765-8770` range. The status window shows the active port and whether the MCP server heartbeat is connected.

For auto-start, copy both files into your project's `Content\Python\` folder:

```powershell
Copy-Item .\uefn_listener.py D:\Code\UEFN\asabeko_dev_testing_mazgen\Content\Python\uefn_listener.py
Copy-Item .\init_unreal.py D:\Code\UEFN\asabeko_dev_testing_mazgen\Content\Python\init_unreal.py
```

## 3. Configure Codex

Use `.codex/config.toml.example` as the template.

For this host, the expected checkout path is:

```text
D:\Code\tools\uefn-mcp-server
```

After editing `config.toml`, restart Codex and verify with `codex mcp get uefn` or `/mcp`.

## Safety Defaults

The listener only accepts localhost HTTP requests. The Codex sample config prompts before high-risk tools such as `execute_python`, actor deletion, asset deletion, asset rename, asset duplication, asset save, and level save.

For discovery-only sessions, set:

```toml
[mcp_servers.uefn.env]
UEFN_MCP_READ_ONLY = "1"
```

Read-only mode blocks project-mutating commands before the MCP server sends anything to UEFN. It still allows inspection tools such as `ping`, `get_listener_status`, `get_all_actors`, `list_assets`, `get_project_info`, log reads, selection reads, and viewport reads.

## Smoke Tests

Without UEFN:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

With UEFN:

1. Open the project in UEFN.
2. Start `uefn_listener.py`.
3. Run:

```powershell
curl http://127.0.0.1:8765/
```

If the listener chose a different port, use the port shown in the status window.
