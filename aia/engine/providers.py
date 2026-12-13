"""TarelGo AIA — LLM provider OR-chain.

Providers are tried in PROVIDER_ORDER until one answers (OR semantics:
"try until first success"). All three free tiers are supported:
Gemini API, Groq, OpenRouter (:free models). No SDKs, plain httpx.

v0.4.2: the per-provider model and key can be overridden at runtime from
the Settings page (kv store: llm_<name>_model plain, llm_<name>_key
Fernet-encrypted; the override wins over .env, no restart needed). The
call timeout is LLM_TIMEOUT_SEC (default 120s — gemini-flash-latest
regularly thinks for over a minute) with the same Settings-page override.
"""
import time

import httpx

from .. import config


def _timeout() -> float:
    """Settings-page override (kv llm_timeout_sec, 10..600) wins over the
    .env value; both default to 120 seconds."""
    try:
        from .. import db  # late import: keeps providers importable standalone
        raw = db.kv_get("llm_timeout_sec", "").strip()
        if raw.isdigit():
            return float(max(10, min(600, int(raw))))
    except Exception:  # noqa: BLE001 — config must never crash on kv trouble
        pass
    return float(config.LLM_TIMEOUT_SEC)


def conf_for(name: str) -> dict:
    """Effective provider configuration: .env base + Settings-page overrides
    (model plain, key decrypted). Returns {} for unknown providers."""
    base = config.PROVIDERS.get(name)
    if not base:
        return {}
    conf = dict(base)
    try:
        from .. import crypto, db  # late import, avoids import cycles
        model = db.kv_get(f"llm_{name}_model", "").strip()
        if model:
            conf["model"] = model[:120]
        enc = db.kv_get(f"llm_{name}_key", "")
        key = crypto.decrypt(enc) if enc else ""
        if key:
            conf["key"] = key
    except Exception:  # noqa: BLE001 — fall back to the .env values
        pass
    return conf


def timeout() -> float:
    """Public alias — the effective LLM call timeout in seconds."""
    return _timeout()


def _rough_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _call_gemini(key, model, base, system, prompt):
    url = f"{base}/v1beta/models/{model}:generateContent?key={key}"
    contents = [{"parts": [{"text": prompt}], "role": "user"}]
    body = {"contents": contents}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    with httpx.Client(timeout=_timeout()) as c:
        r = c.post(url, json=body)
        r.raise_for_status()
        data = r.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        return text, int(usage.get("totalTokenCount", _rough_tokens(text) * 2))


def _call_openai_compatible(key, model, base, system, prompt):
    url = f"{base}/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {key}"}
    msgs = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    with httpx.Client(timeout=_timeout()) as c:
        r = c.post(url, headers=headers, json={"model": model, "messages": msgs})
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return text, int(usage.get("total_tokens", _rough_tokens(text) * 2))


def _call_openrouter(key, model, base, system, prompt):
    url = f"{base}/api/v1/chat/completions"
    headers = {"Authorization": f"Bearer {key}"}
    msgs = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    with httpx.Client(timeout=_timeout()) as c:
        r = c.post(
            url,
            headers=headers,
            json={"model": model, "messages": msgs},
        )
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return text, int(usage.get("total_tokens", _rough_tokens(text) * 2))


def available_providers():
    out = []
    for name in config.PROVIDER_ORDER:
        if conf_for(name).get("key"):
            out.append(name)
    return out


def ask(prompt: str, system: str = "", meta: dict | None = None,
        untrusted: list | None = None) -> tuple[str, list, int]:
    """Ask the provider chain. Returns (text, provider_trace, tokens_used).

    Never raises: on total failure returns empty text with a trace of errors
    so the caller can log and degrade gracefully.

    v0.6.0 (API 2.0): the call is wrapped by the kernel security hook chain.
      - `untrusted` carries external-origin chunks (marked by the kernel, see
        aia/plugins/provenance.py); they are APPENDED to the prompt after the
        before_llm_call chain has had its say — a guard may wrap them into
        spotlighting delimiters (it sets part["wrapped"]=True and embeds the
        wrapped text itself), the raw v0.5.1 behavior is the no-plugin case.
      - `meta` rides the hook payloads (run/agent ids, source).
      - `meta["_internal"]=True` marks the kernel's OWN security traffic
        (e.g. the LLM judge): those calls bypass the chain entirely — a
        guard must never recurse into itself.
    """
    from ..plugins import events, hooks   # late import, cycle guard
    trace = []
    tokens = 0
    meta = dict(meta or {})
    internal = bool(meta.pop("_internal", False))
    untrusted = [dict(p) for p in (untrusted or []) if isinstance(p, dict)]

    if not internal:
        payload = {"prompt": prompt, "system": system,
                   "meta": {k: v for k, v in meta.items()
                            if not str(k).startswith("_")},
                   "untrusted": untrusted}
        res = hooks.run_chain("before_llm_call", payload)
        if res["verdict"] in (hooks.BLOCK, hooks.HALT):
            # an LLM call cannot pause for a human: halt degrades to block
            blocker = res.get("blocker", "")
            reason = res.get("reason", "") or "halt_for_approval"
            trace.append({"provider": "security", "ok": False, "ms": 0,
                          "error": f"{blocker}: {reason}"[:200]})
            return "", trace, 0
        payload = res["payload"]
        prompt = payload.get("prompt", prompt)
        system = payload.get("system", system)
        untrusted = payload.get("untrusted") or untrusted
        events.emit("llm.call.started",
                    {k: v for k, v in meta.items() if not str(k).startswith("_")})

    # assemble the final prompt: the admin-authored part + the untrusted
    # chunks. A guard replaces part["text"] with its wrapped (spotlighted)
    # version; with no guard the raw text lands here — exactly the v0.5.1
    # concatenation, byte for byte.
    final_prompt = prompt
    for part in untrusted:
        final_prompt += f"\n\n{part.get('text', '')}"

    for name in available_providers():
        p = conf_for(name)
        t0 = time.time()
        try:
            if name == "gemini":
                text, used = _call_gemini(p["key"], p["model"], p["base"], system, final_prompt)
            elif name == "groq":
                text, used = _call_openai_compatible(p["key"], p["model"], p["base"], system, final_prompt)
            else:
                text, used = _call_openrouter(p["key"], p["model"], p["base"], system, final_prompt)
            tokens += used
            trace.append({"provider": name, "ok": True, "ms": int((time.time() - t0) * 1000), "tokens": used})
            if not internal:
                res = hooks.run_chain("after_llm_call",
                                      {"text": text, "prompt": final_prompt,
                                       "system": system,
                                       "meta": {k: v for k, v in meta.items()
                                                if not str(k).startswith("_")}})
                if res["verdict"] == hooks.BLOCK:
                    blocker = res.get("blocker", "")
                    reason = res.get("reason", "")
                    trace.append({"provider": "security", "ok": False, "ms": 0,
                                  "error": f"{blocker}: {reason}"[:200]})
                    return "", trace, tokens
                text = res["payload"].get("text", text)
                events.emit("llm.call.finished",
                            {"provider": name, "tokens": used,
                             "ms": int((time.time() - t0) * 1000),
                             **{k: v for k, v in meta.items()
                                if not str(k).startswith("_")}})
            return text, trace, tokens
        except Exception as exc:  # noqa: BLE001 — chain must survive any provider error
            trace.append({"provider": name, "ok": False, "ms": int((time.time() - t0) * 1000),
                          "error": str(exc)[:200]})
    if not internal:
        events.emit("llm.call.failed",
                    {"error": "all providers in the OR-chain failed",
                     **{k: v for k, v in meta.items()
                        if not str(k).startswith("_")}})
    return "", trace, tokens
