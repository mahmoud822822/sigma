#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parent if SCRIPT_DIR.name == "scripts" else HOME / "sigma"
ENV_FILE = HOME / ".config" / "sigma-agent" / "env"
LOG_FILE = HOME / "sigma_agent.log"
DEFAULT_FILES = [
    "sigma_cards_v2.py",
    "scripts/sigma_fetch_real.py",
    "sigma_assistant.js",
    ".github/workflows/sigma-auto-update.yml",
]
ALLOWED_SUFFIXES = {".py", ".js", ".html", ".css", ".md", ".yml", ".yaml", ".txt"}
DENY_WORDS = ("secret", "token", ".env", "password", "credential", "api_key")

def log(message=""):
    text = str(message)
    print(text)
    try:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except Exception:
        pass

def run_git(args):
    return subprocess.run(["git"] + args, cwd=str(REPO), text=True, capture_output=True)

def load_env():
    if not ENV_FILE.exists():
        return
    for raw in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

def call_gemini(prompt, model):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        log("GEMINI_KEY_MISSING")
        sys.exit(2)
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": (
            "أنت وكيل تطوير مشروع سيجما. تعديلات صغيرة وآمنة فقط. "
            "ممنوع البيانات الوهمية، ممنوع لمس الأسرار، ممنوع تعديل ملفات البيانات المولدة. "
            "Python stdlib فقط ما لم يطلب المستخدم غير ذلك. ارجع JSON فقط."
        )}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
            "maxOutputTokens": 16384,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        log("GEMINI_HTTP_ERROR " + str(e.code) + " " + e.read().decode("utf-8", errors="ignore")[:1500])
        sys.exit(3)
    except Exception as e:
        log("GEMINI_ERROR " + repr(e))
        sys.exit(3)
    parts = []
    for candidate in data.get("candidates") or []:
        for part in ((candidate.get("content") or {}).get("parts") or []):
            if part.get("text"):
                parts.append(part["text"])
    text = "\n".join(parts).strip()
    try:
        return json.loads(text)
    except Exception:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        log("GEMINI_BAD_JSON")
        log(text[:2000])
        sys.exit(4)

def dirty_paths():
    paths = []
    for line in run_git(["status", "--porcelain"]).stdout.splitlines():
        if len(line) > 3:
            path = line[3:].strip()
            if " -> " in path:
                path = path.split(" -> ", 1)[1]
            paths.append(path.strip('"'))
    return paths

def collect_context(files):
    chunks = [
        "REPO_FILES:\n" + "\n".join(run_git(["ls-files"]).stdout.splitlines()[:400]),
        "GIT_STATUS:\n" + run_git(["status", "--short"]).stdout,
        "GIT_DIFF_STAT:\n" + run_git(["diff", "--stat"]).stdout,
    ]
    for rel in files:
        text = (REPO / rel).read_text(encoding="utf-8", errors="ignore")
        if len(text) > 140000:
            text = text[:140000] + "\n[TRUNCATED]"
        chunks.append("FILE: " + rel + "\n" + text)
    return "\n\n".join(chunks)

def build_prompt(task, files, context):
    schema = ('{"summary":"ملخص قصير","edits":[{"path":"relative/path.py",'
              '"old":"نص قديم منسوخ حرفيا","new":"النص الجديد","reason":"سبب التعديل"}],"questions":[]}')
    return (
        "المهمة:\n" + task + "\n\n"
        "الملفات المسموح تعديلها فقط:\n" + "\n".join(files) + "\n\n"
        "قواعد الرد:\n"
        "- ارجع JSON فقط بهذا الشكل: " + schema + "\n"
        "- كل old منسوخ حرفيا من الملف ويظهر مرة واحدة فقط، وأقل من 80 سطر.\n"
        "- لو مراجعة فقط أو مش متأكد، خلي edits فاضية واكتب النتيجة في summary.\n"
        "- ممنوع تعديل data أو sigma_cards.html أو الأسرار أو ملفات مولدة.\n"
        "- ممنوع اختراع بيانات أو مباريات أو نتائج.\n\n"
        "سياق المشروع:\n" + context
    )

def validate_edits(edits, allowed_files):
    if not isinstance(edits, list):
        return ["edits is not a list"]
    errors = []
    for i, edit in enumerate(edits, 1):
        if not isinstance(edit, dict):
            errors.append(str(i) + ": edit is not object")
            continue
        rel = str(edit.get("path") or "")
        old, new = edit.get("old"), edit.get("new")
        if rel not in allowed_files:
            errors.append(str(i) + ": path not allowed " + rel)
            continue
        if any(word in rel.lower() for word in DENY_WORDS):
            errors.append(str(i) + ": denied path " + rel)
            continue
        path = (REPO / rel).resolve()
        if not path.is_relative_to(REPO.resolve()):
            errors.append(str(i) + ": outside repo " + rel)
            continue
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            errors.append(str(i) + ": suffix not allowed " + rel)
            continue
        if rel.startswith("data/") or rel == "sigma_cards.html":
            errors.append(str(i) + ": generated/data path " + rel)
            continue
        if not isinstance(old, str) or not isinstance(new, str) or not old:
            errors.append(str(i) + ": old/new missing")
            continue
        count = path.read_text(encoding="utf-8", errors="ignore").count(old)
        if count != 1:
            errors.append(str(i) + ": old count=" + str(count) + " in " + rel)
    return errors

def apply_edits(edits, allowed_files, dry_run):
    if not edits:
        log("NO_EDITS_PROPOSED")
        return []
    errors = validate_edits(edits, allowed_files)
    if errors:
        log("EDIT_VALIDATION_FAILED")
        for error in errors:
            log("- " + error)
        return []
    log("PROPOSED_EDITS " + str(len(edits)))
    for edit in edits:
        log("- " + str(edit.get("path")) + ": " + str(edit.get("reason") or ""))
    if dry_run:
        log("DRY_RUN_NO_APPLY")
        return []
    if input("APPLY? اكتب yes للتنفيذ: ").strip().lower() != "yes":
        log("APPLY_CANCELLED")
        return []
    backup_dir = HOME / "sigma_agent_backups" / time.strftime("%Y%m%d-%H%M%S")
    backup_dir.mkdir(parents=True, exist_ok=True)
    edited = []
    for edit in edits:
        rel = str(edit["path"])
        path = REPO / rel
        backup = backup_dir / rel
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        path.write_text(path.read_text(encoding="utf-8").replace(edit["old"], edit["new"], 1), encoding="utf-8")
        if rel not in edited:
            edited.append(rel)
    log("APPLIED " + ", ".join(edited))
    log("BACKUP " + str(backup_dir))
    return edited

def check_edited(edited):
    ok = True
    output = []
    for rel in edited:
        if rel.endswith(".py"):
            result = subprocess.run([sys.executable, "-m", "py_compile", rel],
                                    cwd=str(REPO), text=True, capture_output=True)
            if result.returncode == 0:
                log("COMPILE_OK " + rel)
            else:
                ok = False
                log("COMPILE_FAIL " + rel)
                log(result.stdout + result.stderr)
                output.append(rel + "\n" + result.stdout + result.stderr)
    if edited:
        log(run_git(["diff", "--stat", "--"] + edited).stdout)
        log(run_git(["diff", "--"] + edited).stdout[:12000])
    return ok, "\n".join(output)

def commit_and_push(edited, summary):
    if not edited:
        return
    if input("COMMIT? اكتب yes لعمل commit للتعديلات دي فقط: ").strip().lower() != "yes":
        log("COMMIT_CANCELLED")
        return
    add = run_git(["add", "--"] + edited)
    if add.returncode != 0:
        log(add.stdout + add.stderr)
        return
    message = input("رسالة commit أو Enter للافتراضية: ").strip()
    if not message:
        message = "سيجما وكيل: " + (summary or "تعديل آمن")[:70]
    commit = run_git(["commit", "-m", message])
    log(commit.stdout + commit.stderr)
    if commit.returncode != 0:
        return
    if input("PUSH? اكتب yes للرفع إلى GitHub: ").strip().lower() != "yes":
        log("PUSH_CANCELLED_COMMIT_LOCAL_ONLY")
        return
    other_dirty = [p for p in dirty_paths() if p not in edited]
    redo_backup = None
    if other_dirty == ["redo_all.py"]:
        redo_backup = HOME / "sigma_redo_all_backup.py"
        shutil.copy2(REPO / "redo_all.py", redo_backup)
        run_git(["checkout", "--", "redo_all.py"])
        log("REDO_BACKED_UP")
    elif other_dirty:
        log("PUSH_STOP_OTHER_DIRTY " + ", ".join(other_dirty))
        return
    fetch = run_git(["fetch", "origin"])
    log(fetch.stdout + fetch.stderr)
    rebase = run_git(["rebase", "origin/main"])
    log(rebase.stdout + rebase.stderr)
    if rebase.returncode != 0:
        log("REBASE_CONFLICT")
        log(run_git(["diff", "--name-only", "--diff-filter=U"]).stdout)
        return
    push = run_git(["push"])
    log(push.stdout + push.stderr)
    if push.returncode == 0:
        log("PUSH_DONE")
    if redo_backup and redo_backup.exists():
        shutil.copy2(redo_backup, REPO / "redo_all.py")
        log("REDO_RESTORED")

def main():
    parser = argparse.ArgumentParser(description="Sigma Gemini agent")
    parser.add_argument("task", nargs="*")
    parser.add_argument("--files", nargs="*", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--model", default=None)
    args = parser.parse_args()
    load_env()
    if not (REPO / ".git").exists():
        log("SIGMA_REPO_NOT_FOUND " + str(REPO))
        return 2
    task = " ".join(args.task).strip() or input("اكتب المهمة: ").strip()
    files = args.files or [f for f in DEFAULT_FILES if (REPO / f).exists()]
    files = [f for f in files if (REPO / f).exists()]
    if not files:
        log("NO_CONTEXT_FILES")
        return 2
    model = args.model or os.environ.get("SIGMA_AGENT_MODEL") or "gemini-3.5-flash-lite"
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    log("SIGMA_AGENT_START model=" + model + " key_len=" + str(len(key)))
    log("FILES " + ", ".join(files))
    log(run_git(["status", "-sb"]).stdout)
    result = call_gemini(build_prompt(task, files, collect_context(files)), model)
    summary = str(result.get("summary") or "")
    log("SUMMARY " + summary)
    for question in result.get("questions") or []:
        log("QUESTION " + str(question))
    edited = apply_edits(result.get("edits") or [], files, args.dry_run)
    if not edited:
        return 0
    ok, error_text = check_edited(edited)
    rounds = 0
    while not ok and rounds < 2:
        rounds += 1
        log("REPAIR_ROUND " + str(rounds))
        repair_task = "أصلح خطأ الفحص التالي بتعديلات صغيرة فقط:\n" + error_text
        result = call_gemini(build_prompt(repair_task, files, collect_context(files)), model)
        summary = str(result.get("summary") or summary)
        log("SUMMARY " + summary)
        more = apply_edits(result.get("edits") or [], files, False)
        for rel in more:
            if rel not in edited:
                edited.append(rel)
        if not more:
            break
        ok, error_text = check_edited(edited)
    if ok:
        commit_and_push(edited, summary)
    else:
        log("STOP_BEFORE_COMMIT_CHECK_FAILED")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
