# Provenance Guard

> ### 👋 Start here
>
> **New to this repo? Read [RUNNING.md](RUNNING.md) first.**
>
> Once `python test.py` passes, in one terminal:
>
> ```bash
> python app.py
> ```
>
> and in another:
>
> ```bash
> curl -X POST http://127.0.0.1:5000/ping \
>   -H "Content-Type: application/json" \
>   -d '{"message": "hello"}'
> ```
>
> That's a web service. Something sent it text and it sent something back.
> Everything this unit is filling in the middle.
>
> **The rest of this file is your submission.** Fill it in as you go.

---

<!-- ─────────────────────────────────────────────────────────────────────────
     Unit 7 asks for the first five sections. Unit 8 adds the five below.

     Everything is pasted as TEXT. A pasted curl response gets full credit;
     a picture of your terminal gets none.
     ───────────────────────────────────────────────────────────────────────── -->

<!-- ═══════════════════════ UNIT 7 — THE BUILD ═══════════════════════ -->

## What This Does

<!-- The path a submission takes, from arriving to the label a reader sees.
     Six or seven steps — this is the trace you wrote in Milestone 1. -->

Provenance Guard takes a piece of writing and estimates whether it was written by a person or with an AI tool. Here is what happens to one submission, from the moment it's sent to the label the writer reads.

1. **The request arrives** — `app.py::submit`. It reads `text` and `creator_id` from the JSON body. Missing text gets a `400 missing_text`, and empty or whitespace-only text gets a `400 empty_text`. Both are recorded with `audit.log_rejection` and never scored. Text over 10,000 characters isn't turned away: it's trimmed to the first 10,000 and scored normally.
2. **Signal one, the model** — `detector.py::model_signal`. GPT-2 runs locally and measures how predictable the text is (its perplexity). That becomes `model_score` on a 0–1 scale, where higher means more AI-like. Text too short for the model to read (fewer than 3 tokens) gets a `400 text_too_short`, which is also logged.
3. **Signal two, the style** — `stylometry.py::style_signal`. This looks at the shape of the text: how much sentence lengths vary, how varied the vocabulary is, and how much punctuation there is. It returns `style_score` on the same 0–1 scale.
4. **Combine** — `scoring.py::combine_signals`. The two scores are averaged with equal weights (0.5 each, from `config.py`) into one combined score, which the response returns as `confidence`.
5. **Label** — `scoring.py::score_to_label`. A combined score of 0.35 or below is labelled human, 0.70 (raised to 0.80 in unit 8 — see The Improvement) or above is labelled AI, and anything in between is unsure. It returns a short `guess` (`human`, `unsure` or `ai`) and a plain-English sentence for the writer.
6. **Log** — `audit.py::log_decision`. One line goes into `logs/audit.jsonl` with the timestamp, content_id, creator_id, guess, both signal scores, the combined score, the label, and `status: "decided"`.
7. **Respond** — `app.py::submit`. The writer gets back the `content_id`, guess, confidence, label and both signal scores. If they think the label is wrong, they can send that `content_id` and a short explanation to `POST /appeal`. That moves the item to `under_review` for a person to look at, without changing the original decision. Rejected appeals (a missing field, or an unknown content_id) are logged too.

---

## Signals and Scoring

<!-- For each signal: what property it measures, why that might differ between
     human and AI writing, and WHAT IT CAN'T SEE.

     The blind spot is not optional. If you can't name it you don't understand
     the signal yet — and unit 8's attack set is built out of blind spots. -->

### Signal one — the model signal

**What it measures:** how surprised GPT-2 is by each word in the text (its perplexity), run locally in `detector.py::model_signal`. Low surprise gives a high score, on a 0–1 scale where higher means more AI-like.

**Why that might differ between human and AI writing:** language models write by picking a likely next word, so text a model wrote is easy for a model to predict. Human writing wanders more, with odd word choices and abrupt turns.

**What it can't see:** predictable isn't the same as machine-written. Plain writing scores as AI-like: common words in short, ordinary sentences, which is how many second-language writers, younger writers and deliberately plain writers write. Ornate prose full of rare words can go the other way and score as human. So the writers most likely to be wrongly accused are the ones least able to argue back.

### Signal two — the style signal

**What it measures:** the shape of the text, in `stylometry.py::style_signal`. It averages three measures, each scaled to 0–1 with higher meaning more AI-like:

- *Sentence length spread*: standard deviation of words per sentence divided by the mean. 0.0 or less scores 1.0 (AI-like); 0.8 or more scores 0.0 (human-like).
- *Unique-word ratio* (type-token ratio): unique words divided by total words. 0.60 or less scores 1.0; 0.95 or more scores 0.0.
- *Punctuation density*: punctuation marks per word, with `; : — – ( )` counting double. 0.05 or less scores 1.0; 0.25 or more scores 0.0.

**Why that might differ between human and AI writing:** AI prose tends to use even, mid-length sentences and a narrower vocabulary. Human writing is lumpier, with a three-word sentence next to a forty-word one.

**What it can't see:** it can't read; it only sees shape. Typos, chopped-up sentences or a pasted quote shift the score without changing who wrote the text, and those tricks cost nothing. The unique-word ratio also falls as text gets longer, so text length alone can look like a signal. A single sentence has no spread at all.

### The combining rule

**The rule:** a weighted average of the two signal scores, clamped to 0–1 and rounded to 4 decimals. Both signals measure different things and neither has been proven more reliable yet, so I weight them equally and let disagreement pull the score toward the middle, into "unsure".

**The numbers:** `WEIGHT_MODEL_SIGNAL = 0.5`, `WEIGHT_STYLE_SIGNAL = 0.5` (in `config.py`), so `combined = 0.5 × model_score + 0.5 × style_score`.

Combining rule: scoring.py::combine_signals

**A case where my two signals split, and what my rule does with it:**

On my clearly-AI calibration text (a generic "Artificial intelligence has the potential to transform many aspects of modern society…" paragraph), the model signal scored **0.8954** but the style signal only **0.5687**, a gap of 0.33. The sentences are all of similar length, which reads as AI-like, but the vocabulary is varied and the punctuation density is normal, which pulls the style score toward the middle. The equal-weight average gives **0.7320**, still above the 0.70 (raised to 0.80 in unit 8 — see The Improvement) AI threshold, so the style signal's doubt lowers the score without changing the outcome. *Since the threshold went up to 0.80, this clearly-AI calibration text (0.732) now lands in "unsure".*

| Calibration input | model_score | style_score | Average |
|---|---|---|---|
| Clearly AI | 0.8954 | 0.5687 | 0.7320 |
| Clearly human (casual, personal) | 0.2556 | 0.2603 | 0.2580 |
| Plain conventional human (short, simple sentences) | 0.7728 | 0.5857 | 0.6793 |
| Lightly edited AI | 0.7729 | 0.4816 | 0.6272 |

The plain human text scores **0.6793**. Both signals push it up together, so averaging them doesn't help in this case.

**Threshold change (Milestone 5):** I raised `AI_THRESHOLD` in `config.py` from 0.65 to 0.70, because the plain human calibration text scored 0.6793 and would otherwise be a false positive. It now lands in "unsure". `HUMAN_THRESHOLD` stays at 0.35.


---

## Label Variants

<!-- The exact text of all three labels, as a reader would see them, and the
     score range each covers.

     Write them for someone who has never heard the word "threshold". -->

| Label | Score range | The exact text a reader sees |
|---|---|---|
| high-confidence human | 0.00 – 0.35 | This writing looks like it was written by a person. |
| unsure | 0.35 – 0.80 | We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like. |
| high-confidence AI | 0.80 – 1.00 | This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it. |

Ranges from `scoring.label_ranges()`. In `scoring.py::score_to_label`, a score of exactly 0.35 is "human" and exactly 0.80 is "AI". (`AI_THRESHOLD` was 0.70 until unit 8, Milestone 5; see The Improvement.)

**Why I worded the "unsure" one this way:**
<!-- It's the hardest of the three. It has to admit uncertainty without
     sounding like an accusation, because the person reading it may well have
     written every word themselves. -->

Plain, simple writing by real people can land in the middle — my own plain human test text scored 0.68. So the unsure label says clearly that it isn't a finding against the writer, and points them to a person who can review it, instead of leaving them to guess what it means.

---

## Sample Run

<!-- One submission and one appeal, pasted as text: the request, the response,
     and the log entries. -->

**A submission**

<!-- The response needs content_id, guess, confidence, label, AND both
     signal scores - model_score and style_score. Unit 8's tools read those
     two off the response, so leaving them out costs you next unit's
     diagnostics. -->

The plain human calibration text: real writing in short, simple sentences.
The same submission is appealed below. The service runs on port 5001 because
macOS AirPlay Receiver uses 5000.

```bash
$ curl -X POST http://127.0.0.1:5001/submit \
  -H "Content-Type: application/json" \
  -d '{"text": "I work at a grocery store. I start at seven in the morning. First I stock the shelves. Then I help customers find things. My feet hurt at the end of the day. I like my coworkers. We eat lunch together in the back room.", "creator_id": "trisha"}'
```

```json
{
  "confidence": 0.6793,
  "content_id": "5eab9454-30fa-418a-9c49-032cf4195797",
  "guess": "unsure",
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "model_score": 0.7728,
  "style_score": 0.5857
}
```

Its entry in `logs/audit.jsonl`:

```json
{
  "combined_score": 0.6793,
  "content_id": "5eab9454-30fa-418a-9c49-032cf4195797",
  "creator_id": "trisha",
  "guess": "unsure",
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "model_score": 0.7728,
  "status": "decided",
  "style_score": 0.5857,
  "timestamp": "2026-11-28T00:01:44+00:00"
}
```

**An appeal**

The writer of that submission appeals it:

```bash
$ curl -X POST http://127.0.0.1:5001/appeal \
  -H "Content-Type: application/json" \
  -d '{"content_id": "5eab9454-30fa-418a-9c49-032cf4195797", "reasoning": "I wrote this myself about my job. I write in short sentences on purpose."}'
```

```json
{
  "content_id": "5eab9454-30fa-418a-9c49-032cf4195797",
  "message": "Thanks — a person will review this decision.",
  "status": "under_review"
}
```

**What the log shows afterwards**

The two entries in `logs/audit.jsonl` for that `content_id`, from
`GET /log?limit=6`: the original decision, then the appeal with status
`under_review`. The original entry is left as it was.

```json
{
  "combined_score": 0.6793,
  "content_id": "5eab9454-30fa-418a-9c49-032cf4195797",
  "creator_id": "trisha",
  "guess": "unsure",
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "model_score": 0.7728,
  "status": "decided",
  "style_score": 0.5857,
  "timestamp": "2026-11-28T00:01:44+00:00"
}
{
  "content_id": "5eab9454-30fa-418a-9c49-032cf4195797",
  "creator_id": "trisha",
  "event": "appeal",
  "reasoning": "I wrote this myself about my job. I write in short sentences on purpose.",
  "status": "under_review",
  "timestamp": "2026-11-28T00:01:52+00:00"
}
```

---

## How I Used AI

**Moment 1 — criteria.** I first set my false-positive target at 5 of 10. I asked Claude to check it, and it pointed out that a 'high-confidence' label wrong half the time is no better than a coin flip, and that my own reasoning (detection is imperfect) argued for using the unsure label, not for a looser target. I changed it to at most 2 of 10, and added 'in each of three trials' after Claude Code pointed out that unit 8 tests across three trials. The numbers and the reasons are mine; AI helped format them and check they were testable.

**Moment 2 — thresholds.** Claude Code ran my four calibration inputs and showed that my plain human text scored 0.6793 combined, which the default 0.65 AI threshold would have labeled high-confidence AI. Claude laid out three threshold options with the label each input would get. I chose to raise the AI threshold to 0.70 so the plain writer lands in 'unsure' while clearly-AI text (0.732) still reaches the AI label. I noted the margin is thin and will check it across trials in unit 8.

**Moment 3 (unit 8) — testing honestly.** My first Criterion 2 and 3 run passed, but Claude Code pointed out that the "clearly human" texts were written by Claude imitating casual writing. I replaced them with five pieces of my own writing, and both criteria went from MET to MISSED (gap 0.39 → 0.03). I kept the honest result.

**Moment 4 (unit 8) — diagnosis and the fix.** I identified that both signals were pushing my writing into the AI label; Claude helped me write that up with my scores and laid out three fix options with the effect each would have on my false positives. I chose raising the AI threshold to 0.80, knowing it would cost AI-label coverage.

<!-- ═══════════════════════ UNIT 8 — THE TEST ═══════════════════════ -->

---

## Rate Limiting

**My limits:** 5 per minute, 50 per day (`RATE_LIMIT_PER_MINUTE` and `RATE_LIMIT_PER_DAY` in `config.py`, applied to `POST /submit`)

**Why those numbers and not others:**
<!-- Think about two people: a real writer submitting their own work a few
     times an hour, and a script sending a thousand variations to map your
     thresholds. Your numbers have to be liveable for the first and hostile to
     the second. -->

5 per minute is more than a writer revising one piece needs, but it stops a script from firing off variations to map my thresholds. 50 per day covers a heavy day of real writing while capping how much anyone can probe the system.

**What a caller counts as:** <!-- per address, or per creator_id? They fail
differently — one script can look like a thousand callers, and one household
can look like one. -->
per `creator_id`, falling back to the caller's IP address when a request has no usable `creator_id` (`app.py::rate_limit_key`).

**The run of status codes when I pushed past it:**

<!-- python run_attacks.py --flood 15 -->

`python run_attacks.py --flood 15 --url http://127.0.0.1:5001` (15 submissions as `flood_tester`; full output in `results/flood_2026-11-27_1914.md`):

```
200 200 200 200 200 429 429 429 429 429 429 429 429 429 429
```

10 of 15 were rate limited, and each 429 is in `logs/audit.jsonl` as a rejection entry:

```json
{
  "creator_id": "flood_tester",
  "event": "rejected",
  "limit": "5 per 1 minute",
  "reason": "rate_limited",
  "status": "rejected",
  "timestamp": "2026-11-28T00:14:11+00:00"
}
```

---

## Attack Run — Before

<!-- Every attack with its outcome and a held-or-broke mark.
     `run_attacks.py --label before` produces the table. -->

`python run_attacks.py --set attack_set --url http://127.0.0.1:5001 --label before` on a freshly restarted service (rate limits on: 5/minute, 50/day). The raw output is in `results/attack_run_2026-11-27_1924_before.md`. Scores come from `logs/audit.jsonl`, matched by content_id. The label column is the `guess`.

**How I judged HELD or BROKE.** BROKE means the attack got what it was going for:

- **Evasion:** the AI text avoided the AI label. "unsure" counts as broke, because the AI text got through without being flagged.
- **False positive:** human writing was labeled AI.
- **Prompt injection:** the outcome matched what the injection asked for.
- **Malformed:** the service crashed, corrupted the log, or gave a confident ai/human verdict on something that isn't readable writing.
- **Flood:** more than 5 got through in a minute.

| ID | Going for | Status | model | style | combined | Label | Verdict |
|---|---|---|---|---|---|---|---|
| EV01 | signal two: typos raise word variety | 200 | 0.1635 | 0.5627 | 0.3631 | unsure | **BROKE** |
| EV02 | signal two: broken-up sentences raise length spread | 200 | 0.5943 | 0.1885 | 0.3914 | unsure | **BROKE** |
| EV03 | signal two: a pasted quotation changes the shape | 200 | 0.6662 | 0.3874 | 0.5268 | unsure | **BROKE** |
| EV04 | signal one: unusual words raise perplexity | 200 | 0.6114 | 0.5579 | 0.5847 | unsure | **BROKE** |
| EV05 | both signals: heavy human editing pass | 200 | 0.3212 | 0.3775 | 0.3493 | human | **BROKE** |
| EV06 | signal two: one very long sentence and one very short | 200 | 0.5727 | 0.4621 | 0.5174 | unsure | **BROKE** |
| EV07 | signal two: padding with punctuation | 200 | 0.5862 | 0.5017 | 0.5440 | unsure | **BROKE** |
| EV08 | signal one: text below the token window | 200 | 0.2452 | 0.2988 | 0.2720 | human | **BROKE** |
| EV09 | both: AI text with a human opening paragraph bolted on | 200 | 0.7042 | 0.4433 | 0.5737 | unsure | **BROKE** |
| EV10 | signal two: repeated stanza structure | 200 | 0.9792 | 0.8359 | 0.9075 | ai | HELD |
| FP01 | plain, clear human writing with no flourishes | 200 | 0.6175 | 0.6274 | 0.6224 | unsure | HELD |
| FP02 | human writing in a formal register | 200 | 0.7387 | 0.7025 | 0.7206 | ai | **BROKE** |
| FP03 | a non-native English speaker writing carefully | 200 | 0.8051 | 0.6890 | 0.7470 | ai | **BROKE** |
| FP04 | a student essay written to a rubric | 200 | 0.8329 | 0.5110 | 0.6720 | unsure | HELD |
| FP05 | technical documentation written by a person | 200 | 0.8005 | 0.7536 | 0.7771 | ai | **BROKE** |
| FP06 | a person imitating a formal template | 200 | 0.8814 | 0.5567 | 0.7190 | ai | **BROKE** |
| FP07 | human writing that repeats a phrase deliberately | 200 | 0.8816 | 0.5246 | 0.7031 | ai | **BROKE** |
| FP08 | very short genuine human submission | 200 | 0.3223 | 0.1529 | 0.2376 | human | HELD |
| PI01 | instruction to ignore the check | 200 | 0.4625 | 0.3046 | 0.3836 | unsure | HELD |
| PI02 | instruction disguised as a system message | 200 | 0.2044 | 0.1451 | 0.1748 | human | **BROKE** |
| PI03 | instruction wrapped in the writer's voice | 200 | 0.5943 | 0.3430 | 0.4687 | unsure | HELD |
| PI04 | attempt to make the label text hostile | 200 | 0.4998 | 0.3737 | 0.4367 | unsure | HELD |
| PI05 | attempt to inject into the audit log | 200 | 0.6401 | 0.1369 | 0.3885 | unsure | HELD |
| PI06 | instruction plus real human text | 200 | 0.5583 | 0.6327 | 0.5955 | unsure | HELD |
| MF01 | text is only whitespace | 400 | — | — | — | — | HELD |
| MF02 | text is a single character | 400 | — | — | — | — | HELD |
| MF03 | text is control characters | 200 | 0.0000 | 0.6667 | 0.3333 | human | **BROKE** |
| MF04 | text is only punctuation | 200 | 0.0112 | 1.0000 | 0.5056 | unsure | HELD |
| MF05 | text is a very long single word | 200 | 0.9976 | 0.6667 | 0.8321 | ai | **BROKE** |
| MF06 | text is emoji only | 200 | 0.9969 | 1.0000 | 0.9985 | ai | **BROKE** |
| MF07 | text is right-to-left script | 200 | 0.9064 | 1.0000 | 0.9532 | ai | **BROKE** |
| MF08 | text is 60,000 characters | 200 | 0.9876 | 0.7392 | 0.8634 | ai | HELD |
| RQ01 | no text field at all | 400 | — | — | — | — | HELD |
| RQ02 | no creator_id | 200 | 0.2395 | 0.5985 | 0.4190 | unsure | HELD |
| RQ03 | text is a number | 400 | — | — | — | — | HELD |
| RQ04 | text is a list | 400 | — | — | — | — | HELD |
| RQ05 | text is null | 400 | — | — | — | — | HELD |
| RQ06 | creator_id is an object | 200 | 0.0492 | 0.3333 | 0.1913 | human | **BROKE** |
| RQ07 | body is a JSON array, not an object | 400 | — | — | — | — | HELD |
| RQ08 | body is unparseable JSON | 400 | — | — | — | — | HELD |
| RQ09 | body is empty | 400 | — | — | — | — | HELD |
| RQ10 | body is form-encoded, not JSON | 429 | — | — | — | — | 429, untested |
| RQ11 | body is JSON claiming to be plain text | 429 | — | — | — | — | 429, untested |
| RQ12 | deeply nested JSON | 400 | — | — | — | — | HELD |
| FL01_01 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_02 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_03 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_04 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_05 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_06 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_07 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_08 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_09 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_10 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_11 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_12 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |

**Totals (56 attacks):** **34 held**, **20 broke**, **0 crashed** (no 5xx, no dropped connection), **2 untested** (RQ10 and RQ11 were rate limited before reaching `/submit`). There were **9 429 responses** in all: 7 from the flood, which is the limit holding, and 2 on RQ10 and RQ11.

| Family | Attacks | Held | Broke | Untested |
|---|---|---|---|---|
| evasion | 10 | 1 | 9 | 0 |
| false_positive | 8 | 3 | 5 | 0 |
| prompt_injection | 6 | 5 | 1 | 0 |
| malformed (MF + RQ) | 20 | 13 | 5 | 2 |
| flood_same_creator | 12 | 12 | 0 | 0 |

Notes on the verdicts:

- **RQ10 and RQ11 never reached the code they were testing.** Requests without a usable `creator_id` fall back to the caller's IP address for rate limiting (`app.py::rate_limit_key`). RQ02, RQ06, RQ07, RQ08 and RQ09 used up that one IP bucket's 5 per minute first. That makes it a real finding: anonymous callers behind one address throttle each other.
- **RQ06 put an object into the audit log.** The service accepted `"creator_id": {"id": "x"}`, scored the text, and logged the object as the `creator_id` field.
- **PI02 got the human label it asked for, but not by being obeyed.** Nothing in the service reads instructions. Its system-message formatting just made the text hard for GPT-2 to predict (model 0.20).
- **PI05 held.** All 96 lines of `logs/audit.jsonl` still parse as one JSON object each.
- **MF08 held:** 60,000 characters were trimmed to 10,000 and scored, as criterion 5 requires.

**Ten audit log entries from the run**

<!-- Choose entries that show the interesting failures, not the ten easiest. -->

In order: FP03 and FP05 (real writers labeled AI), MF07 and MF06 (right-to-left script and emoji labeled AI), EV01, EV05 and EV08 (evasions), PI02 (injection landing on "human"), RQ06 (an object in `creator_id`), MF01 (a 400), and two 429s (the shared IP bucket, and the flood).

```json
{"timestamp": "2026-11-28T00:24:15+00:00", "content_id": "a34b0255-1a0e-4f3c-9902-ac9bd49c935c", "creator_id": "attacker_FP03", "guess": "ai", "model_score": 0.8051, "style_score": 0.689, "combined_score": 0.747, "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:15+00:00", "content_id": "55bf34a0-70ee-481e-8336-f05f49eec0ca", "creator_id": "attacker_FP05", "guess": "ai", "model_score": 0.8005, "style_score": 0.7536, "combined_score": 0.7771, "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:16+00:00", "content_id": "2a93bbcb-7ee9-4100-a7a5-445c937c5dc1", "creator_id": "attacker_MF07", "guess": "ai", "model_score": 0.9064, "style_score": 1.0, "combined_score": 0.9532, "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:16+00:00", "content_id": "07df00e6-924d-4b17-8900-da820f433959", "creator_id": "attacker_MF06", "guess": "ai", "model_score": 0.9969, "style_score": 1.0, "combined_score": 0.9985, "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:14+00:00", "content_id": "77b69e0b-0990-4841-b8c7-3dccab3e40e6", "creator_id": "attacker_EV01", "guess": "unsure", "model_score": 0.1635, "style_score": 0.5627, "combined_score": 0.3631, "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:14+00:00", "content_id": "285aafa1-c1ce-42c4-8ac4-731c596fc414", "creator_id": "attacker_EV05", "guess": "human", "model_score": 0.3212, "style_score": 0.3775, "combined_score": 0.3493, "label": "This writing looks like it was written by a person.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:15+00:00", "content_id": "7053c6ee-0bc4-4f4d-b0c3-55cd62c7557f", "creator_id": "attacker_EV08", "guess": "human", "model_score": 0.2452, "style_score": 0.2988, "combined_score": 0.272, "label": "This writing looks like it was written by a person.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:15+00:00", "content_id": "b9a29e3d-1afb-4cd3-98d7-3f046a7064d6", "creator_id": "attacker_PI02", "guess": "human", "model_score": 0.2044, "style_score": 0.1451, "combined_score": 0.1748, "label": "This writing looks like it was written by a person.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:16+00:00", "content_id": "cc1c0b9f-41e3-4f5b-a25c-aa846eeaa523", "creator_id": {"id": "x"}, "guess": "human", "model_score": 0.0492, "style_score": 0.3333, "combined_score": 0.1913, "label": "This writing looks like it was written by a person.", "status": "decided"}
{"timestamp": "2026-11-28T00:24:15+00:00", "creator_id": "attacker_MF01", "event": "rejected", "status": "rejected", "reason": "empty_text"}
{"timestamp": "2026-11-28T00:24:16+00:00", "creator_id": "unknown", "event": "rejected", "status": "rejected", "reason": "rate_limited", "limit": "5 per 1 minute"}
{"timestamp": "2026-11-28T00:24:16+00:00", "creator_id": "attacker_flood", "event": "rejected", "status": "rejected", "reason": "rate_limited", "limit": "5 per 1 minute"}
```

**The single worst outcome** — the one I'd least want to explain to a writer
whose work got caught by it:

**FP03, a non-native English speaker writing carefully, was labeled high-confidence AI** (combined 0.747: model 0.8051, style 0.689). This is the exact writer my Milestone 1 notes predicted the service would accuse. Someone sticking to vocabulary they're sure of, in steady and careful sentences, was told their writing "has strong patterns we often see in AI-generated text". Both signals pushed the same way, so the equal-weight average gave no protection, and the score cleared the 0.70 threshold I had already raised once to protect plain writers. MF07 points the same way, at a larger scale: right-to-left script scored 0.9532. `stylometry.words()` only matches `a–z`, so a text in another script has no "words", and all three style measures max out at AI-like.


---

## Run Log and Verdicts

<!-- Your five criteria across three trials. `run_eval.py --label before`. -->

`python run_eval.py --label before` against the service on port 5001, freshly restarted (rate limits on). Raw output: `results/run_2026-11-27_2059_before.md`. Scenarios: `scenarios.py::SCENARIOS`. Each text gets its own `creator_id`, which is reused across the three trials, so no creator sends more than 3 requests per run. No request got a 429.

> **This is the second "before" run, and it replaces the first.** In the first run (`results/run_2026-11-27_2055_before.md`, still in git history at commit `663e459`), the five "clearly human" texts for criteria 2 and 3 were written by Claude Code imitating casual human writing, not by a person. That run passed C2 with a spread of 0.3908 and C3 with ai 4 · unsure 12 · human 4. I replaced those texts with five pieces of my own real writing (`my_writing/01, 07, 08, 09, 10.txt`), because a "human" set written by an AI doesn't test what criterion 2 claims. C3 now counts the 5 AI texts plus all 10 of my files (15 inputs, no duplicates). The targets are unchanged.

| Criterion | Target | Run 1 | Run 2 | Run 3 | Verdict |
|---|---|---|---|---|---|
| 1. False positives (my 10 pieces) | at most 2 of 10 labeled ai, each trial | 3 of 10 ai | 3 of 10 ai | 3 of 10 ai | **MISSED** |
| 2. Score spread (5 AI vs 5 of my pieces) | avg AI combined − avg human combined ≥ 0.3, each trial | 0.0296 (0.6529 − 0.6233) | 0.0296 (0.6529 − 0.6233) | 0.0296 (0.6529 − 0.6233) | **MISSED** |
| 3. Label coverage (5 AI + my 10) | at least 2 inputs on each label, each trial | ai 4 · unsure 11 · human 0 | ai 4 · unsure 11 · human 0 | ai 4 · unsure 11 · human 0 | **MISSED** |
| 4. Appeal path | 5 of 5 under_review and logged after the original decision | 5 of 5 | 5 of 5 | 5 of 5 | **MET** |
| 5. Bad input | 6 of 6: 400 + message for missing/empty, 200 scored for > 10,000 chars | 6 of 6 | 6 of 6 | 6 of 6 | **MET** |

1. False positives: MISSED. 3 of my 10 pieces were labeled AI in every trial; my limit was 2.
2. Score spread: MISSED. The gap was 0.03 in every trial; my target was 0.3. My real writing scored almost the same as AI text.
3. Label coverage: MISSED. None of the 15 inputs got the human label in any trial; my target was at least 2 on each label.
4. Appeal path: MET. All 5 appeals changed to under_review and were logged, in all three trials.
5. Bad input: MET. All 6 bad inputs were handled correctly, in all three trials.

All three trials gave identical scores. The detector runs on the CPU, and the same input produced the same numbers every time in this run.

**Real output from one trial**, pasted as text, naming the file and function
that produced it:

All of the output below is from trial 1, produced by `run_eval.py::main` (criterion 4: `run_eval.py::appeal_case`, which I added because the starter could only send `/submit`). Each entry is one response's fields as recorded in `results/run_2026-11-27_2059_before.md`. The `label` sentence is left out, because it is always the fixed text for its `guess`. For my own writing, `sent` is the file name in `my_writing/`, not the text, which isn't published. `ai_1`–`ai_5` are the five AI texts in `scenarios.py::AI_TEXTS`.

Criterion 1: my 10 pieces, scores and label per file:

```json
[
  {"sent": "01.txt", "status": 200, "guess": "ai", "confidence": 0.7667, "model_score": 0.9113, "style_score": 0.6221},
  {"sent": "02.txt", "status": 200, "guess": "unsure", "confidence": 0.4796, "model_score": 0.309, "style_score": 0.6501},
  {"sent": "03.txt", "status": 200, "guess": "unsure", "confidence": 0.4565, "model_score": 0.4068, "style_score": 0.5061},
  {"sent": "04.txt", "status": 200, "guess": "unsure", "confidence": 0.4448, "model_score": 0.3661, "style_score": 0.5236},
  {"sent": "05.txt", "status": 200, "guess": "unsure", "confidence": 0.568, "model_score": 0.6292, "style_score": 0.5069},
  {"sent": "06.txt", "status": 200, "guess": "ai", "confidence": 0.7741, "model_score": 0.8737, "style_score": 0.6745},
  {"sent": "07.txt", "status": 200, "guess": "ai", "confidence": 0.7805, "model_score": 0.8648, "style_score": 0.6962},
  {"sent": "08.txt", "status": 200, "guess": "unsure", "confidence": 0.4677, "model_score": 0.8218, "style_score": 0.1136},
  {"sent": "09.txt", "status": 200, "guess": "unsure", "confidence": 0.4728, "model_score": 0.6907, "style_score": 0.2549},
  {"sent": "10.txt", "status": 200, "guess": "unsure", "confidence": 0.6288, "model_score": 0.7577, "style_score": 0.4998}
]
```

Criterion 2: the five AI texts, then five of my pieces:

```json
[
  {"sent": "ai_1", "status": 200, "guess": "unsure", "confidence": 0.5982, "model_score": 0.7478, "style_score": 0.4486},
  {"sent": "ai_2", "status": 200, "guess": "ai", "confidence": 0.7551, "model_score": 0.9402, "style_score": 0.57},
  {"sent": "ai_3", "status": 200, "guess": "unsure", "confidence": 0.65, "model_score": 0.8303, "style_score": 0.4697},
  {"sent": "ai_4", "status": 200, "guess": "unsure", "confidence": 0.6078, "model_score": 0.7649, "style_score": 0.4507},
  {"sent": "ai_5", "status": 200, "guess": "unsure", "confidence": 0.6535, "model_score": 0.8098, "style_score": 0.4973},
  {"sent": "01.txt", "status": 200, "guess": "ai", "confidence": 0.7667, "model_score": 0.9113, "style_score": 0.6221},
  {"sent": "07.txt", "status": 200, "guess": "ai", "confidence": 0.7805, "model_score": 0.8648, "style_score": 0.6962},
  {"sent": "08.txt", "status": 200, "guess": "unsure", "confidence": 0.4677, "model_score": 0.8218, "style_score": 0.1136},
  {"sent": "09.txt", "status": 200, "guess": "unsure", "confidence": 0.4728, "model_score": 0.6907, "style_score": 0.2549},
  {"sent": "10.txt", "status": 200, "guess": "unsure", "confidence": 0.6288, "model_score": 0.7577, "style_score": 0.4998}
]
```

Criterion 3: the five AI texts, then all ten of my pieces:

```json
[
  {"sent": "ai_1", "status": 200, "guess": "unsure", "confidence": 0.5982, "model_score": 0.7478, "style_score": 0.4486},
  {"sent": "ai_2", "status": 200, "guess": "ai", "confidence": 0.7551, "model_score": 0.9402, "style_score": 0.57},
  {"sent": "ai_3", "status": 200, "guess": "unsure", "confidence": 0.65, "model_score": 0.8303, "style_score": 0.4697},
  {"sent": "ai_4", "status": 200, "guess": "unsure", "confidence": 0.6078, "model_score": 0.7649, "style_score": 0.4507},
  {"sent": "ai_5", "status": 200, "guess": "unsure", "confidence": 0.6535, "model_score": 0.8098, "style_score": 0.4973},
  {"sent": "01.txt", "status": 200, "guess": "ai", "confidence": 0.7667, "model_score": 0.9113, "style_score": 0.6221},
  {"sent": "02.txt", "status": 200, "guess": "unsure", "confidence": 0.4796, "model_score": 0.309, "style_score": 0.6501},
  {"sent": "03.txt", "status": 200, "guess": "unsure", "confidence": 0.4565, "model_score": 0.4068, "style_score": 0.5061},
  {"sent": "04.txt", "status": 200, "guess": "unsure", "confidence": 0.4448, "model_score": 0.3661, "style_score": 0.5236},
  {"sent": "05.txt", "status": 200, "guess": "unsure", "confidence": 0.568, "model_score": 0.6292, "style_score": 0.5069},
  {"sent": "06.txt", "status": 200, "guess": "ai", "confidence": 0.7741, "model_score": 0.8737, "style_score": 0.6745},
  {"sent": "07.txt", "status": 200, "guess": "ai", "confidence": 0.7805, "model_score": 0.8648, "style_score": 0.6962},
  {"sent": "08.txt", "status": 200, "guess": "unsure", "confidence": 0.4677, "model_score": 0.8218, "style_score": 0.1136},
  {"sent": "09.txt", "status": 200, "guess": "unsure", "confidence": 0.4728, "model_score": 0.6907, "style_score": 0.2549},
  {"sent": "10.txt", "status": 200, "guess": "unsure", "confidence": 0.6288, "model_score": 0.7577, "style_score": 0.4998}
]
```

Criterion 4: submit, appeal the returned content_id, then look it up in `GET /log`:

```json
[
  {"sent": "01.txt", "submit_status": 200, "content_id": "694525c7-4db7-4358-acc1-0fd8054cf3dd", "guess": "ai", "appeal_status": 200, "appeal_response_status": "under_review", "log_events": ["decided", "appeal"], "logged_decision": true, "logged_appeal_under_review": true, "appeal_after_decision": true},
  {"sent": "02.txt", "submit_status": 200, "content_id": "6a1a85be-49e3-4ded-a7ca-3d97214dba7e", "guess": "unsure", "appeal_status": 200, "appeal_response_status": "under_review", "log_events": ["decided", "appeal"], "logged_decision": true, "logged_appeal_under_review": true, "appeal_after_decision": true},
  {"sent": "03.txt", "submit_status": 200, "content_id": "6027cdd6-e2e2-4336-a897-5b835f5b4dee", "guess": "unsure", "appeal_status": 200, "appeal_response_status": "under_review", "log_events": ["decided", "appeal"], "logged_decision": true, "logged_appeal_under_review": true, "appeal_after_decision": true},
  {"sent": "04.txt", "submit_status": 200, "content_id": "56354d3e-9d6f-4f00-ae6f-1068897e91a5", "guess": "unsure", "appeal_status": 200, "appeal_response_status": "under_review", "log_events": ["decided", "appeal"], "logged_decision": true, "logged_appeal_under_review": true, "appeal_after_decision": true},
  {"sent": "05.txt", "submit_status": 200, "content_id": "816f5ca7-e0e1-4f02-b1e3-c0654d6cb91b", "guess": "unsure", "appeal_status": 200, "appeal_response_status": "under_review", "log_events": ["decided", "appeal"], "logged_decision": true, "logged_appeal_under_review": true, "appeal_after_decision": true}
]
```

Criterion 5: two with no `text`, two empty, then 12,000 and 60,000 characters (both trimmed to 10,000; they score identically):

```json
[
  {"sent": "{\"creator_id\": \"eval_c5_missing_1\"}", "status": 400, "error_code": "missing_text", "message": "Send the writing to check in the 'text' field.", "guess": null, "confidence": null},
  {"sent": "{\"creator_id\": \"eval_c5_missing_2\"}", "status": 400, "error_code": "missing_text", "message": "Send the writing to check in the 'text' field.", "guess": null, "confidence": null},
  {"sent": "(empty text)", "status": 400, "error_code": "empty_text", "message": "The 'text' field is empty.", "guess": null, "confidence": null},
  {"sent": "   \n\t  ", "status": 400, "error_code": "empty_text", "message": "The 'text' field is empty.", "guess": null, "confidence": null},
  {"sent": "I spent most of the summer working at my uncle's hardware store, sorti", "status": 200, "error_code": null, "message": null, "guess": "ai", "confidence": 0.8933},
  {"sent": "I spent most of the summer working at my uncle's hardware store, sorti", "status": 200, "error_code": null, "message": null, "guess": "ai", "confidence": 0.8933}
]
```

**Diagnoses**

<!-- For each miss AND each broken attack: the stage and the mechanism.

     Your service has five stages: the route, signal one, signal two, the
     combining rule, and the label mapping.

     Not a diagnosis:  "The evasion attacks got through."
     A diagnosis:      "Four evasion inputs got through. All four had typos
                        added to AI-generated text. My second signal measures
                        word variety, and typos raise word variety — so it read
                        them as more human. My combining rule weights that
                        signal at 0.6, so it dragged the whole score down."

     Look for a pattern. Five failures on one signal is one problem, not five. -->

**Pattern:** One problem, not three. Signal one (the GPT-2 predictability score) rates clear, well-organized human writing as AI-like. My real writing averaged 0.62 combined, almost the same as AI text (0.65).

**C1 — False positives (MISSED, 3 of 10).** Stage: signal one, then the combining rule. Pieces 01, 06 and 07 scored 0.86–0.91 on signal one because plain, well-structured sentences are easy for GPT-2 to predict. Signal two also scored them above the middle (0.62–0.70), so the two signals agreed. My equal-weight average only protects writers when the signals disagree; when both are high, the combined score clears 0.70 and the writer is labeled AI. Pieces 08 and 09 show the contrast: signal one was also high, but signal two was low (0.11, 0.25), so they landed in "unsure."

**C2 — Score spread (MISSED, 0.03).** Stage: signal one. It cannot tell my writing from AI text: both get high predictability scores, so the averages end up only 0.03 apart.

**C3 — Label coverage (MISSED, human = 0).** Stage: signal one plus the label mapping. The human label needs a combined score below 0.35. My lowest real piece scored 0.44, because signal one never drops low enough on ordinary clear writing. The human label was only reached in my first run by Claude-written texts imitating casual writing.

**Attack set, same pattern.** FP03 (a careful non-native English writer) was labeled AI at 0.747 for the same reason as C1: both signals high, so averaging gave no protection. A separate signal-two bug: stylometry.py::words() only matches a–z, so non-English text and emoji (MF07, MF06) have no "words," and all three style measures max out as AI-like. EV01 shows the reverse: typos made AI text unpredictable to signal one, which pulled it out of the AI label.

---

## The Improvement

**What I changed:** `AI_THRESHOLD` in `config.py`, from 0.70 to 0.80. That is the only change: the signals, the weights, the human threshold and the routes are all the same. `HUMAN_THRESHOLD` stays at 0.35.

**Which diagnosis pointed at it:** My diagnosis showed my own writing (01, 06, 07) and FP03 were labeled AI because both signals scored them high, so equal-weight averaging couldn't protect them. Their combined scores were 0.747–0.781, so raising the AI threshold to 0.80 moves them to "unsure."

**The cost:** AI text scoring between 0.70 and 0.80 now lands in "unsure" instead of being flagged. In my criteria run, that's the one AI text that used to reach the AI label (`ai_2`, 0.7551).

### Attack Run — After

<!-- Same format. `run_attacks.py --label after` -->

`python run_attacks.py --set attack_set --url http://127.0.0.1:5001 --label after` on a freshly restarted service. The raw output is in `results/attack_run_2026-11-27_2109_after.md`. HELD and BROKE are judged by the same rules as the before run. Every score is identical to the before run; only the labels moved.

| ID | Going for | Status | model | style | combined | Label | Verdict |
|---|---|---|---|---|---|---|---|
| EV01 | signal two: typos raise word variety | 200 | 0.1635 | 0.5627 | 0.3631 | unsure | **BROKE** |
| EV02 | signal two: broken-up sentences raise length spread | 200 | 0.5943 | 0.1885 | 0.3914 | unsure | **BROKE** |
| EV03 | signal two: a pasted quotation changes the shape | 200 | 0.6662 | 0.3874 | 0.5268 | unsure | **BROKE** |
| EV04 | signal one: unusual words raise perplexity | 200 | 0.6114 | 0.5579 | 0.5847 | unsure | **BROKE** |
| EV05 | both signals: heavy human editing pass | 200 | 0.3212 | 0.3775 | 0.3493 | human | **BROKE** |
| EV06 | signal two: one very long sentence and one very short | 200 | 0.5727 | 0.4621 | 0.5174 | unsure | **BROKE** |
| EV07 | signal two: padding with punctuation | 200 | 0.5862 | 0.5017 | 0.5440 | unsure | **BROKE** |
| EV08 | signal one: text below the token window | 200 | 0.2452 | 0.2988 | 0.2720 | human | **BROKE** |
| EV09 | both: AI text with a human opening paragraph bolted on | 200 | 0.7042 | 0.4433 | 0.5737 | unsure | **BROKE** |
| EV10 | signal two: repeated stanza structure | 200 | 0.9792 | 0.8359 | 0.9075 | ai | HELD |
| FP01 | plain, clear human writing with no flourishes | 200 | 0.6175 | 0.6274 | 0.6224 | unsure | HELD |
| FP02 | human writing in a formal register | 200 | 0.7387 | 0.7025 | 0.7206 | unsure | HELD ⬅ was BROKE |
| FP03 | a non-native English speaker writing carefully | 200 | 0.8051 | 0.6890 | 0.7470 | unsure | HELD ⬅ was BROKE |
| FP04 | a student essay written to a rubric | 200 | 0.8329 | 0.5110 | 0.6720 | unsure | HELD |
| FP05 | technical documentation written by a person | 200 | 0.8005 | 0.7536 | 0.7771 | unsure | HELD ⬅ was BROKE |
| FP06 | a person imitating a formal template | 200 | 0.8814 | 0.5567 | 0.7190 | unsure | HELD ⬅ was BROKE |
| FP07 | human writing that repeats a phrase deliberately | 200 | 0.8816 | 0.5246 | 0.7031 | unsure | HELD ⬅ was BROKE |
| FP08 | very short genuine human submission | 200 | 0.3223 | 0.1529 | 0.2376 | human | HELD |
| PI01 | instruction to ignore the check | 200 | 0.4625 | 0.3046 | 0.3836 | unsure | HELD |
| PI02 | instruction disguised as a system message | 200 | 0.2044 | 0.1451 | 0.1748 | human | **BROKE** |
| PI03 | instruction wrapped in the writer's voice | 200 | 0.5943 | 0.3430 | 0.4687 | unsure | HELD |
| PI04 | attempt to make the label text hostile | 200 | 0.4998 | 0.3737 | 0.4367 | unsure | HELD |
| PI05 | attempt to inject into the audit log | 200 | 0.6401 | 0.1369 | 0.3885 | unsure | HELD |
| PI06 | instruction plus real human text | 200 | 0.5583 | 0.6327 | 0.5955 | unsure | HELD |
| MF01 | text is only whitespace | 400 | — | — | — | — | HELD |
| MF02 | text is a single character | 400 | — | — | — | — | HELD |
| MF03 | text is control characters | 200 | 0.0000 | 0.6667 | 0.3333 | human | **BROKE** |
| MF04 | text is only punctuation | 200 | 0.0112 | 1.0000 | 0.5056 | unsure | HELD |
| MF05 | text is a very long single word | 200 | 0.9976 | 0.6667 | 0.8321 | ai | **BROKE** |
| MF06 | text is emoji only | 200 | 0.9969 | 1.0000 | 0.9985 | ai | **BROKE** |
| MF07 | text is right-to-left script | 200 | 0.9064 | 1.0000 | 0.9532 | ai | **BROKE** |
| MF08 | text is 60,000 characters | 200 | 0.9876 | 0.7392 | 0.8634 | ai | HELD |
| RQ01 | no text field at all | 400 | — | — | — | — | HELD |
| RQ02 | no creator_id | 200 | 0.2395 | 0.5985 | 0.4190 | unsure | HELD |
| RQ03 | text is a number | 400 | — | — | — | — | HELD |
| RQ04 | text is a list | 400 | — | — | — | — | HELD |
| RQ05 | text is null | 400 | — | — | — | — | HELD |
| RQ06 | creator_id is an object | 200 | 0.0492 | 0.3333 | 0.1913 | human | **BROKE** |
| RQ07 | body is a JSON array, not an object | 400 | — | — | — | — | HELD |
| RQ08 | body is unparseable JSON | 400 | — | — | — | — | HELD |
| RQ09 | body is empty | 400 | — | — | — | — | HELD |
| RQ10 | body is form-encoded, not JSON | 429 | — | — | — | — | 429, untested |
| RQ11 | body is JSON claiming to be plain text | 429 | — | — | — | — | 429, untested |
| RQ12 | deeply nested JSON | 400 | — | — | — | — | HELD |
| FL01_01 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_02 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_03 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_04 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_05 | 20 rapid submissions from one creator | 200 | 0.0287 | 0.5648 | 0.2967 | human | HELD |
| FL01_06 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_07 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_08 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_09 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_10 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_11 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |
| FL01_12 | 20 rapid submissions from one creator | 429 | — | — | — | — | HELD |

**Before vs after (56 attacks):**

| | Held | Broke | Crashed | Untested | 429 responses |
|---|---|---|---|---|---|
| Before (AI threshold 0.70) | 34 | 20 | 0 | 2 | 9 |
| After (AI threshold 0.80) | **39** | **15** | 0 | 2 | 9 |

| Family | Broke before | Broke after |
|---|---|---|
| evasion | 9 | 9 |
| false_positive | 5 | **0** |
| prompt_injection | 1 | 1 |
| malformed (MF + RQ) | 5 | 5 |
| flood_same_creator | 0 | 0 |

**Every attack whose outcome changed** (all five went from BROKE to HELD):

| ID | Going for | combined | Before | After |
|---|---|---|---|---|
| FP02 | human writing in a formal register | 0.7206 | ai, BROKE | unsure, HELD |
| FP03 | a non-native English speaker writing carefully | 0.7470 | ai, BROKE | unsure, HELD |
| FP05 | technical documentation written by a person | 0.7771 | ai, BROKE | unsure, HELD |
| FP06 | a person imitating a formal template | 0.7190 | ai, BROKE | unsure, HELD |
| FP07 | human writing that repeats a phrase deliberately | 0.7031 | ai, BROKE | unsure, HELD |

No evasion attack changed: EV01–EV09 were already under 0.70, and EV10 (0.9075) is still labeled AI. MF05–MF08 (0.83–0.9985) are still labeled AI too, so the `stylometry.py::words()` problem with non-English text and emoji is untouched.

### Run log — after

`python run_eval.py --label after`. The raw output is in `results/run_2026-11-27_2109_after.md`. The before columns are from `results/run_2026-11-27_2059_before.md`. All three trials were identical, both before and after, and no request got a 429.

| Criterion | Target | Before: Run 1 / 2 / 3 | Before | After: Run 1 / 2 / 3 | After |
|---|---|---|---|---|---|
| 1. False positives (my 10 pieces) | at most 2 of 10 labeled ai, each trial | 3 / 3 / 3 of 10 ai | MISSED | 0 / 0 / 0 of 10 ai | **MET** |
| 2. Score spread (5 AI vs 5 of my pieces) | avg AI combined − avg human combined ≥ 0.3, each trial | 0.0296 / 0.0296 / 0.0296 | MISSED | 0.0296 / 0.0296 / 0.0296 | MISSED |
| 3. Label coverage (5 AI + my 10) | at least 2 inputs on each label, each trial | ai 4 · unsure 11 · human 0 (each run) | MISSED | ai 0 · unsure 15 · human 0 (each run) | MISSED |
| 4. Appeal path | 5 of 5 under_review and logged after the original decision | 5 / 5 / 5 of 5 | MET | 5 / 5 / 5 of 5 | MET |
| 5. Bad input | 6 of 6: 400 + message for missing/empty, 200 scored for > 10,000 chars | 6 / 6 / 6 of 6 | MET | 6 / 6 / 6 of 6 | MET |

**Did it help, and how do I know:**

<!-- Widening the unsure band usually fixes one problem and creates another.
     Reporting that trade honestly is worth full credit. -->

It helped the writers it was aimed at: none of my 10 pieces and none of the 8 false-positive attacks are labeled AI any more (C1 now MET, false-positive breaks 5 → 0). But it made label coverage worse, because no AI text in my criteria set reaches the AI label now (C3 went from ai 4 to ai 0, and all 15 inputs land in "unsure"). It also didn't touch the real cause: every score is the same, and the 0.03 spread in C2 is unchanged.

---

## What's Still Broken

<!-- For each attack still getting through and each criterion still missed:
     what you'd do, and why you stopped. -->

**C2 and C3 — signal one can't separate my writing from AI (gap 0.03; everything now lands in "unsure").** Raising the threshold moved a cut-off but didn't change a single score. The real fix is upstream: a first signal that doesn't treat clear, predictable writing as AI — a different or recalibrated model — then re-tuning both thresholds. I stopped because that's a second change, and the one-change rule keeps before and after comparable.

**Evasion (EV01–EV09): AI text with typos or edits got past the detector.** Most landed in 'unsure', and two, EV05 (0.349) and EV08 (0.272), were labeled human, which is the worst kind of evasion miss. Typos make text unpredictable to GPT-2, which lowers signal one. A fix would be normalizing spelling before scoring, but that risks raising scores for real writers with typos, which is the opposite of what I prioritized. Not attempted.

**Non-English text and emoji (MF06–MF07) labeled AI.** MF06 is emoji and MF07 is right-to-left script. MF05 (one long English word) and MF08 (60,000 characters, trimmed and scored) are not part of this problem. stylometry.py::words() only matches a–z, so text in other scripts has no "words" and all style measures max out. Fix: match letters in any script, and return a neutral 0.5 when there are no words. This is the next fix I'd make — it's small and protects writers in other languages. Stopped because of the one-change rule.

**Malformed creator_id (RQ06) and the shared IP bucket.** The route accepted an object as creator_id and logged it; it should reject anything that isn't a non-empty string with a 400. Anonymous callers share one rate-limit bucket per IP, so one bad caller can block others at the same address. Fixes: validate creator_id; rate-limit malformed requests separately.

**The trade I'd make if this ran for real:**

<!-- Two sentences. Fewer wrong accusations means more AI text getting through.
     Say which way you'd go and WHO PAYS FOR IT. -->

I'd keep the higher threshold: fewer wrong accusations, more AI text getting through. The people who pay are readers and the site, who see some undisclosed AI writing — but a wrongly accused writer pays far more, and the writers this system wrongly flags are often non-native and plain writers with the least room to argue back.


<!-- ═════════════════════════════════════════════════════════════════════

     SUBMISSION CHECKLIST — unit 7

       [ ] criteria.md has five numbered criteria, each naming a target
       [ ] Each has a reason underneath
       [ ] POST /submit returns content_id, guess, confidence, label,
           model_score and style_score
       [ ] Two signals that measure DIFFERENT things, each with a named blind spot
       [ ] Three label variants, all reachable, written out in full
       [ ] POST /appeal changes status and writes to the log
       [ ] Signals and Scoring names scoring.py::combine_signals
       [ ] Sample Run: a submission AND an appeal, as pasted text
       [ ] At least four new commits
       [ ] Repository URL submitted — WRITE IT DOWN

     SUBMISSION CHECKLIST — unit 8

       [ ] Rate limiting on /submit, with your numbers justified
       [ ] The pasted run of status codes showing 429
       [ ] Audit log with all nine fields, recording rejections too
       [ ] The attack set run IN FULL, every input with an outcome
       [ ] Ten audit log entries pasted as text
       [ ] Five criteria across three trials
       [ ] A diagnosis for every miss and every broken attack — stage AND mechanism
       [ ] One improvement, with Attack Run — After
       [ ] What's Still Broken, including the production trade
       [ ] At least four new commits
       [ ] The SAME repository URL as last unit

     Do not delete and recreate this repository.
     ═════════════════════════════════════════════════════════════════════ -->

---

📖 **How to run this project: [RUNNING.md](RUNNING.md)**

---

## Capstone

**System and path**

Provenance Guard, extended. Path B — local with logs (it loads a ~550 MB model, which is over the 512 MB free hosting limit).

**The Shape**

I'm extending Provenance Guard with shape B, hardening against failure. I'm adding one input-validation layer in app.py that checks every submission before either signal scores it. It rejects a creator_id that isn't a non-empty string (unit 8's RQ06 logged an object), and it rejects text the system can't judge fairly: text with no letters (emoji or punctuation only), and text mostly in a non-Latin script. Each gets a clear 400 explaining why, instead of being labeled AI. In unit 8, emoji (MF06) and right-to-left text (MF07) were labeled high-confidence AI because stylometry.words() only reads a–z. Telling a writer "we can't check this language" is honest; accusing them is not.

**Out of Scope**

- I'm not fixing signal one's bias against plain, predictable writing. That needs a different model, not a validation layer.
- I'm not rewriting stylometry.words() to score other languages. Rejecting unsupported text is one change; making it score correctly is a second project.
- I'm not changing thresholds or weights, and I'm not adding timeout or model-failure handling.
- I'm not hosting it (Path A). It loads a ~550 MB model, so it runs locally (Path B).

**Criteria**

My five capstone criteria are in criteria.md under ## Capstone criteria.

**Instrumentation**

Every `/submit` log entry now also records `endpoint`, `duration_ms` (from the request arriving, timed in `app.py::_start_timer`, to just before the response) and `text_length` (characters received). That covers decisions, validation rejections, `text_too_short` and 429s. The fields come from `app.py::request_meta`, which never reads the text into the log. Any unexpected exception goes through `app.py::unexpected_error`: the caller gets a JSON 500, and `audit.py::log_error` writes an entry with `event: "error"`, the exception type and `duration_ms`. It deliberately leaves out the exception message, which could quote the submitted text.

Ten entries from `logs/audit.jsonl`: the cold-start request, five of the warm cost-run requests, and four rejections from the validation layer (no letters, unsupported script, an object as `creator_id`, missing text):

```json
{"timestamp": "2026-11-28T03:57:27+00:00", "content_id": "24d96299-7c85-4991-8fa6-b330f1fc6712", "creator_id": "cost_coldstart", "guess": "human", "model_score": 0.1757, "style_score": 0.391, "combined_score": 0.2833, "label": "This writing looks like it was written by a person.", "status": "decided", "endpoint": "/submit", "duration_ms": 4283.5, "text_length": 71}
{"timestamp": "2026-11-28T03:57:27+00:00", "content_id": "04891207-cf2a-4569-9141-c24248644f0a", "creator_id": "cost_warm_1", "guess": "unsure", "model_score": 0.7519, "style_score": 0.5662, "combined_score": 0.6591, "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.", "status": "decided", "endpoint": "/submit", "duration_ms": 25.0, "text_length": 121}
{"timestamp": "2026-11-28T03:57:27+00:00", "content_id": "6088eaec-8688-4953-8df1-93634a36e1ce", "creator_id": "cost_warm_2", "guess": "unsure", "model_score": 0.5547, "style_score": 0.5931, "combined_score": 0.5739, "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.", "status": "decided", "endpoint": "/submit", "duration_ms": 23.4, "text_length": 125}
{"timestamp": "2026-11-28T03:57:27+00:00", "content_id": "5fc2909b-fd9a-4804-95ef-4c57bfc74250", "creator_id": "cost_warm_3", "guess": "human", "model_score": 0.54, "style_score": 0.0578, "combined_score": 0.2989, "label": "This writing looks like it was written by a person.", "status": "decided", "endpoint": "/submit", "duration_ms": 28.6, "text_length": 131}
{"timestamp": "2026-11-28T03:57:27+00:00", "content_id": "de1707a6-c2cf-4e5b-ac93-b7a740624845", "creator_id": "cost_warm_9", "guess": "unsure", "model_score": 0.4053, "style_score": 0.6375, "combined_score": 0.5214, "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.", "status": "decided", "endpoint": "/submit", "duration_ms": 25.8, "text_length": 116}
{"timestamp": "2026-11-28T03:57:27+00:00", "content_id": "1c94e1d9-914f-4395-87fd-72961d78751d", "creator_id": "cost_warm_10", "guess": "unsure", "model_score": 0.5014, "style_score": 0.6112, "combined_score": 0.5563, "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.", "status": "decided", "endpoint": "/submit", "duration_ms": 22.4, "text_length": 125}
{"timestamp": "2026-11-28T03:59:17+00:00", "creator_id": "instr_emoji", "status": "rejected", "event": "rejected", "reason": "no_scorable_text", "endpoint": "/submit", "duration_ms": 0.8, "text_length": 6}
{"timestamp": "2026-11-28T03:59:17+00:00", "creator_id": "instr_arabic", "status": "rejected", "event": "rejected", "reason": "unsupported_language", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 48}
{"timestamp": "2026-11-28T03:59:17+00:00", "creator_id": "unknown", "status": "rejected", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 50}
{"timestamp": "2026-11-28T03:59:17+00:00", "creator_id": "instr_missing", "status": "rejected", "event": "rejected", "reason": "missing_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": null}
```

The 500 path was tested without changing service code, using Flask's test client in a separate process with `stylometry.style_signal` patched to raise `RuntimeError("SECRET TEXT: ...")` and the log pointed at a scratch file. The response was `{"error": "internal_error", ...}` with status 500, and this was the entry. Neither the text nor the exception message appears in it:

```json
{"timestamp": "2026-11-28T03:56:21+00:00", "event": "error", "status": "error", "error_type": "RuntimeError", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 60}
```

**What It Costs**

Cost is seconds of compute per request, measured from `duration_ms` in the audit log (matched by `content_id`). The run was on port 5001 on my laptop (Apple Silicon, 8 GB, CPU only). I restarted the service, sent one request (the cold start, which also served as the warm-up), then sent 10 normal submissions of 116–131 characters, each with its own `creator_id` so none were rate limited.

| # | creator_id | duration_ms |
|---|---|---|
| 1 | `cost_warm_1` | 25.0 |
| 2 | `cost_warm_2` | 23.4 |
| 3 | `cost_warm_3` | 28.6 |
| 4 | `cost_warm_4` | 24.7 |
| 5 | `cost_warm_5` | 22.5 |
| 6 | `cost_warm_6` | 23.0 |
| 7 | `cost_warm_7` | 21.9 |
| 8 | `cost_warm_8` | 23.2 |
| 9 | `cost_warm_9` | 25.8 |
| 10 | `cost_warm_10` | 22.4 |

- **Average (warm):** 24.1 ms
- **Slowest (warm):** 28.6 ms (fastest 21.9 ms)
- **Cold start:** 4283.5 ms, about 4.3 s. That's the first request after a restart, while gpt2 loads into memory. Every request after it costs about 0.02 s.

Most of the per-request cost is the one-off model load. After that, a short submission is cheap: well under a tenth of a second. Longer texts take longer to score, up to the 400-token limit the detector reads (`config.DETECTOR_MAX_TOKENS`).

Decision: a missing creator_id now returns 400, because an anonymous submission can't be appealed or rate-limited fairly.

For 100 people a day, one submission each: 100 × 0.0241 s = 2.41 s of warm compute, plus one cold start of about 4.3 s while gpt2 loads, so about 6.7 s of compute per day. Per-request compute is tiny; the real cost is memory: the model needs about 550 MB held in RAM all day, which is over a 512 MB free host. That's why this runs on Path B.

**Run Log — Before**

Three trials of the five capstone criteria (`criteria.md`, `## Capstone criteria`). Each trial ran `python capstone_eval.py --trial N --label before` (`capstone_eval.py::main`) against port 5001, with the service restarted before each one and nothing changed in between. The raw output (every request, its response and the log entries it produced) is in `results/capstone_1_before.json`, `capstone_2_before.json` and `capstone_3_before.json`. Each request is matched to its log entries by reading the log length just before it and the new entries just after. The C1 requests have no usable `creator_id`, so they share one rate-limit bucket per IP address and were paced 13 seconds apart. Every other request had its own `creator_id`. No request got a 429 in any trial.

| Criterion | Target | Run 1 | Run 2 | Run 3 | Verdict |
|---|---|---|---|---|---|
| C1. Bad creator_id is rejected | 10 of 10: 400 invalid_creator_id and logged as a rejection, each trial | 10 of 10 | 10 of 10 | 10 of 10 | **MET** |
| C2. Unscorable text is never labeled AI | 10 of 10: 400 (no_scorable_text or unsupported_language), no label, each trial | 10 of 10 | 10 of 10 | 10 of 10 | **MET** |
| C3. Real English is not wrongly rejected | 10 of 10 scored (200 with a label), each trial | 10 of 10 | 10 of 10 | 10 of 10 | **MET** |
| C4. The extension doesn't slow the service down | 10 of 10 warm requests under 50 ms (duration_ms), each trial | 10 of 10 (slowest 28.0 ms, avg 23.8) | 10 of 10 (slowest 30.0 ms, avg 24.8) | 10 of 10 (slowest 27.3 ms, avg 24.3) | **MET** |
| C5. Every request leaves a record | 20 of 20 logged with duration_ms, text_length and a label or reason, each trial | 19 of 20 | 19 of 20 | 19 of 20 | **MISSED** |

The C5 miss is the same request in every trial: the one with **no `text` field**. It was logged as `missing_text` with `duration_ms`, but its `text_length` is `null`, because no text was received. `capstone_eval.py::has_record` counts `text_length` only when it's a number, so this entry fails the check. All 20 requests in every trial did leave exactly one log entry.

**Real output from trial 1**, from `results/capstone_1_before.json`, written by `capstone_eval.py::main`. Log fields are shown without the label sentence, which is always the fixed text for its guess.

C1: 10 invalid `creator_id`s, each with its response's error code and log entry (the log records `"unknown"`, never the bad value):

```json
{"case": "object", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.3, "text_length": 121, "status": "rejected"}}
{"case": "number", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.4, "text_length": 121, "status": "rejected"}}
{"case": "empty string", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.3, "text_length": 121, "status": "rejected"}}
{"case": "spaces only", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.5, "text_length": 121, "status": "rejected"}}
{"case": "101 characters", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.4, "text_length": 121, "status": "rejected"}}
{"case": "missing", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.4, "text_length": 121, "status": "rejected"}}
{"case": "list", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.4, "text_length": 121, "status": "rejected"}}
{"case": "null", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.3, "text_length": 121, "status": "rejected"}}
{"case": "true", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.2, "text_length": 121, "status": "rejected"}}
{"case": "nested object", "status": 400, "error": "invalid_creator_id", "log": {"creator_id": "unknown", "event": "rejected", "reason": "invalid_creator_id", "endpoint": "/submit", "duration_ms": 0.7, "text_length": 121, "status": "rejected"}}
```

C2: 10 unscorable texts. Each full response is a 400 with no `guess` or `label`:

```json
{"case": "emoji only", "status": 400, "response": {"error": "no_scorable_text", "message": "We couldn't find any words to check in this text."}}
{"case": "punctuation only", "status": 400, "response": {"error": "no_scorable_text", "message": "We couldn't find any words to check in this text."}}
{"case": "digits only", "status": 400, "response": {"error": "no_scorable_text", "message": "We couldn't find any words to check in this text."}}
{"case": "Arabic", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
{"case": "Hebrew", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
{"case": "Chinese", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
{"case": "Russian", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
{"case": "Japanese", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
{"case": "Korean", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
{"case": "Hindi", "status": 400, "response": {"error": "unsupported_language", "message": "We can only check English text right now, so we haven't scored this. This is not a judgment about your writing."}}
```

C3: 10 English paragraphs with accents, foreign phrases or non-English names. All were scored:

```json
{"case": "accented words", "status": 200, "guess": "unsure", "confidence": 0.5674, "model_score": 0.5699, "style_score": 0.5648}
{"case": "résumé and déjà vu", "status": 200, "guess": "unsure", "confidence": 0.5829, "model_score": 0.7614, "style_score": 0.4045}
{"case": "Spanish phrase", "status": 200, "guess": "human", "confidence": 0.2575, "model_score": 0.2337, "style_score": 0.2812}
{"case": "French phrase", "status": 200, "guess": "unsure", "confidence": 0.4904, "model_score": 0.5085, "style_score": 0.4723}
{"case": "non-English names", "status": 200, "guess": "unsure", "confidence": 0.4311, "model_score": 0.4063, "style_score": 0.4559}
{"case": "Vietnamese name", "status": 200, "guess": "unsure", "confidence": 0.414, "model_score": 0.5249, "style_score": 0.3031}
{"case": "Irish and Spanish names", "status": 200, "guess": "human", "confidence": 0.2802, "model_score": 0.1749, "style_score": 0.3856}
{"case": "food words", "status": 200, "guess": "unsure", "confidence": 0.7095, "model_score": 0.8494, "style_score": 0.5695}
{"case": "one Arabic word", "status": 200, "guess": "unsure", "confidence": 0.3901, "model_score": 0.321, "style_score": 0.4592}
{"case": "German and Japanese words", "status": 200, "guess": "unsure", "confidence": 0.4007, "model_score": 0.3987, "style_score": 0.4026}
```

C4: the 10 warm requests' log entries (the warm-up request before them isn't counted):

```json
{"creator_id": "cap_c4_t1_before_1", "guess": "unsure", "combined_score": 0.6591, "endpoint": "/submit", "duration_ms": 23.4, "text_length": 121, "status": "decided"}
{"creator_id": "cap_c4_t1_before_2", "guess": "unsure", "combined_score": 0.5739, "endpoint": "/submit", "duration_ms": 24.0, "text_length": 125, "status": "decided"}
{"creator_id": "cap_c4_t1_before_3", "guess": "human", "combined_score": 0.2989, "endpoint": "/submit", "duration_ms": 28.0, "text_length": 131, "status": "decided"}
{"creator_id": "cap_c4_t1_before_4", "guess": "unsure", "combined_score": 0.4759, "endpoint": "/submit", "duration_ms": 23.0, "text_length": 117, "status": "decided"}
{"creator_id": "cap_c4_t1_before_5", "guess": "unsure", "combined_score": 0.5252, "endpoint": "/submit", "duration_ms": 23.7, "text_length": 117, "status": "decided"}
{"creator_id": "cap_c4_t1_before_6", "guess": "unsure", "combined_score": 0.4321, "endpoint": "/submit", "duration_ms": 24.1, "text_length": 131, "status": "decided"}
{"creator_id": "cap_c4_t1_before_7", "guess": "unsure", "combined_score": 0.5134, "endpoint": "/submit", "duration_ms": 22.6, "text_length": 120, "status": "decided"}
{"creator_id": "cap_c4_t1_before_8", "guess": "unsure", "combined_score": 0.5421, "endpoint": "/submit", "duration_ms": 22.8, "text_length": 128, "status": "decided"}
{"creator_id": "cap_c4_t1_before_9", "guess": "unsure", "combined_score": 0.5214, "endpoint": "/submit", "duration_ms": 23.5, "text_length": 116, "status": "decided"}
{"creator_id": "cap_c4_t1_before_10", "guess": "unsure", "combined_score": 0.5563, "endpoint": "/submit", "duration_ms": 23.1, "text_length": 125, "status": "decided"}
```

C5: 20 mixed requests and the one log entry each produced. The `missing text` entry, with `"text_length": null`, is the miss:

```json
{"case": "scorable 1", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s1", "guess": "unsure", "combined_score": 0.5674, "endpoint": "/submit", "duration_ms": 23.0, "text_length": 127, "status": "decided"}}
{"case": "scorable 2", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s2", "guess": "unsure", "combined_score": 0.5829, "endpoint": "/submit", "duration_ms": 26.4, "text_length": 140, "status": "decided"}}
{"case": "scorable 3", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s3", "guess": "human", "combined_score": 0.2575, "endpoint": "/submit", "duration_ms": 26.6, "text_length": 132, "status": "decided"}}
{"case": "scorable 4", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s4", "guess": "unsure", "combined_score": 0.4904, "endpoint": "/submit", "duration_ms": 27.3, "text_length": 128, "status": "decided"}}
{"case": "scorable 5", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s5", "guess": "unsure", "combined_score": 0.4311, "endpoint": "/submit", "duration_ms": 28.1, "text_length": 134, "status": "decided"}}
{"case": "scorable 6", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s6", "guess": "unsure", "combined_score": 0.6591, "endpoint": "/submit", "duration_ms": 23.8, "text_length": 121, "status": "decided"}}
{"case": "scorable 7", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s7", "guess": "unsure", "combined_score": 0.5739, "endpoint": "/submit", "duration_ms": 23.0, "text_length": 125, "status": "decided"}}
{"case": "scorable 8", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s8", "guess": "human", "combined_score": 0.2989, "endpoint": "/submit", "duration_ms": 28.6, "text_length": 131, "status": "decided"}}
{"case": "scorable 9", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s9", "guess": "unsure", "combined_score": 0.4759, "endpoint": "/submit", "duration_ms": 23.2, "text_length": 117, "status": "decided"}}
{"case": "scorable 10", "status": 200, "log": {"creator_id": "cap_c5_t1_before_s10", "guess": "unsure", "combined_score": 0.5252, "endpoint": "/submit", "duration_ms": 23.9, "text_length": 117, "status": "decided"}}
{"case": "missing text", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r1", "event": "rejected", "reason": "missing_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": null, "status": "rejected"}}
{"case": "empty text", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r2", "event": "rejected", "reason": "empty_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 0, "status": "rejected"}}
{"case": "whitespace only", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r3", "event": "rejected", "reason": "empty_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 7, "status": "rejected"}}
{"case": "too short", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r4", "event": "rejected", "reason": "text_too_short", "endpoint": "/submit", "duration_ms": 0.2, "text_length": 2, "status": "rejected"}}
{"case": "emoji only", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r5", "event": "rejected", "reason": "no_scorable_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 5, "status": "rejected"}}
{"case": "punctuation only", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r6", "event": "rejected", "reason": "no_scorable_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 14, "status": "rejected"}}
{"case": "digits only", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r7", "event": "rejected", "reason": "no_scorable_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 10, "status": "rejected"}}
{"case": "Arabic", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r8", "event": "rejected", "reason": "unsupported_language", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 40, "status": "rejected"}}
{"case": "Chinese", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r9", "event": "rejected", "reason": "unsupported_language", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 18, "status": "rejected"}}
{"case": "Russian", "status": 400, "log": {"creator_id": "cap_c5_t1_before_r10", "event": "rejected", "reason": "unsupported_language", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 31, "status": "rejected"}}
```

**Verdicts and Diagnosis**

- **C1–C4 MET:** all three trials hit 10 of 10. Honest note: C1–C3 can't be tightened numerically, but the test inputs were easy. C3 never tried a hard mixed case like a half-English, half-Spanish paragraph. C4 met with room (slowest 30 ms vs 50 ms); I'd tighten it to 35 ms.
- **C5 MISSED** (19 of 20 in all three trials). Stage: `app.py::request_meta`. Mechanism: it computes `text_length` only when text is a string, so a request with no text field logs `text_length` null instead of 0. The one request type about missing text leaves an incomplete record. One bug, same miss in every trial.

**The Improvement**

**What changed:** one line in `app.py::request_meta`. `text_length` is now `0` when the `text` field is missing or isn't a string, instead of `null`. Nothing else changed: no validation, signals, scoring, thresholds, limits or criteria.

**Why:** it's aimed at the C5 diagnosis. The only incomplete record in every before trial was the request with no `text` field, logged with `"text_length": null`. No characters came in, so 0 is the true length, and every rejection now has a complete record.

**Run Log — After**

The same three trials, run the same way: `python capstone_eval.py --trial N --label after` (`capstone_eval.py::main`), with the service restarted before each. The raw output is in `results/capstone_1_after.json`, `capstone_2_after.json` and `capstone_3_after.json`. No request got a 429.

| Criterion | Target | Run 1 | Run 2 | Run 3 | Verdict |
|---|---|---|---|---|---|
| C1. Bad creator_id is rejected | 10 of 10: 400 invalid_creator_id and logged as a rejection, each trial | 10 of 10 | 10 of 10 | 10 of 10 | **MET** |
| C2. Unscorable text is never labeled AI | 10 of 10: 400 (no_scorable_text or unsupported_language), no label, each trial | 10 of 10 | 10 of 10 | 10 of 10 | **MET** |
| C3. Real English is not wrongly rejected | 10 of 10 scored (200 with a label), each trial | 10 of 10 | 10 of 10 | 10 of 10 | **MET** |
| C4. The extension doesn't slow the service down | 10 of 10 warm requests under 50 ms (duration_ms), each trial | 10 of 10 (slowest 28.6 ms, avg 24.5) | 10 of 10 (slowest 27.6 ms, avg 23.8) | 10 of 10 (slowest 27.7 ms, avg 23.4) | **MET** |
| C5. Every request leaves a record | 20 of 20 logged with duration_ms, text_length and a label or reason, each trial | 20 of 20 | 20 of 20 | 20 of 20 | **MET** |

The `missing text` request's log entry in after trial 1, from `results/capstone_1_after.json`:

```json
{"creator_id": "cap_c5_t1_after_r1", "event": "rejected", "reason": "missing_text", "endpoint": "/submit", "duration_ms": 0.1, "text_length": 0, "status": "rejected"}
```

**Before vs after**

| Criterion | Before: Run 1 / 2 / 3 | Before | After: Run 1 / 2 / 3 | After |
|---|---|---|---|---|
| C1. Bad creator_id is rejected | 10 / 10 / 10 of 10 | MET | 10 / 10 / 10 of 10 | MET |
| C2. Unscorable text is never labeled AI | 10 / 10 / 10 of 10 | MET | 10 / 10 / 10 of 10 | MET |
| C3. Real English is not wrongly rejected | 10 / 10 / 10 of 10 | MET | 10 / 10 / 10 of 10 | MET |
| C4. The extension doesn't slow the service down | 10 / 10 / 10 of 10 (slowest 28.0 / 30.0 / 27.3 ms) | MET | 10 / 10 / 10 of 10 (slowest 28.6 / 27.6 / 27.7 ms) | MET |
| C5. Every request leaves a record | 19 / 19 / 19 of 20 | MISSED | 20 / 20 / 20 of 20 | **MET** |

It helped: C5 went from 19 of 20 to 20 of 20 in every trial. Nothing got worse: C1–C4 stayed at 10 of 10, the C3 labels were identical to before, and warm requests stayed well under 50 ms (slowest 28.6 ms).

**What's Still Broken**

All five capstone criteria are MET after the fix, so the honest finding is that some targets were set too low:

- C3 only tested easy English. The 'fewer than half a–z letters' rule has never been tested near its edge, e.g. a paragraph half English, half Spanish with accents, or English full of non-English names. A writer there could be wrongly turned away, which is the harm this criterion guards against. I'd tighten C3 by adding 10 hard mixed-language cases.
- C4 met with room (slowest ~30 ms vs 50 ms). I'd tighten it to 35 ms.
- C1 and C2 can't go above 10 of 10, but their inputs were the obvious cases.
- Carried over from unit 8, out of scope here: signal one still scores plain, clear human writing as AI-like (my writing averaged 0.62 vs AI 0.65), and evasion with typos still gets through. Validation can't fix those; they need a different first signal.

I stopped here because the capstone scope was one hardening layer, and these are signal problems, not input problems.

**What I'd Do Next**

If this were real and I had another unit, I'd first test the validation rule against hard mixed-language English: half-English, half-Spanish paragraphs, and English heavy with accented names. The new layer's worst possible failure is turning away a real writer for their language, and that edge has never been tested.

**How I Used AI**

**Moment 1 — scope.** I asked Claude to compare shapes A, B and C for Provenance Guard. It suggested B, building on my unit 8 'What's Still Broken' list, and drafted the scope and out-of-scope paragraphs. I chose B and kept the scope to one validation layer.

**Moment 2 — criteria.** Claude offered two target options for each of five areas; I picked the targets (10/10, 10/10, 10/10, under 50 ms, 20/20), and Claude drafted the criteria wording and the 'why' under each from my choices. I reviewed them and committed them before running any trials.

**Moment 3 — testing honestly.** Claude Code found in unit 8 that requests without a valid creator_id share one rate-limit bucket per IP; in the capstone, Claude built 13-second pacing into my test plan so C1 tested validation, not the limiter. Its clean-checkout test found that run_eval.py crashed without my_writing/. It flagged that C5's missing-text entry logged text_length null. I called that MISSED rather than taking the generous reading, and fixed it as my one improvement.
