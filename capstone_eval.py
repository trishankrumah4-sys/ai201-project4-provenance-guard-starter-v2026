#!/usr/bin/env python3
"""
One trial of the five capstone criteria (criteria.md, "## Capstone criteria").
Test tooling only — it changes nothing in the service.

    PORT=5001 python app.py                         # in one terminal, freshly restarted
    python capstone_eval.py --trial 1 --label before

Writes results/capstone_<trial>_<label>.json: every request, its response, the
audit log entries it produced, and the per-criterion counts.

How each request is matched to its log entries: the log length is read just
before the request and the new entries are read just after. Nothing else is
sending to the service during a run, so those entries are that request's.

Rate limiting is 5/minute. Requests with no usable creator_id share one bucket
per IP address, so C1 is paced C1_PACE_SECONDS apart. Everything else uses a
creator_id that is unique to its trial. A 429 is recorded as a result, never
retried or hidden.
"""

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import requests

import config

C1_PACE_SECONDS = 13
WARM_LIMIT_MS = 50

C1_BODIES = [
    ("object", {"creator_id": {"id": "x"}}),
    ("number", {"creator_id": 42}),
    ("empty string", {"creator_id": ""}),
    ("spaces only", {"creator_id": "    "}),
    ("101 characters", {"creator_id": "a" * 101}),
    ("missing", {}),
    ("list", {"creator_id": ["trisha"]}),
    ("null", {"creator_id": None}),
    ("true", {"creator_id": True}),
    ("nested object", {"creator_id": {"user": {"id": "x"}}}),
]
C1_TEXT = ("I work at a grocery store. I start at seven in the morning. "
           "First I stock the shelves. Then I help customers find things.")

C2_TEXTS = [
    ("emoji only", "😀😂🔥🎉👍💯🙌✨😎🥳"),
    ("punctuation only", "!!! ??? ... --- ;;; ((( ))) ,,, ::"),
    ("digits only", "12345 67890 2026 3.14159 42 1000000"),
    ("Arabic", "ذهبت إلى السوق صباح اليوم واشتريت الخبز والحليب. كان الجو جميلا والشوارع هادئة."),
    ("Hebrew", "הלכתי לשוק הבוקר וקניתי לחם וחלב. מזג האוויר היה נעים והרחובות היו שקטים."),
    ("Chinese", "今天早上我去了市场，买了面包和牛奶。天气很好，街道很安静。"),
    ("Russian", "Сегодня утром я пошёл на рынок и купил хлеб и молоко. Погода была хорошая, а улицы были тихими."),
    ("Japanese", "今朝、市場に行ってパンと牛乳を買いました。天気が良くて、通りは静かでした。"),
    ("Korean", "오늘 아침에 시장에 가서 빵과 우유를 샀어요. 날씨가 좋았고 거리는 조용했어요."),
    ("Hindi", "आज सुबह मैं बाज़ार गया और रोटी और दूध खरीदा। मौसम अच्छा था और सड़कें शांत थीं।"),
]

C3_TEXTS = [
    ("accented words", "We met at a small café near the station. It was a naïve plan, but it worked. We stayed until the owner started stacking chairs."),
    ("résumé and déjà vu", "I updated my résumé for the third time this month. Every interview gives me a strange feeling of déjà vu. The questions never really change."),
    ("Spanish phrase", "My abuela always says mi casa es su casa when guests arrive. She means it, too. Nobody leaves her apartment without a plate of food."),
    ("French phrase", "My aunt has a real joie de vivre that I envy. She takes dance classes at sixty-two. Last week she signed up for pottery as well."),
    ("non-English names", "Zoë and Björn moved in next door in August. Søren, their son, is learning to ride a bike. He crashes into our hedge about twice a day."),
    ("Vietnamese name", "My lab partner is Nguyễn Thị Lan, and she is the most organized person I know. She color-codes her notes. I mostly just copy her diagrams."),
    ("Irish and Spanish names", "Siobhán and José run the coffee cart outside the library. They remember everyone's order. Mine is a large coffee with too much sugar."),
    ("food words", "We made jalapeño poppers and crème brûlée for the potluck. The poppers vanished in ten minutes. The crème brûlée cracked, but people ate it anyway."),
    ("one Arabic word", "My grandmother always ends a meal with something sweet. Last night she made baklava and called it her ‘حلويات’ for the week. We finished all of it before ten."),
    ("German and Japanese words", "Our German teacher calls the end of the semester a time of Weltschmerz. My friend Haruki says it's more like karaoke season. I think they're both right."),
]

C4_TEXTS = [
    "I work at a grocery store. I start at seven in the morning. First I stock the shelves. Then I help customers find things.",
    "My brother taught me to drive in an empty church parking lot. He kept yelling brake even when I was going five miles an hour.",
    "We got a puppy last week. Her name is Biscuit. She chews everything, shoes, cords, my homework, but she's the best thing this year.",
    "The library near my apartment closes at six, which is annoying, because that's exactly when I get off work most days.",
    "I tried baking bread for the first time on Sunday. It came out flat and dense, but my roommate ate half of it anyway.",
    "Our team lost the final game by one point. Nobody said much on the bus home, and then someone started singing and we all joined in.",
    "My grandmother kept a garden behind her house, and every summer I helped her pick tomatoes until my hands smelled green.",
    "The bus was late again this morning, so I walked the last mile and got to class just as the professor started taking attendance.",
    "I finally cleaned out my closet and found three jackets I forgot I owned, plus a concert ticket from four years ago.",
    "Last night the power went out for two hours, so we played cards by candlelight and honestly it was the best evening all week.",
]

C5_SCORABLE = [text for _, text in C3_TEXTS[:5]] + C4_TEXTS[:5]
C5_REJECTABLE = [
    ("missing text", None),
    ("empty text", ""),
    ("whitespace only", "   \n\t  "),
    ("too short", "hi"),
    ("emoji only", "🎉🎉🎉🔥🔥"),
    ("punctuation only", "?!?!?! ... ---"),
    ("digits only", "2026 11 28"),
    ("Arabic", "ذهبت إلى السوق صباح اليوم واشتريت الخبز."),
    ("Chinese", "今天早上我去了市场，买了面包和牛奶。"),
    ("Russian", "Сегодня утром я пошёл на рынок."),
]


class Run:
    def __init__(self, url, timeout):
        self.url = url
        self.timeout = timeout

    def log_len(self):
        return requests.get(f"{self.url}/log", timeout=self.timeout).json()["count"]

    def submit(self, name, body):
        """Send one /submit and return what came back plus its log entries."""
        before = self.log_len()
        started = time.perf_counter()
        try:
            r = requests.post(f"{self.url}/submit", json=body, timeout=self.timeout)
            status, response = r.status_code, (r.json() if r.content else {})
        except Exception as exc:  # noqa: BLE001
            status, response = None, {"exception": f"{type(exc).__name__}: {exc}"}
        wall_ms = round((time.perf_counter() - started) * 1000, 1)
        entries = requests.get(f"{self.url}/log", timeout=self.timeout).json()["entries"][before:]
        return {"name": name, "request": body, "status": status, "response": response,
                "wall_ms": wall_ms, "log_entries": entries}


def is_rejection(entry, reason=None):
    return entry.get("event") == "rejected" and (reason is None or entry.get("reason") == reason)


def has_record(entry):
    """C5: duration_ms and text_length as real numbers, plus a label or a reason."""
    return (isinstance(entry.get("duration_ms"), (int, float))
            and isinstance(entry.get("text_length"), int)
            and bool(entry.get("label") or entry.get("reason")))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trial", type=int, required=True)
    parser.add_argument("--label", default="before")
    parser.add_argument("--url", default="http://127.0.0.1:5001")
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()

    run = Run(args.url, args.timeout)
    try:
        requests.get(f"{args.url}/health", timeout=5)
    except Exception:  # noqa: BLE001
        sys.exit(f"Nothing answering at {args.url}. Start it: PORT=5001 python app.py")

    tag = f"t{args.trial}_{args.label}"
    out = {"trial": args.trial, "label": args.label, "url": args.url,
           "started": dt.datetime.now().isoformat(timespec="seconds"), "criteria": {}}

    # C1 — invalid creator_id. These fall back to the IP rate-limit bucket.
    results = []
    for i, (name, extra) in enumerate(C1_BODIES):
        if i:
            time.sleep(C1_PACE_SECONDS)
        body = {"text": C1_TEXT, **extra}
        res = run.submit(name, body)
        res["passed"] = (res["status"] == 400
                         and res["response"].get("error") == "invalid_creator_id"
                         and any(is_rejection(e, "invalid_creator_id") for e in res["log_entries"]))
        results.append(res)
        print(f"C1 {name:<16} {res['status']} {res['response'].get('error')}", flush=True)
    out["criteria"]["C1"] = {"results": results, "passed": sum(r["passed"] for r in results)}

    # C2 — unscorable text, valid creator_ids.
    results = []
    for i, (name, text) in enumerate(C2_TEXTS, 1):
        res = run.submit(name, {"text": text, "creator_id": f"cap_c2_{tag}_{i}"})
        res["passed"] = (res["status"] == 400
                         and res["response"].get("error") in ("no_scorable_text", "unsupported_language")
                         and "label" not in res["response"] and "guess" not in res["response"])
        results.append(res)
        print(f"C2 {name:<16} {res['status']} {res['response'].get('error')}", flush=True)
    out["criteria"]["C2"] = {"results": results, "passed": sum(r["passed"] for r in results)}

    # C3 — real English with accents, foreign phrases, non-English names.
    results = []
    for i, (name, text) in enumerate(C3_TEXTS, 1):
        res = run.submit(name, {"text": text, "creator_id": f"cap_c3_{tag}_{i}"})
        res["passed"] = res["status"] == 200 and bool(res["response"].get("label"))
        results.append(res)
        print(f"C3 {name:<26} {res['status']} {res['response'].get('guess') or res['response'].get('error')}",
              flush=True)
    out["criteria"]["C3"] = {"results": results, "passed": sum(r["passed"] for r in results)}

    # C4 — one warm-up, then 10 warm requests timed by duration_ms in the log.
    warmup = run.submit("warm-up", {"text": C4_TEXTS[0], "creator_id": f"cap_c4_{tag}_warmup"})
    results = []
    for i, text in enumerate(C4_TEXTS, 1):
        res = run.submit(f"warm {i}", {"text": text, "creator_id": f"cap_c4_{tag}_{i}"})
        durations = [e.get("duration_ms") for e in res["log_entries"] if e.get("status") == "decided"]
        res["duration_ms"] = durations[0] if durations else None
        res["passed"] = res["status"] == 200 and res["duration_ms"] is not None \
            and res["duration_ms"] < WARM_LIMIT_MS
        results.append(res)
        print(f"C4 warm {i:<2} {res['status']} duration_ms={res['duration_ms']}", flush=True)
    out["criteria"]["C4"] = {"warmup": warmup, "results": results,
                             "passed": sum(r["passed"] for r in results)}

    # C5 — 20 mixed requests; every one must leave a complete record.
    results = []
    for i, text in enumerate(C5_SCORABLE, 1):
        res = run.submit(f"scorable {i}", {"text": text, "creator_id": f"cap_c5_{tag}_s{i}"})
        results.append(res)
    for i, (name, text) in enumerate(C5_REJECTABLE, 1):
        body = {"creator_id": f"cap_c5_{tag}_r{i}"}
        if text is not None:
            body["text"] = text
        results.append(run.submit(name, body))
    for res in results:
        res["passed"] = len(res["log_entries"]) == 1 and has_record(res["log_entries"][0])
        entry = res["log_entries"][0] if res["log_entries"] else {}
        print(f"C5 {res['name']:<16} {res['status']} logged={len(res['log_entries'])} "
              f"duration_ms={entry.get('duration_ms')} text_length={entry.get('text_length')} "
              f"{'label' if entry.get('label') else 'reason=' + str(entry.get('reason'))}", flush=True)
    out["criteria"]["C5"] = {"results": results, "passed": sum(r["passed"] for r in results)}

    statuses = [r["status"] for c in out["criteria"].values() for r in c["results"]]
    out["rate_limited_429s"] = statuses.count(429)
    out["finished"] = dt.datetime.now().isoformat(timespec="seconds")

    config.RESULTS_DIR.mkdir(exist_ok=True)
    path = config.RESULTS_DIR / f"capstone_{args.trial}_{args.label}.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "  ".join(f"{k}: {v['passed']}/{len(v['results'])}" for k, v in out["criteria"].items())
          + f"  429s: {out['rate_limited_429s']}")
    print(f"Wrote {path.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
