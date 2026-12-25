"""One user turn in one fresh Hermes chat, in this process. Run as a file by Hermes's own Python.

In Hermes 1.0 both `hermes acp` and `hermes -z` hand the turn to a gateway process that outlives them. This drives the
same agent loop through Hermes's session manager instead, as the kit's worker does, so nothing is left running.
Reads {"text", "cwd", "tool_prefix", "off"} on stdin and writes one JSON line on stdout.
"""

import json
import sys

COUNTS = ("turn_exit_reason", "api_calls", "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "total_tokens")


def main():
    job = json.load(sys.stdin)
    sys.stdout = sys.stderr  # Hermes chatter stays off the result channel
    from acp_adapter.entry import _load_env, _setup_logging
    _setup_logging()
    _load_env()
    from agent.ssl_verify import install_truststore
    install_truststore()
    from acp_adapter.session import SessionManager
    from gateway.session_context import clear_session_vars, set_session_vars
    from tools import toolsets
    from tools.registry import registry

    manager = SessionManager()
    state = manager.create_session(job["cwd"])
    offered = set(state.agent.valid_tool_names)
    banned = {name for toolset in job["off"] for name in toolsets.resolve_toolset(toolset)}
    out = {"tools": sorted(offered), "not_off": sorted(offered & banned),
           "engine": getattr(getattr(state.agent, "context_compressor", None), "name", None),
           "world_tools": sum(name.startswith(job["tool_prefix"]) for name in registry.get_all_tool_names())}
    tokens = set_session_vars(session_key=state.session_id, session_id=state.session_id, cwd=state.cwd, cron_session="")
    try:
        result = state.agent.run_conversation(user_message=job["text"], conversation_history=[],
                                              task_id=state.session_id, persist_user_message=job["text"])
        out.update({key: result.get(key) for key in COUNTS}, final=result.get("final_response") or "",
                   completed=result.get("completed") is not False and not result.get("failed"),
                   error=str(result["error"])[:300] if result.get("error") else None)
    except Exception as error:  # recorded, never hidden
        out.update(final="", completed=False, error=f"{type(error).__name__}: {error}"[:300])
    finally:
        clear_session_vars(tokens)
        manager.end_all_sessions()
    sys.__stdout__.write(json.dumps(out) + "\n")
    sys.__stdout__.flush()


if __name__ == "__main__":
    main()
