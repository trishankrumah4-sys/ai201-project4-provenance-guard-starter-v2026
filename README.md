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



---

## Sample Run

<!-- One submission and one appeal, pasted as text: the request, the response,
     and the log entries. -->

**A submission**

<!-- The response needs content_id, guess, confidence, label, AND both
     signal scores - model_score and style_score. Unit 8's tools read those
     two off the response, so leaving them out costs you next unit's
     diagnostics. -->

Milestone 3: only the model signal is wired in. `guess`, `confidence`,
`label` and `style_score` are placeholders until Milestones 4 and 5. The
service runs on port 5001 because macOS AirPlay Receiver uses 5000.

```bash
$ curl -X POST http://127.0.0.1:5001/submit \
  -H "Content-Type: application/json" \
  -d '{"text": "I started running last spring because my doctor told me to. The first few weeks were hard, and I could barely make it around the block. Over time it got easier, and now I run three times a week.", "creator_id": "trisha"}'
```

```json
{
  "confidence": null,
  "content_id": "f61f31e2-a81b-412c-bfbb-d26739de0a39",
  "guess": "pending",
  "label": "pending",
  "model_score": 0.8404,
  "style_score": null
}
```

Its entry in `logs/audit.jsonl`:

```json
{
  "combined_score": null,
  "content_id": "f61f31e2-a81b-412c-bfbb-d26739de0a39",
  "creator_id": "trisha",
  "guess": "pending",
  "label": null,
  "model_score": 0.8404,
  "status": "decided",
  "style_score": null,
  "timestamp": "2026-11-27T23:44:40+00:00"
}
```

**An appeal**

Appealing the plain human calibration text, which was labelled "unsure"
(combined score 0.6793):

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

**Moment 1**

- *What I asked for:*
- *What came back:*
- *What I changed:*

**Moment 2**

- *What I asked for:*
- *What came back:*
- *What I changed:*

<!-- ═══════════════════════ UNIT 8 — THE TEST ═══════════════════════ -->

---

## Rate Limiting

**My limits:** ___ per minute, ___ per day

**Why those numbers and not others:**
<!-- Think about two people: a real writer submitting their own work a few
     times an hour, and a script sending a thousand variations to map your
     thresholds. Your numbers have to be liveable for the first and hostile to
     the second. -->

**What a caller counts as:** <!-- per address, or per creator_id? They fail
differently — one script can look like a thousand callers, and one household
can look like one. -->

**The run of status codes when I pushed past it:**

<!-- python run_attacks.py --flood 15 -->

```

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
