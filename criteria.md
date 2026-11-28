# Acceptance criteria — Provenance Guard

Five criteria that say what "working" means for this service, written in unit 7
**before** you built it.

**All five are yours.** None are given.

An acceptance criterion names a number or something plainly observable. *"The
detector is accurate"* is an opinion — and perfect AI detection isn't possible
anyway, so it's an opinion about something nobody can deliver. *"Of 10 pieces I
wrote myself, at most 1 is labelled high-confidence AI"* is a criterion.

Under each, write a sentence or two on **why that target**. *"I allow at most 1
false positive in 10 because on a writing site a wrong accusation costs more
than a missed detection"* is a real answer.

> Missing your own targets next unit costs you nothing. Setting a target so
> easy you can't miss it does.

---

## Pick numbers you can defend

**Cover at least three of these five areas.** They're prompts, not a form.

| Area | A question it could answer |
|---|---|
| False positives | How often may a human's writing get called AI? |
| Score spread | How far apart should clearly-AI and clearly-human text score? |
| Label coverage | Is every one of your three labels actually reachable? |
| The appeal path | Does an appeal always change status and always get recorded? |
| Bad input | What happens when `text` is missing, empty, or enormous? |

Two things worth knowing before you pick numbers:

- **The expensive mistake is one-sided.** Missing some AI text costs the site a
  little. Accusing a real writer costs that person a lot. A criterion that
  treats both errors as equally bad is describing a system nobody would ship.
- **Unit 8 tests across three trials, and the target has to hold across all
  three.** Your first signal runs a model, so identical input can score
  differently twice. A target of "at most 1 in 10" against trials of 2, 1, 2 is
  a **miss**.

---
## 1.

<!-- Your criterion. It must name a number. -->

Of 10 pieces I wrote myself, at most 2 are labeled high-confidence AI, in each of three trials.

**Why this target:**

AI detection systems are not always accurate, and human writing can sometimes share patterns or structures that these systems associate with AI-generated content, so I don't expect zero. But I allow no more than 2, because a high-confidence AI label should not automatically discredit someone's work. Writing that only looks AI-like should land in "unsure" instead.

---

## 2.

<!-- Your criterion. -->

Across 5 clearly-AI pieces and 5 clearly-human pieces, the average clearly-AI combined score is at least 0.3 higher than the average clearly-human combined score, in each of three trials.

**Why this target:**

The system should have a very low tolerance for wrongly flagging people. If someone genuinely wrote their work independently, their writing should score clearly apart from AI text, so they don't have to worry about being incorrectly flagged.

---

## 3.

<!-- Your criterion. -->

Across the inputs in scenarios.py, at least 2 inputs land on each of the three labels (high-confidence AI, high-confidence human, unsure), in each of three trials.

**Why this target:**

The unsure label is what protects writers whose work only looks AI-like. If it never shows up, borderline human writing gets pushed into a confident label instead.

---

## 4.

<!-- Your criterion. -->

Of 5 test appeals using real content_ids, all 5 change the item's status to under_review and appear in logs/audit.jsonl alongside the original decision.

**Why this target:**

An appeal is the only way a wrongly flagged writer can push back. If even one gets lost, that person has no recourse, so every appeal must change status and be recorded.

---

## 5.

<!-- Your criterion. -->

Of 6 bad-input tests (2 missing text, 2 empty text, 2 over 10,000 characters), all 6 are handled without the service crashing: missing or empty text returns a 400 error with a clear message and is not scored, and text over 10,000 characters is trimmed to the first 10,000 and scored normally.

**Why this target:**

A writer with a long piece shouldn't be turned away just for its length, so long text is trimmed and still scored. Missing or empty text can't be judged at all, so it should get a clear error instead of a made-up score.

---

<!-- ─────────────────────────────────────────────────────────────────────────
     UNIT 8 — read this before you change anything above.

     If a criterion turns out to be BROKEN rather than merely unmet, you can
     revise it, and that earns credit. But never delete or edit the original
     line. Add the revision underneath, like this:

         ## 2. Uncertain cases land in the unsure band

         The system handles uncertain cases well.

         **Why this target:** ...

         > **Revised in unit 8:** Text I judged borderline scores between
         > 0.4 and 0.6 in at least 4 of 5 cases.
         >
         > **Why revised:** "well" gave me nothing to check. I couldn't
         > reach a verdict from it at all.

     That's a revision because the criterion couldn't be MEASURED.

     Lowering a target because you missed it is not a revision, and it costs
     you the point:

         ✗ "At most 1 of 10 of my own pieces flagged as AI" → "at most 3
            of 10", because 1 of 10 turned out to be hard.

     A number you missed stays where it is, gets diagnosed, and gets a fix
     attempted. That's where the points are.
     ───────────────────────────────────────────────────────────────────────── -->

## Capstone criteria

### C1. Bad creator_id is rejected
Of 10 submissions with an invalid creator_id (an object, a number, an empty or spaces-only string, a string over 100 characters, or missing), all 10 return a 400 with error code invalid_creator_id and appear in logs/audit.jsonl as rejections, in each of three trials.

**Why this target:** Validation is plain code with no model involved, so there's no reason for it to miss even once. In unit 8, one malformed creator_id (RQ06) got through and wrote an object into the audit log.

### C2. Unscorable text is never labeled AI
Of 10 submissions that are emoji-only, punctuation-only, digits-only, or mostly in a non-Latin script (Arabic, Hebrew, Chinese), all 10 return a 400 (no_scorable_text or unsupported_language) and none receive a label, in each of three trials.

**Why this target:** In unit 8, emoji and right-to-left text were labeled high-confidence AI. Even one accusation of a writer in another language is the exact failure this layer exists to stop, so I allow zero.

### C3. Real English is not wrongly rejected
Of 10 English submissions containing accented words, a foreign phrase, or non-English names, all 10 are scored (status 200 with a label), in each of three trials.

**Why this target:** This is the cost of my new layer. If it turns away real English writers to protect others, it has just moved the harm. A writer using "café" or a Spanish phrase should never be told we can't read their English.

### C4. The extension doesn't slow the service down
Of 10 warm /submit requests (not the first request after a restart), all 10 finish in under 50 ms by duration_ms in the log, in each of three trials.

**Why this target:** My measured average was 24 ms, with the slowest at 28.6 ms. 50 ms is about twice that: room for normal variation, but tight enough to catch a real slowdown from the validation layer. Cold starts (~4.3 s, the model loading) are excluded because they are a one-time cost, not the extension's.

### C5. Every request leaves a record
Of 20 mixed requests (10 that should be scored and 10 that should be rejected), all 20 appear in logs/audit.jsonl with duration_ms, text_length, and either a label or a rejection reason, in each of three trials.

**Why this target:** A rejection that leaves no trace looks like nothing happened, and in unit 8 I learned you can't diagnose what you didn't record. Logging is plain code, so I allow no misses.
