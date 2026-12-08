"""Tests for approval-guard and report-guard."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-approval."))
results = []


def run(hook, payload):
    done = subprocess.run([sys.executable, "-B", os.path.join(HERE, hook)], input=json.dumps(payload),
                          capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": root})
    return bool(done.stdout.strip())


def check(name, got, want):
    results.append(got == want)
    print("ok  " if got == want else "FAIL", name)


def edit(path, *said, tool="Edit", command=None):
    transcript = os.path.join(root, "t.jsonl")
    with open(transcript, "w", encoding="utf-8") as handle:
        for text in said:
            handle.write(json.dumps({"type": "user", "message": {"content": text}}) + "\n")
    tool_input = {"command": command} if command else {"file_path": os.path.join(root, path)}
    return run("approval-guard", {"tool_name": "Bash" if command else tool, "tool_input": tool_input,
                                  "cwd": root, "transcript_path": transcript})


check("source before approval is blocked", edit("src/a.py", "add a thing"), True)
check("ok is not approval", edit("src/a.py", "ok"), True)
check("a sentence holding the word is not approval", edit("src/a.py", "chưa duyệt đâu"), True)
check("duyệt alone approves", edit("src/a.py", "add", "duyệt"), False)
check("a commit closes the approval", edit("src/a.py", "duyệt", "commit"), True)
check("a nested src is source", edit("packages/x/src/a.ts", "add"), True)
check("a test file passes", edit("src/a.test.ts", "add"), False)
check("a plan note passes", edit("docs/plans/a.md", "add"), False)
check("a redirect into source is blocked", edit("", "add", command="echo x > src/a.py"), True)
check("sed -i on source is blocked", edit("", "add", command="sed -i '' s/a/b/ src/a.py"), True)
check("reading source passes", edit("", "add", command="cat src/a.py > /tmp/copy"), False)
os.makedirs(os.path.join(root, ".claude"))
with open(os.path.join(root, ".claude", "provenflow.json"), "w", encoding="utf-8") as handle:
    json.dump({"source": ["server/*"]}, handle)
check("the project file names its source", edit("server/a.go", "add"), True)
check("the project file replaces the defaults", edit("src/a.py", "add"), False)


def report(message, active=False):
    return run("report-guard", {"last_assistant_message": message, "stop_hook_active": active})


check("a commit request without evidence is sent back", report("Xong rồi.\nGõ `commit` để commit."), True)
check("with both parts it passes", report("**Đã kiểm**\n- x\n**Chưa kiểm**\n- y\nGõ `commit` để commit."), False)
check("a message asking nothing passes", report("Mình đang đọc mã."), False)
check("it never loops", report("Gõ `commit` để commit.", active=True), False)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
