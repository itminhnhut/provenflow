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
# Audit 2026-12-09: each of these changed source before approval.
os.makedirs(os.path.join(root, "src"), exist_ok=True)
open(os.path.join(root, "src", "a.py"), "w").close()
for name, command in (
        ("a cd into source, then a redirect", "cd src && echo x > a.py"),
        ("removing the source folder", "rm -rf src"),
        ("removing the source folder with a slash", "rm -rf ./src/"),
        ("copying into the source folder", "cp /tmp/evil.py src"),
        ("cp -t into the source folder", "cp -t src /tmp/a.py"),
        ("mv into the source folder", "mv /tmp/a.py src/"),
        ("a quoted target", "echo x > 'src/a.py'"),
        ("a subshell", "(echo x > src/a.py)"),
        ("bash -c", "bash -c 'echo x > src/a.py'"),
        ("a heredoc with a dashed delimiter and a stray quote",
         "cat > src/a.py <<'MY-EOF'\nit's here\nMY-EOF"),
        ("tee -a", "echo x | tee -a src/a.py"),
        ("install", "install -m 644 /tmp/a.py src/a.py"),
        ("dd of=", "dd if=/tmp/a.py of=src/a.py"),
        ("touch a new source file", "touch src/b.py"),
        ("git checkout over source", "git checkout HEAD~1 -- src/a.py"),
        ("a 1 MB word before the write", "echo " + "a" * 1_000_000 + " > src/a.py")):
    check(name + " is blocked", edit("", "add", command=command), True)
if sys.platform in ("darwin", "win32"):
    check("an upper-case path on a case-insensitive disk is blocked", edit("SRC/a.py", "add", tool="Write"), True)
check("a cd out of source, then a redirect passes", edit("", "add", command="cd src && cd .. && echo x > b.txt"), False)
check("copying out of the source folder passes", edit("", "add", command="cp -r src /tmp/backup"), False)
check("a heredoc body naming source passes", edit("", "add", command="cat > /tmp/n.md <<'EOF'\necho x > src/a.py\nEOF"),
      False)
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
