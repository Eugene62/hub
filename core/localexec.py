"""The optional local executor policy in the journal's existing executor settings."""
from core import minihub


def caps(cfg, normal):
    own = (cfg or {}).get("local_executors")
    if isinstance(own, dict) and own.get("enabled") is True:
        return {**normal, "local": dict(own)}
    return normal


def enabled(st):
    own = (((st or {}).get("owner") or {}).get("executors") or {}).get("local")
    return isinstance(own, dict) and own.get("enabled") is True


def engine(st, sess, fallback):
    if enabled(st) and minihub.runner(sess):
        return "codex"
    got = (sess or {}).get("engine")
    return got if got in ("claude", "codex") else fallback(st, sess)


def sync(st):
    if not enabled(st):
        return
    policy = st["owner"]["executors"]["local"]
    for sess in st.get("sessions", {}).values():
        if minihub.runner(sess) and (sess.get("info") or {}).get("provider") != "ollama" \
                and type(policy.get("context")) is int and (sess.get("context") or 0) > policy["context"]:
            sess.setdefault("local_history_migration", {"session_id": sess.get("session_id"), "task": sess.get("last_task")})
        if minihub.runner(sess) and sess.get("engine") != "codex":
            previous = sess.get("engine")
            sess["engine"] = "codex"
            if previous and sess.get("has_history"):
                sess.setdefault("engines_seen", [previous])
                sess["engine_switch"] = {"from": previous, "to": "codex"}


def ready(st, sess, messages):
    migration = sess.get("local_history_migration") if enabled(st) else None
    if not migration:
        return [] if holds_input(st, sess) else messages
    sess.pop("compact", None)
    sess.pop("compact_wake", None)
    clear = []
    for message in messages:
        if str(message.get("text") or "").strip() == "/clear":
            clear.append(message)
        elif not message.get("local_history_handoff"):
            note = ("Continue in the new local conversation. The archived conversation "
                    + str(migration.get("session_id")) + " is preserved. Before working, read hub show "
                    + sess["name"] + " and hub task show " + str(migration.get("task") or "")
                    + ". Consult its task notes and working copy; do not repeat completed work.")
            message["routing_note"] = ((message.get("routing_note") or "") + "\n" + note).strip()
            message["local_history_handoff"] = True
    return clear


def cleared(sess):
    sess.pop("context", None)
    sess.pop("local_history_migration", None)
    sess.pop("compact", None)
    sess.pop("compact_wake", None)


def holds_input(st, sess):
    return enabled(st) and minihub.runner(sess) and (
        sess.get("local_history_migration") or (sess.get("info") or {}).get("provider") != "ollama")
