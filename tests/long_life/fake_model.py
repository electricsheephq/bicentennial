"""A loopback chat-completions server that plays back scripted tool calls to a real Hermes."""

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

USAGE = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}


@contextmanager
def fake_model(script):
    """script(user_text) -> [(world tool, args), ...]. Yields (base_url, requests)."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.reply(b'{"object":"list","data":[{"id":"fake-model","object":"model"}]}', "application/json")

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if "messages" not in body:  # Hermes asks an unknown server for its model's details
                return self.send_error(404)
            requests.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
            message = answer(body, script)
            finish = "tool_calls" if message.get("tool_calls") else "stop"
            base = {"id": "fake", "created": 0, "model": "fake-model", "usage": USAGE}
            if not body.get("stream"):
                data = {**base, "object": "chat.completion",
                        "choices": [{"index": 0, "message": message, "finish_reason": finish}]}
                return self.reply(json.dumps(data).encode(), "application/json")
            chunks = [{**base, "object": "chat.completion.chunk",
                       "choices": [{"index": 0, "delta": delta, "finish_reason": end}]}
                      for delta, end in ((message, None), ({}, finish))]
            self.reply(b"".join(b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks) + b"data: [DONE]\n\n",
                       "text/event-stream")

        def reply(self, data, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1", requests
    finally:
        server.shutdown()
        server.server_close()


def answer(body, script):
    """The next scripted call after the results already in the chat; plain text for helper calls and at the end."""
    names = {tool["function"]["name"] for tool in body.get("tools") or ()}
    text = json.dumps([m["content"] for m in body["messages"] if m["role"] == "user"], ensure_ascii=False)
    done = sum(m["role"] == "tool" for m in body["messages"])
    calls = script(text) if "tool_call" in names else []
    if done >= len(calls):
        return {"role": "assistant", "content": "Done."}
    name, args = calls[done]
    if name.startswith("direct:"):  # a tool of Hermes itself, called by its own name
        return {"role": "assistant", "content": None, "tool_calls": [
            {"index": 0, "id": f"call-{done}", "type": "function",
             "function": {"name": name.removeprefix("direct:"), "arguments": json.dumps(args)}}]}
    # Hermes hides MCP tools behind its own tool_call by default, so the script goes through it as a model must.
    arguments = json.dumps({"calls": [{"name": name.removeprefix("bridge:") if name.startswith("bridge:")
                                       else f"mcp__world__{name}", "arguments": args}]})
    return {"role": "assistant", "content": None, "tool_calls": [
        {"index": 0, "id": f"call-{done}", "type": "function",
         "function": {"name": "tool_call", "arguments": arguments}}]}
