"""Local executor routing must be explicit and must never select the cloud."""
import unittest
from types import SimpleNamespace
from unittest import mock

from hosts import codex_local
from hosts import codex_limits
from hosts import codex_cmds
from core import executors, reducer


class LocalExecutorRoute(unittest.TestCase):
    def test_local_command_answer_does_not_claim_a_cloud_login(self):
        proc = SimpleNamespace(local_model="qwen3.5-hub:latest")
        facts = codex_cmds.notice(proc, "local", codex_cmds.ANSWER, {"text": "A new conversation."})
        self.assertEqual(facts[-1][2]["engine"], "ollama")

    def test_local_session_does_not_read_or_modify_cloud_auth_and_limits(self):
        proc = SimpleNamespace(local_model="qwen3.5-hub:latest", call=mock.Mock())
        codex_limits.start(proc)
        proc.call.assert_not_called()
        self.assertEqual(codex_limits.response(proc, "local", "account/rateLimits/read", {},
                         {"error": {"message": "authentication required"}}), [])
        self.assertEqual(codex_limits.result(proc, {"status": "completed"}),
                         {"engine": "ollama", "provider": "ollama"})

    def test_local_policy_reaches_engine_selection_and_queue_before_host(self):
        cfg = {"local_executors": {"enabled": True, "model": "qwen3.5-hub:latest", "context": 16384}}
        st = reducer.empty()
        st["owner"]["executors"] = executors.caps_from(cfg)
        session = {"name": "local", "role": "executor", "engine": "claude"}
        self.assertEqual(reducer.engine_of(st, session), "codex")
        with mock.patch("core.budget.mode", side_effect=AssertionError("cloud budget requested")):
            self.assertIsNone(executors.budget_waits(st, engine="codex"))

    def test_enabled_route_pins_provider_model_and_context(self):
        cfg = {"local_executors": {"enabled": True, "model": "qwen3.5-hub:latest", "context": 16384}}
        self.assertEqual(codex_local.route(cfg, True), {
            "model": "qwen3.5-hub:latest", "provider": "ollama", "context": 16384})

    def test_other_sessions_keep_existing_provider(self):
        self.assertIsNone(codex_local.route({"local_executors": {"enabled": True}}, False))

    def test_disabled_by_default(self):
        self.assertIsNone(codex_local.route({}, True))

    def test_invalid_settings_fail_closed(self):
        with self.assertRaises(ValueError):
            codex_local.route({"local_executors": {"enabled": True, "provider": "openai"}}, True)

    def test_spawn_selects_codex_before_engine_waits_and_keeps_history(self):
        cfg = {"local_executors": {"enabled": True, "model": "qwen3.5-hub:latest", "context": 16384}}
        action = {"do": "spawn", "executor": True, "engine": "claude", "resume": True}
        selected = codex_local.spawn_action(cfg, action)
        self.assertEqual(selected["engine"], "codex")
        self.assertTrue(selected["resume"])
        self.assertEqual(selected["local_executor_config"], cfg["local_executors"])
        self.assertEqual(action["engine"], "claude")
        self.assertEqual(codex_local.spawn_action(cfg, {"do": "respond"})["do"], "respond")
