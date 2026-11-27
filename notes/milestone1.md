# Milestone 1 — Submission trace, signals, endpoint contracts

## 1. The path

What happens to one piece of writing, from the moment it's sent to the label the writer reads.

1. **The request arrives** — `app.py::submit`. Flask reads the JSON body and pulls out `text` and `creator_id`. If `text` is missing or empty, it stops here with a 400 and logs a rejection with `audit.log_rejection`. It also creates a new `content_id` with `uuid`.
2. **Signal one, the model** — `detector.py::model_signal`. GPT-2 runs locally and measures how predictable the text is (its perplexity). That gets squashed into `model_score` on a 0–1 scale, where higher means more AI-like.
3. **Signal two, the style** — `stylometry.py::style_signal`. This looks at the shape of the text: how much sentence lengths vary, how varied the vocabulary is, and how much punctuation there is. It returns `style_score` on the same 0–1 scale, also higher = more AI-like.
4. **Combine** — `scoring.py::combine_signals`. This turns the two scores into one `combined_score`. For now it's a weighted average using `WEIGHT_MODEL_SIGNAL` and `WEIGHT_STYLE_SIGNAL` from `config.py`, which are 0.5 each.
5. **Label** — `scoring.py::score_to_label`. This compares the score to the thresholds in `config.py`. Below 0.35 is human, above 0.65 is AI, and anything in between is unsure. It returns a short `guess` (`human`, `unsure` or `ai`) and a plain-English sentence for the writer.
6. **Log** — `audit.py::log_decision`. This adds one line to `logs/audit.jsonl` with all nine fields: timestamp, content_id, creator_id, guess, both signal scores, the combined score, label, and `status: "decided"`.
7. **Respond** — `app.py::submit`. This sends back JSON with the `content_id`, guess, confidence, label and both signal scores. The writer reads the label and keeps the `content_id` in case they want to appeal.

## 2. The two signals

### Model signal (`detector.py`)
- **What it measures:** how surprised GPT-2 is by each word in the text. Low surprise (low perplexity) gives a high score.
- **Why it might differ:** language models write by picking a likely next word, so text a model wrote is easy for a model to predict. Human writing wanders more, with odd word choices and abrupt turns.
- **Blind spot:** predictable isn't the same as machine-written. Plain writing scores as AI-like: common words in short, ordinary sentences, which is how many second-language writers, younger writers and deliberately plain writers write. Ornate prose full of rare words can go the other way and score as human. So the writers most likely to be wrongly accused are the ones least able to argue back.

### Style signal (`stylometry.py`, to be built in Milestone 4)
- **What it measures:**
  - *Sentence length spread*: the standard deviation of sentence lengths divided by the mean. Low spread points toward AI.
  - *Unique-word ratio* (type-token ratio): unique words divided by total words. A low ratio, meaning lots of repeated words, points toward AI.
  - *Punctuation density*: punctuation marks per word, with semicolons and dashes weighted more heavily. Sparse or uniform punctuation points toward AI.
- **Why it might differ:** AI prose tends to use even, mid-length sentences and a narrower vocabulary. Human writing is lumpier, with a three-word sentence next to a forty-word one.
- **Blind spot:** it can't read; it only sees shape. Typos, chopped-up sentences or a pasted quote shift the score without changing who wrote the text, and those tricks cost nothing. The unique-word ratio also falls as text gets longer, so text length alone can look like a signal. A single sentence has no spread at all.

## 3. The false positive

A student writes their own essay in plain, simple English, perhaps in their second language. GPT-2 finds it easy to predict, so `model_score` comes out around **0.80–0.90**, close to the 0.89 that `python detector.py` gave its AI-like sample. Short, even sentences with repeated words also push `style_score` up, to around 0.6–0.8.

- **Combined score:** around **0.70–0.85**, which is above the 0.65 AI threshold.
- **What the label would say:** the high-confidence AI label, along the lines of *"We think this was probably written with an AI tool."* If only one signal fires, the score drops into the unsure band (0.35–0.65): *"We can't tell whether this was written by a person or an AI tool."* For someone who wrote every word, even that can read like an accusation.
- **What they can do:** appeal with `POST /appeal`, sending the `content_id` from their response and a short explanation (for example, "I wrote this myself; here are my drafts"). The appeal is added to the log without overwriting the original decision, and the item moves to `status: "under_review"`, which a person then looks at. Nothing gets re-scored automatically.

## 4. Endpoint contracts

**Base URL:** `http://127.0.0.1:5001`. The app runs with `PORT=5001 python app.py` because macOS AirPlay Receiver already uses port 5000.

### `POST /submit`

**Input**

| Field | Type | Required | Example |
|---|---|---|---|
| `text` | string, not empty after trimming | yes | `"I moved here two years ago. At first I did not speak much."` |
| `creator_id` | string | yes | `"trisha"` |

**Output — `200 OK`**

| Field | Type | Example |
|---|---|---|
| `content_id` | string (uuid) | `"3f2b9c1e-7a4d-4e2b-9c1a-2d5e8f0b6a71"` |
| `guess` | string: `"human"`, `"unsure"` or `"ai"` | `"unsure"` |
| `confidence` | float, 0–1 (the combined score) | `0.58` |
| `label` | string, plain-English sentence | `"We can't tell whether this was written by a person or an AI tool."` |
| `model_score` | float, 0–1 | `0.86` |
| `style_score` | float, 0–1 | `0.30` |

**Errors**

| Case | Status | Body |
|---|---|---|
| `text` missing | `400` | `{"error": "missing_text", "message": "Send the writing to check in the 'text' field."}` |
| `text` empty or only spaces | `400` | `{"error": "empty_text", "message": "The 'text' field is empty."}` |
| Text too short to score (fewer than 3 tokens) | `400` | `{"error": "text_too_short", "message": "Send at least a few sentences."}` |
| Text over 10,000 characters | `200` (not an error) | Trimmed to the first 10,000 characters and scored normally; the usual `/submit` response |

Every rejection is also written to the log with `audit.log_rejection`.

### `POST /appeal`

**Input**

| Field | Type | Required | Example |
|---|---|---|---|
| `content_id` | string, from a `/submit` response | yes | `"3f2b9c1e-7a4d-4e2b-9c1a-2d5e8f0b6a71"` |
| `reasoning` | string, not empty | yes | `"I wrote this myself. I can share my drafts."` |

**Output — `200 OK`**

| Field | Type | Example |
|---|---|---|
| `content_id` | string | `"3f2b9c1e-7a4d-4e2b-9c1a-2d5e8f0b6a71"` |
| `status` | string | `"under_review"` |
| `message` | string | `"Thanks — a person will review this decision."` |

**Errors**

| Case | Status | Body |
|---|---|---|
| `content_id` missing or empty | `400` | `{"error": "missing_content_id", "message": "Send the content_id from your submission."}` |
| `content_id` not found (`audit.entries_for` returns nothing) | `404` | `{"error": "unknown_content_id", "message": "No submission found with that content_id."}` |
| `reasoning` missing or empty | `400` | `{"error": "missing_reasoning", "message": "Tell us briefly why you think the decision is wrong."}` |
