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
5. **Label** — `scoring.py::score_to_label`. A combined score of 0.35 or below is labelled human, 0.70 or above is labelled AI, and anything in between is unsure. It returns a short `guess` (`human`, `unsure` or `ai`) and a plain-English sentence for the writer.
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

On my clearly-AI calibration text (a generic "Artificial intelligence has the potential to transform many aspects of modern society…" paragraph), the model signal scored **0.8954** but the style signal only **0.5687**, a gap of 0.33. The sentences are all of similar length, which reads as AI-like, but the vocabulary is varied and the punctuation density is normal, which pulls the style score toward the middle. The equal-weight average gives **0.7320**, still above the 0.70 AI threshold, so the style signal's doubt lowers the score without changing the outcome.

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
| unsure | 0.35 – 0.70 | We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like. |
| high-confidence AI | 0.70 – 1.00 | This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it. |

Ranges from `scoring.label_ranges()`. In `scoring.py::score_to_label`, a score of exactly 0.35 is "human" and exactly 0.70 is "AI".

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



**Ten audit log entries from the run**

<!-- Choose entries that show the interesting failures, not the ten easiest. -->

```json

```

**The single worst outcome** — the one I'd least want to explain to a writer
whose work got caught by it:



---

## Run Log and Verdicts

<!-- Your five criteria across three trials. `run_eval.py --label before`. -->

| Criterion | Target | Run 1 | Run 2 | Run 3 | Verdict |
|---|---|---|---|---|---|
| 1.  |  |  |  |  |  |
| 2.  |  |  |  |  |  |
| 3.  |  |  |  |  |  |
| 4.  |  |  |  |  |  |
| 5.  |  |  |  |  |  |

**Real output from one trial**, pasted as text, naming the file and function
that produced it:

```json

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



---

## The Improvement

**What I changed:**

**Which diagnosis pointed at it:**

### Attack Run — After

<!-- Same format. `run_attacks.py --label after` -->



**Did it help, and how do I know:**

<!-- Widening the unsure band usually fixes one problem and creates another.
     Reporting that trade honestly is worth full credit. -->



---

## What's Still Broken

<!-- For each attack still getting through and each criterion still missed:
     what you'd do, and why you stopped. -->



**The trade I'd make if this ran for real:**

<!-- Two sentences. Fewer wrong accusations means more AI text getting through.
     Say which way you'd go and WHO PAYS FOR IT. -->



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
