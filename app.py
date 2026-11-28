#!/usr/bin/env python3
"""
Provenance Guard — the web service.

    python app.py

Then, in another terminal:

    curl -X POST http://127.0.0.1:5000/ping \
      -H "Content-Type: application/json" \
      -d '{"message": "hello"}'

That's the example route. It works right now, before you've written anything.
**Leave it alone** — it's your control. When something breaks later, check that
`/ping` still answers: if it does, the problem is in your handler; if it
doesn't, it's the service itself.

Routes:

    POST /ping        the worked example. Already works. Don't edit it
    POST /submit      ← YOU BUILD THIS (Milestone 3, 4, 5)
    POST /appeal      ← YOU BUILD THIS (Milestone 5)
    GET  /log         the audit log. Already works
    GET  /health      is the service up, and is the model loaded
"""

import time
import uuid

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException

import audit
import config
import scoring
import stylometry

app = Flask(__name__)


# ── Capstone: structured logging ──────────────────────────────────────────────

@app.before_request
def _start_timer():
    g.request_started = time.perf_counter()


def request_meta() -> dict:
    """
    Structured fields added to every /submit log entry: which endpoint, how
    long the request has taken so far, and how many characters of text came
    in. Never the text itself.
    """
    started = g.get("request_started")
    duration_ms = round((time.perf_counter() - started) * 1000, 1) if started else None
    payload = request.get_json(silent=True)
    text = payload.get("text") if isinstance(payload, dict) else None
    return {
        "endpoint": request.path,
        "duration_ms": duration_ms,
        # 0 when the text field is missing or not a string: no characters came in.
        "text_length": len(text) if isinstance(text, str) else 0,
    }


@app.errorhandler(Exception)
def unexpected_error(exc):
    """
    Anything that wasn't handled becomes a JSON 500 and an "error" log entry
    (exception type and timing only — the message could contain the text).
    HTTP errors like 404 or 429 pass through to their usual responses.
    """
    if isinstance(exc, HTTPException):
        return exc
    audit.log_error(error_type=type(exc).__name__, **request_meta())
    return jsonify({
        "error": "internal_error",
        "message": "Something went wrong on our side, so this wasn't scored. Please try again.",
    }), 500

# Text longer than this is trimmed to its first MAX_TEXT_CHARS characters and
# scored normally (criterion 5).
MAX_TEXT_CHARS = 10_000


# ── Rate limiting — UNIT 8 ────────────────────────────────────────────────────
# Off until you turn it on. In unit 8, Milestone 1:
#
#   1. Set RATE_LIMITING_ENABLED = True in config.py (or AI201_RATE_LIMITS=1)
#   2. Choose your numbers there
#   3. Uncomment the @limiter.limit(...) line on /submit below
#
# The order doesn't matter. While limiting is off, that decorator is a no-op
# that quietly does nothing, so uncommenting it early costs you nothing — but
# it also means no 429 until you've done step 1.
#
# The storage backend is preconfigured, which stops Flask-Limiter printing a
# warning on every start. In-memory is right for one laptop and wrong for
# anything real — a restart forgets every count.

class _LimiterOff:
    """
    Stands in for the real limiter while rate limiting is off.

    It makes @limiter.limit(...) a decorator that returns the route
    untouched, so uncommenting the line before you flip the setting is
    harmless instead of a crash on startup.
    """

    def limit(self, *args, **kwargs):
        return lambda view: view


limiter = _LimiterOff()
if config.RATE_LIMITING_ENABLED:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address

    def rate_limit_key():
        """
        Who a request counts against.

        Falling back to the caller's address is the easy version. Unit 8's
        stretch asks about per-creator limits instead — and the difference
        matters: one script can look like a thousand callers, and one household
        can look like one.
        """
        payload = request.get_json(silent=True)
        # A body that parses as JSON but isn't an object — a bare list or
        # string — has no .get. Without this guard the key function raises
        # BEFORE the route runs, and a malformed request becomes a 500 that
        # looks like your handler crashed when your handler never ran.
        if not isinstance(payload, dict):
            return get_remote_address()
        creator = payload.get("creator_id")
        return creator if isinstance(creator, str) and creator.strip() else get_remote_address()

    limiter = Limiter(
        key_func=rate_limit_key,
        app=app,
        storage_uri=config.RATE_LIMIT_STORAGE,
        default_limits=[],
    )

    @app.errorhandler(429)
    def rate_limited(exc):
        """
        A rejected request still leaves a trace.

        ⚠️ An attack that shows up only as an absence is one you'll never find.
        """
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            payload = {}
        creator = payload.get("creator_id")
        audit.log_rejection(
            creator_id=creator if isinstance(creator, str) else "unknown",
            reason="rate_limited",
            limit=str(exc.description),
            **request_meta(),
        )
        return jsonify({
            "error": "rate_limited",
            "message": "Too many submissions. Try again shortly.",
            "limit": str(exc.description),
        }), 429


# ── The worked example. Already works. Don't edit. ────────────────────────────

@app.post("/ping")
def ping():
    """
    Everything a route needs, in six lines.

    JSON arrives as a dict. You pull things out of it. You return a dict and
    the framework turns it into a response. That's the whole idea.
    """
    payload = request.get_json(silent=True) or {}
    return jsonify({
        "ok": True,
        "you_sent": payload.get("message"),
        "service": "provenance-guard",
    })


@app.get("/health")
def health():
    """Is the service up, and has the model been downloaded yet?"""
    import detector

    loaded = detector._model is not None
    return jsonify({
        "ok": True,
        "detector_model": config.DETECTOR_MODEL,
        "detector_loaded": loaded,
        "rate_limiting": config.RATE_LIMITING_ENABLED,
        "log_entries": len(audit.read_entries()),
    })


# ── YOU BUILD THIS ────────────────────────────────────────────────────────────

MAX_CREATOR_ID_CHARS = 100


def validate_submission(payload):
    """
    Capstone: check a /submit payload before either signal scores it.

    Returns (submission, None) when the input can be judged, where submission
    is {"text": ..., "creator_id": ...} with the text already trimmed to
    MAX_TEXT_CHARS. Otherwise returns (None, rejection): a 400 response with an
    error code and a plain-English message, already written to the audit log.
    """
    creator_id = payload.get("creator_id")

    def reject(error, message, logged_creator):
        audit.log_rejection(creator_id=logged_creator, reason=error, **request_meta())
        return None, (jsonify({"error": error, "message": message}), 400)

    # An object or a number in creator_id is never logged as-is (unit 8, RQ06).
    if (not isinstance(creator_id, str) or not creator_id.strip()
            or len(creator_id) > MAX_CREATOR_ID_CHARS):
        return reject("invalid_creator_id",
                      "creator_id must be a short piece of text identifying you.",
                      "unknown")

    text = payload.get("text")
    if not isinstance(text, str):
        return reject("missing_text", "Send the writing to check in the 'text' field.", creator_id)
    if not text.strip():
        return reject("empty_text", "The 'text' field is empty.", creator_id)

    # Long writing is trimmed, not turned away (criterion 5).
    text = text[:MAX_TEXT_CHARS]

    # Letters in any script. Emoji, punctuation or digits alone give the
    # signals nothing to read, and in unit 8 emoji-only text (MF06) scored 0.9985.
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return reject("no_scorable_text",
                      "We couldn't find any words to check in this text.", creator_id)

    # Both signals only read English: stylometry.words() matches a–z, and gpt2
    # is an English model. Right-to-left text (MF07) scored 0.9532 in unit 8.
    # Fewer than half the letters in a–z/A–Z means we can't judge it fairly.
    latin = sum(1 for ch in letters if ch.isascii())
    if latin < len(letters) / 2:
        return reject("unsupported_language",
                      "We can only check English text right now, so we haven't scored "
                      "this. This is not a judgment about your writing.", creator_id)

    return {"text": text, "creator_id": creator_id}, None


@app.post("/submit")
@limiter.limit(f"{config.RATE_LIMIT_PER_MINUTE}/minute;{config.RATE_LIMIT_PER_DAY}/day")
def submit():
    """
    Take a piece of text, decide about it, log the decision, answer.
    ← TODO — Milestones 3, 4 and 5

    Expects JSON:
        {"text": "...", "creator_id": "..."}

    Should return JSON with, at minimum:
        {"content_id": "...", "guess": "...", "confidence": 0.0, "label": "...",
         "model_score": 0.0, "style_score": 0.0}

    ⚠️ **Both signal scores go in the response, not just the log.** Unit 8's
    `run_attacks.py` and `run_eval.py` read `model_score` and `style_score`
    straight off this response and put them in your reports. Leave them out and
    every row of next unit's evidence says `null` — which is exactly the
    diagnostic you need to name a stage and a mechanism. You do not want to
    find that out after running the attack set.

    ─────────────────────────────────────────────────────────────────────────
    Build it in three passes. Do not skip ahead — the ordering is how you tell
    a broken route from a broken signal.

    **Milestone 3 — the route answers.**
      1. Return a hardcoded response. Confirm `curl` gets it back before you
         add any logic at all.
      2. Then pull `text` and `creator_id` out of the payload.
      3. Then call ONE signal — `detector.model_signal(text)` — and put the
         real number in. Leave confidence and label as placeholders.
      4. Log every submission with `audit.log_decision(...)`. The content_id
         matters: `/appeal` needs it, and a student who skips it rebuilds this
         whole flow later.

    **Milestone 4 — the second signal and the score.**
      5. Add `stylometry.style_signal(text)`.
      6. Combine them with `scoring.combine_signals(...)`.
      7. Log BOTH signal scores alongside the combined one, and put them in the
         response too. Next unit you can't diagnose anything without them.

    **Milestone 5 — the label.**
      8. `scoring.score_to_label(...)` and put the real label in the response.

    ─────────────────────────────────────────────────────────────────────────
    Worth deciding early, because unit 8's attack set will decide it for you:
    what should this do when `text` is missing, empty, or enormous? A crash on
    a malformed input is one of the most common real failures there is.
    """
    import detector

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    # Capstone: one validation layer, before either signal runs.
    submission, rejection = validate_submission(payload)
    if rejection:
        return rejection

    text = submission["text"]
    creator_id = submission["creator_id"]

    def reject(status, error, message):
        """Refuse the input, leave a trace in the log, and say why."""
        audit.log_rejection(creator_id=creator_id, reason=error, **request_meta())
        return jsonify({"error": error, "message": message}), status

    try:
        model_score = detector.model_signal(text)
    except ValueError:
        return reject(400, "text_too_short", "Send at least a few sentences.")
    except detector.DetectorUnavailable:
        return reject(503, "detector_unavailable",
                      "The detector model isn't available right now. Try again shortly.")

    style_score = stylometry.style_signal(text)
    combined = scoring.combine_signals(model_score, style_score)
    guess, label = scoring.score_to_label(combined)

    content_id = str(uuid.uuid4())

    audit.log_decision(
        content_id=content_id,
        creator_id=creator_id,
        guess=guess,
        model_score=model_score,
        style_score=style_score,
        combined_score=combined,
        label=label,
        status="decided",
        **request_meta(),   # measured after scoring, just before the response
    )

    return jsonify({
        "content_id": content_id,
        "guess": guess,
        "confidence": combined,
        "label": label,
        "model_score": model_score,
        "style_score": style_score,
    })


@app.post("/appeal")
def appeal():
    """
    A writer says you got it wrong. ← TODO — Milestone 5

    Expects JSON:
        {"content_id": "...", "reasoning": "..."}

    Should:
      1. Check the content_id actually exists — `audit.entries_for(id)` tells
         you. A typo here fails silently and looks like a broken endpoint,
         which is the single most common way this milestone eats an hour.
      2. Record the appeal with `audit.log_appeal(...)`, which moves the item
         to `under_review`.
      3. Confirm to the writer. No automatic re-checking needed.

    This is the smallest endpoint in the project and the one that matters most
    to the person on the other end. It's the only thing standing between a
    wrong accusation and nothing at all.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    content_id = payload.get("content_id")
    reasoning = payload.get("reasoning")

    def reject(status, error, message):
        """Refuse the appeal, leave a trace in the log, and say why."""
        audit.log_rejection(creator_id="unknown", reason=error, content_id=content_id)
        return jsonify({"error": error, "message": message}), status

    if not isinstance(content_id, str) or not content_id.strip():
        return reject(400, "missing_content_id", "Send the content_id from your submission.")
    if not isinstance(reasoning, str) or not reasoning.strip():
        return reject(400, "missing_reasoning",
                      "Tell us briefly why you think the decision is wrong.")

    content_id = content_id.strip()
    # Only an original decision proves the submission exists. Rejected appeals
    # are logged with the content_id that was sent, so without this filter a
    # fake id would be "found" on its second try.
    decisions = [e for e in audit.entries_for(content_id) if e.get("status") == "decided"]
    if not decisions:
        return reject(404, "unknown_content_id", "No submission found with that content_id.")

    # The writer is whoever made the original submission, not whatever the
    # appeal request claims.
    creator_id = decisions[0].get("creator_id", "unknown")
    audit.log_appeal(content_id=content_id, creator_id=creator_id,
                     reasoning=reasoning.strip())

    return jsonify({
        "content_id": content_id,
        "status": "under_review",
        "message": "Thanks — a person will review this decision.",
    })


# ── Already works ─────────────────────────────────────────────────────────────

@app.get("/log")
def get_log():
    """
    The audit log, most recent last.

        curl "http://127.0.0.1:5000/log?limit=10"

    You need this in unit 8 to paste entries into your README, and you need it
    now to see whether your logging is actually working.
    """
    limit = request.args.get("limit", type=int)
    entries = audit.read_entries(limit=limit)
    return jsonify({"count": len(entries), "entries": entries})


def main():
    print(f"Provenance Guard on http://{config.HOST}:{config.PORT}")
    print(f"  detector model:  {config.DETECTOR_MODEL}")
    print(f"  rate limiting:   {'ON' if config.RATE_LIMITING_ENABLED else 'off (unit 8)'}")
    print(f"  audit log:       {config.AUDIT_LOG}")
    print()
    print("Check it's alive:")
    print(f'  curl -X POST http://{config.HOST}:{config.PORT}/ping \\')
    print('    -H "Content-Type: application/json" \\')
    print("    -d '{\"message\": \"hello\"}'")
    print()
    # debug=True hands out an interactive debugger, so it's local-only — see config.py
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)


if __name__ == "__main__":
    main()
