#!/usr/bin/env python3
"""Offline v4 tests: doctor/JSON diagnostics, context ages, progress,
audio files, versioned contract, durable serve driver, CI helpers.
No network, no real credentials, handler/poll/commit are injected."""
import contextlib
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.environ.setdefault("ILINK_DATA_DIR", tempfile.mkdtemp(prefix="ilink-v4-"))
import ilink  # noqa: E402


def capture(fn, *args, **kwargs):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = fn(*args, **kwargs)
    return code, out.getvalue()


class V4Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ilink-v4-test-")
        self.data = os.path.join(self.tmp, "data")
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(os.path.join(self.data, "media"))
        os.makedirs(self.state)
        os.chmod(self.data, 0o700)
        self.agents = os.path.join(self.tmp, "AGENTS.md")
        ilink.BRIDGE = self.data
        ilink.VERSION = "4.0.0"
        for name, filename in (
                ("SESSION_FILE", "session.json"),
                ("CONTACTS_FILE", "contacts.json"),
                ("SEEN_FILE", "seen_ids.json"),
                ("SEND_AUDIT_FILE", "send_audit.jsonl"),
                ("SEND_LEDGER_FILE", "send_ledger.json"),
                ("DELIVERY_PENDING_FILE", "delivery_pending.json"),
                ("QUOTE_CACHE_FILE", "quote_cache.json"),
                ("MEDIA_DIR", "media")):
            setattr(ilink, name, os.path.join(self.data, filename))
        os.environ["ILINK_HOOK_STATE_DIR"] = self.state
        os.environ["ILINK_AGENTS_PATH"] = self.agents
        self.now = int(time.time())

    def write_json(self, name, data, mode=0o600):
        path = os.path.join(self.data, name)
        with open(path, "w") as f:
            json.dump(data, f)
        os.chmod(path, mode)
        return path

    def healthy(self):
        self.write_json("session.json", {
            "bot_token": "SECRET-BOT-TOKEN", "login_at": self.now - 60,
            "cursor": "SECRET-CURSOR"})
        self.write_json("owner.json", {"owner_ids": ["wx-secret-owner"]})
        self.write_json("contacts.json", {"wx-secret-owner": {
            "context_token": "SECRET-CONTEXT", "updated_at": self.now - 30}})
        capture(ilink.cmd_contract_migrate, self.agents, apply=True)


class DiagnosticsTest(V4Base):
    def test_doctor_json_offline_ok_and_leaks_nothing(self):
        self.healthy()
        with open(os.path.join(self.data, "chatlog.md"), "w") as f:
            f.write("SECRET-MESSAGE-BODY\n")
        os.chmod(os.path.join(self.data, "chatlog.md"), 0o600)
        with mock.patch.object(ilink.importlib.util, "find_spec",
                               return_value=object()):
            code, out = capture(ilink.cmd_doctor, json_output=True,
                                offline=True)
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        self.assertEqual(data["version"], "4.0.0")
        self.assertEqual(data["contract_version"], 4)
        self.assertEqual(data["probe"]["detail"], "offline")
        self.assertEqual(data["metrics"]["driver"]["lock"], "missing")
        for secret in ("SECRET-BOT-TOKEN", "SECRET-CURSOR",
                       "SECRET-CONTEXT", "wx-secret-owner",
                       "SECRET-MESSAGE-BODY"):
            self.assertNotIn(secret, out)

    def test_doctor_missing_login_is_bad_and_text_clear(self):
        code, out = capture(ilink.cmd_doctor, offline=True)
        self.assertEqual(code, 2)
        self.assertIn("DOCTOR verdict: BAD", out)

    def test_health_and_stats_json_metrics(self):
        self.healthy()
        self.write_json("delivery_pending.json", {
            "m1": {"to": "wx-secret-owner", "at": self.now - 9999}})
        with open(os.path.join(self.data, "send_audit.jsonl"), "w") as f:
            for result in ("ok", "app_error", "no_echo"):
                f.write(json.dumps({"ts": self.now, "result": result,
                                    "to": "wx-secret-owner"}) + "\n")
        with open(os.path.join(self.data, "media", "a.bin"), "wb") as f:
            f.write(b"1234")
        code, out = capture(ilink.cmd_health, offline=True, json_output=True)
        self.assertEqual(code, 1)  # overdue echo warns
        health = json.loads(out)
        self.assertEqual(health["delivery"]["pending"], 1)
        self.assertEqual(health["delivery"]["no_echo_total"], 1)
        self.assertNotIn("wx-secret-owner", out)
        code, out = capture(ilink.cmd_stats, json_output=True)
        self.assertEqual(code, 0)
        stats = json.loads(out)
        self.assertEqual(stats["sends"]["today_ok"], 1)
        self.assertEqual(stats["sends"]["today_failed"], 1)
        self.assertEqual(stats["media"]["bytes"], 4)
        self.assertEqual(stats["contract"]["status"], "ok")
        # Text forms still work.
        self.assertIn("STATS", capture(ilink.cmd_stats)[1])

    def test_context_status_thresholds_anonymous(self):
        self.write_json("contacts.json", {
            "id-fresh": {"context_token": "a", "updated_at": self.now},
            "id-exp": {"context_token": "b",
                       "updated_at": self.now - 20 * 3600},
            "id-stale": {"context_token": "c",
                         "updated_at": self.now - 24 * 3600},
            "id-none": {}})
        code, out = capture(ilink.cmd_context_status, json_output=True,
                            now=self.now)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["counts"], {"fresh": 1, "expiring": 1,
                                          "stale": 1, "unknown": 1})
        self.assertIn("未公布", data["thresholds"]["note"])
        self.assertNotIn("id-fresh", out)

    def test_fix_permissions(self):
        path = self.write_json("session.json", {}, mode=0o644)
        os.chmod(self.data, 0o755)
        code, out = capture(ilink.cmd_fix_permissions, json_output=True)
        self.assertEqual(code, 0)
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.data).st_mode), 0o700)
        self.assertIn("session.json", json.loads(out)["changed"])

    def test_driver_lock_probe_does_not_create_or_steal(self):
        path = os.path.join(self.state, "ilink-driver.lock")
        self.assertEqual(ilink._driver_lock_state(path), "missing")
        self.assertFalse(os.path.exists(path))
        Path(path).touch()
        self.assertEqual(ilink._driver_lock_state(path), "free")
        if ilink.fcntl is not None:
            fd = os.open(path, os.O_RDWR)
            try:
                ilink.fcntl.flock(fd, ilink.fcntl.LOCK_EX | ilink.fcntl.LOCK_NB)
                self.assertEqual(ilink._driver_lock_state(path), "held")
            finally:
                os.close(fd)


class ProgressAudioTest(V4Base):
    def test_progress_interval_same_text_hash_only_and_failure(self):
        calls = []

        def sender(to, ctx, text, key):
            calls.append((text, key))
            return 0

        args = dict(context_token="ctx-secret", sender=sender)
        self.assertEqual(capture(
            ilink.cmd_progress, "wx-id", "task-1", "正在查", now=1000,
            **args)[0], 0)
        code, out = capture(ilink.cmd_progress, "wx-id", "task-1",
                            "正在查", now=9999, force=True, **args)
        self.assertIn("same_text", out)
        code, out = capture(ilink.cmd_progress, "wx-id", "task-1",
                            "第二步", now=1010, **args)
        self.assertIn("min_interval", out)
        self.assertEqual(len(calls), 1)
        self.assertEqual(capture(
            ilink.cmd_progress, "wx-id", "task-1", "第二步", now=1010,
            force=True, **args)[0], 0)
        state = open(os.path.join(self.data, "progress_state.json")).read()
        for secret in ("wx-id", "task-1", "正在查", "第二步", "ctx-secret"):
            self.assertNotIn(secret, state)
        # Failure is failure and leaves the text retryable.
        code, out = capture(
            ilink.cmd_progress, "wx-id", "task-1", "第三步", now=2000,
            sender=lambda *a: 1)
        self.assertEqual(code, 1)
        self.assertIn("PROGRESS_FAILED", out)
        self.assertEqual(capture(
            ilink.cmd_progress, "wx-id", "task-1", "第三步", now=2001,
            force=True, **args)[0], 0)

    def test_audio_file_validation_and_file_type(self):
        good = os.path.join(self.tmp, "note.MP3")
        with open(good, "wb") as f:
            f.write(b"audio")
        with mock.patch.object(ilink, "cmd_send_media",
                               return_value=0) as send:
            code, out = capture(ilink.cmd_send_audio_file, "u", "ctx", good)
        self.assertEqual(code, 0)
        self.assertEqual(send.call_args.args[3], 4)  # FILE, never voice=3
        self.assertIn("not_a_voice_message", out)
        bad = os.path.join(self.tmp, "note.exe")
        Path(bad).write_bytes(b"x")
        empty = os.path.join(self.tmp, "empty.wav")
        Path(empty).write_bytes(b"")
        for path in (bad, empty, os.path.join(self.tmp, "gone.mp3")):
            with mock.patch.object(ilink, "cmd_proactive_media") as send:
                self.assertEqual(capture(
                    ilink.cmd_proactive_audio_file, "u", path)[0], 1)
                send.assert_not_called()


class ContractTest(V4Base):
    def test_append_preserves_user_content_and_backup(self):
        original = "# Mine\n\nkeep me exactly\n"
        with open(self.agents, "w") as f:
            f.write(original)
        code, out = capture(ilink.cmd_contract_migrate, self.agents)
        self.assertIn("DRY_RUN", out)
        self.assertEqual(Path(self.agents).read_text(), original)
        code, out = capture(ilink.cmd_contract_migrate, self.agents,
                            apply=True, json_output=True)
        data = json.loads(out)
        self.assertTrue(os.path.exists(data["backup"]))
        self.assertEqual(Path(data["backup"]).read_text(), original)
        text = Path(self.agents).read_text()
        self.assertTrue(text.startswith(original))
        self.assertIn("<!-- muse-wechat-contract:start v4 -->", text)
        self.assertIn("<!-- muse-wechat-contract:end -->", text)
        self.assertEqual(capture(ilink.cmd_contract_check, self.agents)[0], 0)

    def test_outdated_replaced_current_noop_malformed_and_newer_refused(self):
        with open(self.agents, "w") as f:
            f.write("before\n<!-- muse-wechat-contract:start v3 -->\nold\n"
                    "<!-- muse-wechat-contract:end -->\nafter\n")
        self.assertEqual(capture(ilink.cmd_contract_check, self.agents)[0], 1)
        capture(ilink.cmd_contract_migrate, self.agents, apply=True)
        text = Path(self.agents).read_text()
        self.assertTrue(text.startswith("before\n"))
        self.assertTrue(text.endswith("\nafter\n"))
        self.assertNotIn("\nold\n", text)
        code, out = capture(ilink.cmd_contract_migrate, self.agents,
                            apply=True, json_output=True)
        self.assertEqual(json.loads(out)["action"], "none")
        with open(self.agents, "w") as f:
            f.write("<!-- muse-wechat-contract:start v4 -->\nno end\n")
        self.assertEqual(capture(ilink.cmd_contract_migrate, self.agents,
                                 apply=True)[0], 2)
        with open(self.agents, "w") as f:
            f.write("<!-- muse-wechat-contract:start v9 -->\nx\n"
                    "<!-- muse-wechat-contract:end -->\n")
        self.assertEqual(capture(ilink.cmd_contract_migrate, self.agents,
                                 apply=True)[0], 2)


class ServeTest(V4Base):
    def payload(self, mid="1", cursor="c1"):
        return {"msgs": [
            {"message_id": mid, "from_user_id": "u", "kind": "text",
             "text": "hello", "context_token": "ctx"},
            {"message_id": mid, "from_user_id": "u", "kind": "image",
             "context_token": "ctx"}],
            "commit": {"cursor": cursor, "ids": [str(mid)]}}

    def test_durable_before_commit_grouping_dedupe_and_ack(self):
        seen_at_commit = []

        def commit(block):
            queue = ilink._load_serve_queue()
            seen_at_commit.append((len(queue["jobs"]), len(queue["commits"])))
            return True

        handled = []
        code, summary = ilink.serve_once(
            lambda job: handled.append(job) or True,
            poll_fn=lambda: ("ok", self.payload()),
            commit_fn=commit, now=self.now)
        self.assertEqual(code, 0)
        self.assertEqual(seen_at_commit, [(1, 1)])  # grouped, durable first
        self.assertEqual(len(handled[0]["msgs"]), 2)
        self.assertEqual(ilink._load_serve_queue()["jobs"], [])
        # Redelivery after ack: done_ids suppress a second handling.
        code, summary = ilink.serve_once(
            lambda job: handled.append(job) or True,
            poll_fn=lambda: ("ok", self.payload()),
            commit_fn=lambda block: True, now=self.now)
        self.assertEqual(summary["enqueue"]["duplicates"], 1)
        self.assertEqual(len(handled), 1)

    def test_commit_ledger_recovery_blocks_poll_until_submitted(self):
        ilink._enqueue_serve(self.payload(), now=self.now)
        polls = []
        code, summary = ilink.serve_once(
            lambda job: True,
            poll_fn=lambda: polls.append(1) or ("ok", {"msgs": []}),
            commit_fn=lambda block: False, now=self.now)
        self.assertEqual(code, 1)
        self.assertEqual(polls, [])
        self.assertEqual(len(ilink._load_serve_queue()["commits"]), 1)
        code, summary = ilink.serve_once(
            lambda job: True, drain_only=True,
            commit_fn=lambda block: True, now=self.now)
        self.assertEqual(code, 0)
        self.assertEqual(ilink._load_serve_queue()["commits"], [])

    def test_failure_backoff_then_dead_letter_not_lost(self):
        ilink._enqueue_serve(self.payload(), now=1000)
        # Remove commit so this test is only about the job.
        queue = ilink._load_serve_queue()
        queue["commits"] = []
        ilink._durable_write_json(
            os.path.join(self.data, "serve_queue.json"), queue)
        capture(ilink._process_serve_queue, lambda job: False, now=1000,
                max_attempts=2, backoff_base=10)
        job = ilink._load_serve_queue()["jobs"][0]
        self.assertEqual((job["attempts"], job["next_attempt_at"]), (1, 1010))
        summary = ilink._process_serve_queue(
            lambda job: True, now=1005, max_attempts=2)
        self.assertEqual(summary["deferred"], 1)
        capture(ilink._process_serve_queue, lambda job: 7, now=1010,
                max_attempts=2, backoff_base=10)
        self.assertEqual(ilink._load_serve_queue()["jobs"], [])
        dead = ilink._load_dead_letter()["jobs"]
        self.assertEqual(len(dead), 1)
        self.assertEqual(dead[0]["last_error"], "exit_7")
        self.assertEqual(dead[0]["msgs"][0]["text"], "hello")
        mode = stat.S_IMODE(os.stat(
            os.path.join(self.data, "serve_dead_letter.json")).st_mode)
        self.assertEqual(mode, 0o600)

    def test_crash_recovery_and_corrupt_fail_closed(self):
        ilink._enqueue_serve(self.payload(), now=self.now)
        handled = []
        code, _ = ilink.serve_once(
            lambda job: handled.append(job) or True, drain_only=True,
            commit_fn=lambda block: True, now=self.now)
        self.assertEqual((code, len(handled)), (0, 1))
        path = os.path.join(self.data, "serve_queue.json")
        with open(path, "w") as f:
            f.write("{broken")
        with self.assertRaises(ilink.ServeStateCorrupt):
            ilink._enqueue_serve(self.payload("2"), now=self.now)
        self.assertEqual(Path(path).read_text(), "{broken")

    def test_subprocess_handler_argv_stdin_no_shell(self):
        script = os.path.join(self.tmp, "handler.py")
        output = os.path.join(self.tmp, "got.json")
        with open(script, "w") as f:
            f.write("import json,sys\n"
                    f"json.dump(json.load(sys.stdin), open({output!r},'w'))\n")
        handler = ilink._subprocess_handler([sys.executable, script], 10)
        self.assertEqual(handler({"job_id": "x", "msgs": []}), 0)
        self.assertEqual(json.loads(Path(output).read_text())["job_id"], "x")
        with mock.patch.object(ilink.subprocess, "run",
                               return_value=mock.Mock(returncode=0)) as run:
            ilink._subprocess_handler(["/bin/true"])({"a": 1})
        self.assertFalse(run.call_args.kwargs["shell"])

    def test_serve_refuses_fresh_hook(self):
        Path(self.state, "ilink-heartbeat").touch()
        code, out = capture(ilink.cmd_serve, ["/bin/true"], once=True,
                            state_dir=self.state)
        self.assertEqual(code, 2)
        self.assertIn("SERVE_REFUSED", out)


class ReleaseAndCliTest(V4Base):
    def test_update_urls_and_version_in_source(self):
        source = open(os.path.join(ROOT, "ilink.py")).read()
        self.assertIn('VERSION = "4.0.0"', source)
        self.assertIn("CONTRACT_VERSION = 4", source)
        for url in (ilink.VERSION_CHECK_URL, ilink.UPDATE_RAW_BASE,
                    ilink.UPDATE_COMPARE_URL, ilink.UPDATE_RELEASE_URL):
            self.assertIn("SheldonJoO/Muse-for-WeChatBot", url)
        self.assertIn("gfydfhcf/wechat-ilink-muse-bridge (MIT", source)

    def test_user_visible_branding(self):
        product = "Muse for WeChat-Bot v4"
        upstream_names = ("gfydfhcf", "wechat-ilink-muse-bridge",
                          "WeChat iLink Muse Bridge")
        visible = [
            *ilink.WELCOME_MESSAGES,
            ilink._update_notify_text("v4.0.1", {}),
            ilink._SMOKE_TEXT,
            ilink.__doc__,
            ilink.CONTRACT_TEMPLATE_BODY,
        ]
        for text in visible:
            for name in upstream_names:
                self.assertNotIn(name, text)
        self.assertIn(product, ilink.WELCOME_MESSAGES[0])
        self.assertIn(product, ilink._update_notify_text("v4.0.1", {}))
        self.assertIn(product, ilink._SMOKE_TEXT)
        self.assertTrue(ilink.__doc__.startswith(product))
        # Product-facing docs/entry points point to README for attribution;
        # the upstream name itself stays in README/comparison/LICENSE and
        # source-attribution comments, not in product self-references.
        for rel in ("AGENTS.md", "SKILL.md", "CHANGELOG.md", "Dockerfile",
                    "examples/muse-hook/README.md",
                    "examples/muse-hook/README.en.md"):
            text = Path(ROOT, rel).read_text()
            for name in upstream_names:
                self.assertNotIn(name, text, rel)
        self.assertIn("gfydfhcf", Path(ROOT, "README.md").read_text())
        self.assertIn("gfydfhcf", Path(ROOT, "LICENSE").read_text())

    def test_ci_helpers(self):
        for script in ("check_release_consistency.py", "secret_scan.py"):
            result = subprocess.run(
                [sys.executable, os.path.join(ROOT, "tools", script)],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_secret_scan_finds_shape_without_printing_it(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import secret_scan
        bad = os.path.join(self.tmp, "bad.py")
        token = "ghp_" + "A" * 36
        with open(bad, "w") as f:
            f.write(f'x = "{token}"\n')
        findings = secret_scan.scan(self.tmp)
        self.assertTrue(findings)
        self.assertNotIn(token, repr(findings))

    def test_cli_doctor_and_serve_usage(self):
        code, out = capture(ilink.main, ["ilink.py", "doctor", "--json",
                                         "--offline"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["verdict"], "BAD")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(ilink.main(["ilink.py", "serve", "--once"]), 2)


if __name__ == "__main__":
    unittest.main()
