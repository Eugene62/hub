"""A fail-closed, process-scoped local provider for executor sessions."""
import re
import sys


def prepare(cfg, action):
    return action["do"], spawn_action(cfg, action)


def spawn_action(cfg, action):
    """Select the local host before the daemon's engine-specific waits."""
    own = cfg.get("local_executors")
    if action.get("do") != "spawn" or not action.get("executor") or not isinstance(own, dict) or own.get("enabled") is not True:
        return action
    selected = {**action, "engine": "codex", "local_executor_config": dict(own)}
    if action.get("engine") != "codex":
        for key in ("account", "home", "hub_account"):
            selected.pop(key, None)
    return selected


def route(cfg, executor):
    own = cfg.get("local_executors")
    if not executor or not isinstance(own, dict) or own.get("enabled") is not True:
        return None
    model = own.get("model")
    context = own.get("context")
    if own.get("provider", "ollama") != "ollama" or not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}", model):
        raise ValueError("invalid local executor provider or model")
    if type(context) is not int or not 4096 <= context <= 1048576:
        raise ValueError("invalid local executor context")
    return {"model": model, "provider": "ollama", "context": context}


def policy(state_dir, executor, pinned=None):
    from core import catalog
    cfg = {"local_executors": pinned} if pinned is not None else catalog.config_or_last(state_dir)
    return route(cfg, executor)


def may_reset_history(args):
    return bool(args.get("resume")) and not (args.get("executor") and args.get("local_executor_config") is not None)


def codex_left(hub, name, session_id, only):
    if callable(getattr(hub.host.__class__, "resumable", None)) and \
            hub.host.resumable(name, hub.state["sessions"].get(name) or {}) is not None:
        return False
    return only(hub.state_dir, name, session_id)


def require_history(local, resume, thread):
    if local and resume and not thread:
        raise RuntimeError("local executor history is unavailable; refusing to replace its conversation")


def command(local, cmd, window, env):
    if not local:
        return cmd, window
    cmd += ["-c", 'model_provider="ollama"', "-c", "model_context_window=" + str(local["context"])]
    env.pop("OLLAMA_BASE_URL", None)
    env["OLLAMA_HOST"] = "http://127.0.0.1:11434"
    return cmd, {"model_provider": "ollama", "model_context_window": local["context"]}


def configure(proc, local, executor=False):
    proc.local_executor = bool(executor)
    proc.local_model = local["model"] if local else None
    pin(proc)


def before_rpc(proc, method):
    if method not in ("turn/start", "turn/steer", "thread/compact/start") or not getattr(proc, "local_executor", False):
        return
    selected = policy(proc.state_dir, True)
    if selected and getattr(proc, "local_model", None) != selected["model"]:
        raise RuntimeError("local executor transition requires a new local process; cloud input refused")


def pin(proc):
    if getattr(proc, "local_model", None):
        proc.model, proc.effort = proc.local_model, None


def may_restart_missing(proc, method, error):
    return method == "thread/resume" and not getattr(proc, "local_model", None) and "no rollout found" in str((error or {}).get("message"))


def accepts(proc, name, result):
    if not getattr(proc, "local_model", None):
        return True
    if result.get("modelProvider") == "ollama" and result.get("model") == proc.local_model:
        return True
    print(f"codex: {name}: local provider or model mismatch; session stopped", file=sys.stderr, flush=True)
    proc.popen.terminate()
    return False


def provider_info(proc, result):
    return {"provider": result.get("modelProvider")} if getattr(proc, "local_model", None) else {}
