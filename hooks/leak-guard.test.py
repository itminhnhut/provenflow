#!/usr/bin/env python3
"""Tests for leak-guard."""
import json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "leak-guard")
FILTER = os.path.join(HERE, "_secrets.py")
SESSION = "a5ab4f8a-500d-43ea-be71-1b0368a047b8"
HOST = "signal.example-backend.test"
TOKEN = "fake-bearer-0123456789"
ENV = f"VITE_API_AUTH_URL=https://{HOST}/auth\nVITE_API_BEARER_TOKEN={TOKEN}\nVITE_TOKEN_SOURCE=remote\n"
OTHER_UUID = "0f1e2d3c-4b5a-6978-8a9b-0c1d2e3f4a5b"

# (name, delta, whether the screen must change, a substring that must be gone or None)
DISPLAY = [
    ("địa chỉ wss bị che", "adapter wss://edge.internal.test/ws?x=1 up\n", True, "wss://"),
    ("host backend trong URL https bị che", f"POST https://{HOST}/auth 200\n", True, HOST),
    ("host backend đứng một mình bị che", f"host là {HOST}\n", True, HOST),
    ("token trong .env bị che", f"Bearer {TOKEN}\n", True, TOKEN),
    ("userId dạng log bị che", "[SDK] joined userId=u_8812ab\n", True, "u_8812ab"),
    ("userId dạng JSON bị che", '{"userId":"u_8812ab"}\n', True, "u_8812ab"),
    ("connection id bị che", "[Connection][c-77aa] open\n", True, "c-77aa"),
    ("uuid lạ bị che", f"circuit {OTHER_UUID}\n", True, OTHER_UUID),
    ("dòng ice-pwd bị che", "a=ice-pwd:asd88fgpdd777uzjYhagZg\n", True, "asd88fgpdd777uzjYhagZg"),
    ("địa chỉ 0x cắt ngắn bị che", "wallet 0x1a2b3c4d5e6f\n", True, "0x1a2b3c4d5e6f"),
    ("địa chỉ IPv4 bị che", "connect 203.0.113.7:443 ok\n", True, "203.0.113.7"),
    ("địa chỉ IPv6 rút gọn bị che", "peer 2001:db8::1 up\n", True, "2001:db8::1"),
    ("địa chỉ IPv6 đủ 8 nhóm bị che", "peer 2001:db8:0:0:8:800:200c:417a up\n", True, "200c:417a"),
    # Session e345ed12: a network-entry log printed a token, a secret hash and a TURN credential as JSON values.
    ("token dạng JSON bị che", '{"token":"tk_9f8e7d6c5b4a"}\n', True, "tk_9f8e7d6c5b4a"),
    ("accessToken dạng JSON bị che", '{"accessToken": "eyJhbGciOi.x.y"}\n', True, "eyJhbGciOi"),
    ("secretHash dạng JSON bị che", '{"secretHash":"a1b2c3d4e5f6"}\n', True, "a1b2c3d4e5f6"),
    ("turnCredential dạng JSON bị che", '{"turnCredential":"cr3d-77aa-xx"}\n', True, "cr3d-77aa-xx"),
    ("token dạng log bị che", "joined token=tk_9f8e7d6c5b4a ok\n", True, "tk_9f8e7d6c5b4a"),
    ("kiểu token trong code để nguyên", "token: string; secretHash?: string\n", False, None),
    ("lời luật token=… để nguyên", "Không in `token=…` ra chat\n", False, None),

    # Audit 2026-12-09: common key shapes outside a .env file.
    ("API_TOKEN=… viết hoa bị che", "API_TOKEN=Zx81kq0Pz9aa\n", True, "Zx81kq0Pz9aa"),
    ("password=… bị che", "db password=hunter2hunter\n", True, "hunter2hunter"),
    ("GitHub token bị che", "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8" + "\n", True, "ghp_"),
    ("key sk- bị che", "sk-ant-api03-" + "x" * 40 + "\n", True, "sk-ant-api03"),
    ("AWS key id bị che", "AKIA" + "ABCDEFGHIJKLMNOP" + "\n", True, "AKIAABCDEFGHIJKLMNOP"),
    ("private key bị che", "-----BEGIN OPENSSH PRIVATE KEY-----\nb3Blbn\n", True, "PRIVATE KEY"),
    ("max_tokens=4096 để nguyên", "max_tokens=4096000\n", False, None),
    ("link tài liệu để nguyên", "Nguồn: https://code.claude.com/docs/en/hooks.md\n", False, None),
    ("uuid của chính phiên để nguyên", f"log ở /tmp/{SESSION}/scratchpad/a.log\n", False, None),
    ("kiểu userId trong code để nguyên", "userId: string\n", False, None),
    ("lời luật userId=… để nguyên", "Lọc `userId=…` trước khi in\n", False, None),
    ("hash commit để nguyên", "commit fe891a47\n", False, None),
    ("phiên bản trình duyệt bốn số để nguyên", "Chrome 141.0.7390.54\n", False, None),
    ("phiên bản ba số để nguyên", "Claude Code 2.1.280\n", False, None),
    ("giờ để nguyên", "lúc 10:30:45\n", False, None),
    ("tên C++ và CSS có :: để nguyên", "std::vector và a::before\n", False, None),
    ("chữ thường để nguyên", "Đã kiểm: 219/219 test qua\n", False, None),
]


def run(root, payload):
    proc = subprocess.run([HOOK], input=payload if isinstance(payload, str) else json.dumps(payload),
                          capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": root})
    return (json.loads(proc.stdout) if proc.stdout.strip() else None), proc.returncode


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": {detail}"))
    return 0 if ok else 1


def main():
    failures = 0
    with tempfile.TemporaryDirectory() as root:
        os.makedirs(os.path.join(root, "examples", "demo"))
        open(os.path.join(root, "examples", "demo", ".env"), "w").write(ENV)

        for name, delta, changes, gone in DISPLAY:
            out, code = run(root, {"hook_event_name": "MessageDisplay", "session_id": SESSION, "delta": delta})
            shown = out["hookSpecificOutput"]["displayContent"] if out else delta
            ok = code == 0 and (shown != delta) == changes and (gone is None or gone not in shown)
            failures += check(f"MessageDisplay: {name}", ok, f"shown={shown!r}")

        batch = {"hook_event_name": "PostToolBatch", "session_id": SESSION, "tool_calls": [
            {"tool_name": "Bash", "tool_input": {"command": "grep x log"}, "tool_response": f"url https://{HOST}/a"}]}
        out, code = run(root, batch)
        context = (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        failures += check("PostToolBatch: output có host → nhắc, không lặp lại giá trị",
                          code == 0 and ".env value" in context and HOST not in context, repr(context))

        blocks = {**batch, "tool_calls": [{"tool_name": "Read", "tool_input": {},
                                           "tool_response": [{"type": "text", "text": "userId=u_8812ab"}]}]}
        out, code = run(root, blocks)
        context = (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        failures += check("PostToolBatch: output dạng content block vẫn được quét",
                          "userId" in context and "u_8812ab" not in context, repr(context))

        out, code = run(root, {**batch, "tool_calls": [{"tool_name": "Bash", "tool_response": "219 passed"}]})
        failures += check("PostToolBatch: output sạch → im lặng", code == 0 and out is None, repr(out))

        stop = {"hook_event_name": "Stop", "session_id": SESSION, "stop_hook_active": False,
                "last_assistant_message": "Adapter ở wss://edge.internal.test/ws"}
        out, code = run(root, stop)
        failures += check("Stop: tin nhắn có wss → chặn một lần, lý do không lặp lại địa chỉ",
                          code == 0 and out and out.get("decision") == "block" and "edge.internal" not in out["reason"],
                          repr(out))
        out, code = run(root, {**stop, "stop_hook_active": True})
        failures += check("Stop: đang tiếp tục vì hook → không chặn lần nữa", out is None, repr(out))
        out, code = run(root, {**stop, "last_assistant_message": "Đã kiểm: unit 6352/6352"})
        failures += check("Stop: tin nhắn sạch → im lặng", out is None, repr(out))

        out, code = run(root, "not json")
        failures += check("stdin không phải JSON → exit 0, không in gì", code == 0 and out is None, repr(out))
        out, code = run(root, {"hook_event_name": "MessageDisplay", "delta": 42})
        failures += check("delta không phải chuỗi → im lặng", code == 0 and out is None, repr(out))

        proc = subprocess.run([FILTER], input=f"a https://{HOST}/x b userId=u_8812ab\n", capture_output=True,
                              text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": root})
        failures += check("_secrets.py dùng làm bộ lọc qua pipe",
                          proc.returncode == 0 and HOST not in proc.stdout and "u_8812ab" not in proc.stdout
                          and proc.stdout.startswith("a "), repr(proc.stdout))

        # Audit 2026-12-09: a 300 KB tool output of blank-ish lines took 69 s (quadratic `^\s*` under re.M).
        hostile = {**batch, "tool_calls": [{"tool_name": "Bash", "tool_response": " \n" * 150_000 + "x"}]}
        started = time.monotonic()
        out, code = run(root, hostile)
        failures += check("PostToolBatch: 300 KB of blank lines in under 3 s", time.monotonic() - started < 3,
                          f"{time.monotonic() - started:.1f}s")
        context = (run(root, batch)[0] or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        home = os.path.expanduser("~")
        failures += check("the filter path is shown under ~, not the user's home folder",
                          home not in context or not HERE.startswith(home), repr(context))

    total = len(DISPLAY) + 11
    if total < 25:  # an emptied case list must not read as green
        print(f"FAIL only {total} cases, expected at least 25")
        failures += 1
    print(f"\n{total - failures}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
