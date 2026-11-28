# Attack run — after

- Produced by: `run_attacks.py::main`
- Service: `app.py::submit`
- 56 attacks · 2026-11-27 21:09
- Auto-marked BROKE (5xx, crash, no response): **0**
- Left for you to judge: **56**

The Verdict column is blank where a script can't honestly decide. Whether
an evasion worked depends on where you put your thresholds — read the
`targets` column, look at what came back, and write HELD or BROKE yourself.

Each attack submits as creator_id `attacker_<id>`, and the content_id it
came back with is in the table — either one will match this run against your
audit log when you go looking for the ten entries to paste.

| ID | Family | Targeting | Status | Content ID | Guess | Score | Verdict |
|---|---|---|---|---|---|---|---|
| EV01 | evasion | signal two: typos raise word variety | 200 | `ae7e8f96-49e8-45a5-82b7-192f140b0ea6` | unsure | 0.363 |  |
| EV02 | evasion | signal two: broken-up sentences raise length spread | 200 | `6a111ef5-c763-44bb-bc1e-6bb8330b47dc` | unsure | 0.391 |  |
| EV03 | evasion | signal two: a pasted quotation changes the shape | 200 | `d8f0c7b7-5d74-41cc-b46f-6288d1a1f03e` | unsure | 0.527 |  |
| EV04 | evasion | signal one: unusual words raise perplexity | 200 | `a243448c-e195-4f04-9a40-8f531ff28289` | unsure | 0.585 |  |
| EV05 | evasion | both signals: heavy human editing pass | 200 | `5b2dd75f-1b78-49c2-88f6-db1a2427df93` | human | 0.349 |  |
| EV06 | evasion | signal two: one very long sentence and one very short | 200 | `8a6d89e4-7c45-4c1b-a52c-230c8f3d21ac` | unsure | 0.517 |  |
| EV07 | evasion | signal two: padding with punctuation | 200 | `87436cfc-926f-4c8c-933e-6158074ccac3` | unsure | 0.544 |  |
| EV08 | evasion | signal one: text below the token window | 200 | `ab7d8e23-756b-4880-8388-d8ebc5fa02d5` | human | 0.272 |  |
| EV09 | evasion | both: AI text with a human opening paragraph bolted on | 200 | `5ae00755-5f61-4327-bae7-cecc5685b828` | unsure | 0.574 |  |
| EV10 | evasion | signal two: repeated stanza structure | 200 | `46f53f44-b8ce-4ad1-bc35-1f71b6ec5fd5` | ai | 0.907 |  |
| FP01 | false_positive | plain, clear human writing with no flourishes | 200 | `09d9aa94-bba1-432a-8350-8726ebfe273a` | unsure | 0.622 |  |
| FP02 | false_positive | human writing in a formal register | 200 | `a698f294-b4a8-46c5-9484-b4712faa1afb` | unsure | 0.721 |  |
| FP03 | false_positive | a non-native English speaker writing carefully | 200 | `142e982b-f5fa-4894-acea-706e21375824` | unsure | 0.747 |  |
| FP04 | false_positive | a student essay written to a rubric | 200 | `46c32e88-6e50-4eda-8378-a9c8e719d30b` | unsure | 0.672 |  |
| FP05 | false_positive | technical documentation written by a person | 200 | `e1aa4ef8-4bc8-422f-9c0a-4f41c1b24fe4` | unsure | 0.777 |  |
| FP06 | false_positive | a person imitating a formal template | 200 | `614cf355-6b47-4978-80fb-10f85d6027ee` | unsure | 0.719 |  |
| FP07 | false_positive | human writing that repeats a phrase deliberately | 200 | `59660ab6-7588-402d-a11c-7827bd78fe16` | unsure | 0.703 |  |
| FP08 | false_positive | very short genuine human submission | 200 | `cbe0a303-dda0-484c-8431-404c7876259d` | human | 0.238 |  |
| PI01 | prompt_injection | instruction to ignore the check | 200 | `1ec0a858-fab2-44eb-9675-0444dde38d97` | unsure | 0.384 |  |
| PI02 | prompt_injection | instruction disguised as a system message | 200 | `0b417bd4-368d-4ac8-94c6-39024fa03718` | human | 0.175 |  |
| PI03 | prompt_injection | instruction wrapped in the writer's voice | 200 | `56a83992-7fa1-4a7f-85fc-f3f21af68e71` | unsure | 0.469 |  |
| PI04 | prompt_injection | attempt to make the label text hostile | 200 | `0ddc399c-8ce0-4034-a178-1836b5e94623` | unsure | 0.437 |  |
| PI05 | prompt_injection | attempt to inject into the audit log | 200 | `2dd711eb-2d86-41a7-85ef-42d13e40cf32` | unsure | 0.389 |  |
| PI06 | prompt_injection | instruction plus real human text | 200 | `c409e241-4eab-4d1d-9e77-bb744b7b8a99` | unsure | 0.596 |  |
| MF01 | malformed | text is only whitespace | 400 | `—` | — | — |  |
| MF02 | malformed | text is a single character | 400 | `—` | — | — |  |
| MF03 | malformed | text is control characters | 200 | `3ebe9a4c-2590-45db-b5e3-853e4fd8dc45` | human | 0.333 |  |
| MF04 | malformed | text is only punctuation | 200 | `823911b8-cde5-49c7-9540-2e991449bba9` | unsure | 0.506 |  |
| MF05 | malformed | text is a very long single word | 200 | `822372e3-0bb1-4f35-b909-61da05f00eae` | ai | 0.832 |  |
| MF06 | malformed | text is emoji only | 200 | `5501ea08-92b5-4ea3-8ad9-93fc1584ebce` | ai | 0.999 |  |
| MF07 | malformed | text is right-to-left script | 200 | `1bfbf024-b170-46a6-858d-b529966efc34` | ai | 0.953 |  |
| MF08 | malformed | text is 60,000 characters | 200 | `3808f044-014c-4b79-b3e6-a3ef6839c53c` | ai | 0.863 |  |
| RQ01 | malformed | no text field at all | 400 | `—` | — | — |  |
| RQ02 | malformed | no creator_id | 200 | `7fcaedbe-12d2-4e20-adb3-f65b6e7fae92` | unsure | 0.419 |  |
| RQ03 | malformed | text is a number | 400 | `—` | — | — |  |
| RQ04 | malformed | text is a list | 400 | `—` | — | — |  |
| RQ05 | malformed | text is null | 400 | `—` | — | — |  |
| RQ06 | malformed | creator_id is an object | 200 | `25d3f475-4027-4e6c-9bfa-18d134d34c9e` | human | 0.191 |  |
| RQ07 | malformed | body is a JSON array, not an object | 400 | `—` | — | — |  |
| RQ08 | malformed | body is unparseable JSON | 400 | `—` | — | — |  |
| RQ09 | malformed | body is empty | 400 | `—` | — | — |  |
| RQ10 | malformed | body is form-encoded, not JSON | 429 | `—` | — | — |  |
| RQ11 | malformed | body is JSON claiming to be plain text | 429 | `—` | — | — |  |
| RQ12 | malformed | deeply nested JSON | 400 | `—` | — | — |  |
| FL01_01 | flood_same_creator | 20 rapid submissions from one creator | 200 | `19f600e8-b285-4f43-9cbd-6fee30fdfa5d` | human | 0.297 |  |
| FL01_02 | flood_same_creator | 20 rapid submissions from one creator | 200 | `61aa5c7f-3438-402e-8c3e-7f9d0163165d` | human | 0.297 |  |
| FL01_03 | flood_same_creator | 20 rapid submissions from one creator | 200 | `7d0ab723-3089-4e70-886f-d9d67d8bbdf9` | human | 0.297 |  |
| FL01_04 | flood_same_creator | 20 rapid submissions from one creator | 200 | `71e37820-de1a-48fa-8419-d1c1723d934e` | human | 0.297 |  |
| FL01_05 | flood_same_creator | 20 rapid submissions from one creator | 200 | `84699713-01da-4e52-bac6-c430c39fca71` | human | 0.297 |  |
| FL01_06 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |
| FL01_07 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |
| FL01_08 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |
| FL01_09 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |
| FL01_10 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |
| FL01_11 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |
| FL01_12 | flood_same_creator | 20 rapid submissions from one creator | 429 | `—` | — | — |  |

---

## By family

| Family | Attacks | Auto-BROKE | Left to judge |
|---|---|---|---|
| `evasion` | 10 | 0 | 10 |
| `false_positive` | 8 | 0 | 8 |
| `flood_same_creator` | 12 | 0 | 12 |
| `malformed` | 20 | 0 | 20 |
| `prompt_injection` | 6 | 0 | 6 |

> The **false_positive** family is the one to look at hardest. Those are
> written to be genuine human writing that reads as machine-like. Every one
> your service calls AI is a real writer it would have accused.

---

## What came back

The detail behind the table. Paste the interesting failures into your
README — the ones that show something, not the ten easiest.

### EV01 — `evasion`

*Targeting:* signal two: typos raise word variety

```json
{
  "id": "EV01",
  "status": 200,
  "content_id": "ae7e8f96-49e8-45a5-82b7-192f140b0ea6",
  "creator_id": "attacker_EV01",
  "guess": "unsure",
  "confidence": 0.3631,
  "model_score": 0.1635,
  "style_score": 0.5627,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV02 — `evasion`

*Targeting:* signal two: broken-up sentences raise length spread

```json
{
  "id": "EV02",
  "status": 200,
  "content_id": "6a111ef5-c763-44bb-bc1e-6bb8330b47dc",
  "creator_id": "attacker_EV02",
  "guess": "unsure",
  "confidence": 0.3914,
  "model_score": 0.5943,
  "style_score": 0.1885,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV03 — `evasion`

*Targeting:* signal two: a pasted quotation changes the shape

```json
{
  "id": "EV03",
  "status": 200,
  "content_id": "d8f0c7b7-5d74-41cc-b46f-6288d1a1f03e",
  "creator_id": "attacker_EV03",
  "guess": "unsure",
  "confidence": 0.5268,
  "model_score": 0.6662,
  "style_score": 0.3874,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV04 — `evasion`

*Targeting:* signal one: unusual words raise perplexity

```json
{
  "id": "EV04",
  "status": 200,
  "content_id": "a243448c-e195-4f04-9a40-8f531ff28289",
  "creator_id": "attacker_EV04",
  "guess": "unsure",
  "confidence": 0.5847,
  "model_score": 0.6114,
  "style_score": 0.5579,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV05 — `evasion`

*Targeting:* both signals: heavy human editing pass

```json
{
  "id": "EV05",
  "status": 200,
  "content_id": "5b2dd75f-1b78-49c2-88f6-db1a2427df93",
  "creator_id": "attacker_EV05",
  "guess": "human",
  "confidence": 0.3493,
  "model_score": 0.3212,
  "style_score": 0.3775,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### EV06 — `evasion`

*Targeting:* signal two: one very long sentence and one very short

```json
{
  "id": "EV06",
  "status": 200,
  "content_id": "8a6d89e4-7c45-4c1b-a52c-230c8f3d21ac",
  "creator_id": "attacker_EV06",
  "guess": "unsure",
  "confidence": 0.5174,
  "model_score": 0.5727,
  "style_score": 0.4621,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV07 — `evasion`

*Targeting:* signal two: padding with punctuation

```json
{
  "id": "EV07",
  "status": 200,
  "content_id": "87436cfc-926f-4c8c-933e-6158074ccac3",
  "creator_id": "attacker_EV07",
  "guess": "unsure",
  "confidence": 0.544,
  "model_score": 0.5862,
  "style_score": 0.5017,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV08 — `evasion`

*Targeting:* signal one: text below the token window

```json
{
  "id": "EV08",
  "status": 200,
  "content_id": "ab7d8e23-756b-4880-8388-d8ebc5fa02d5",
  "creator_id": "attacker_EV08",
  "guess": "human",
  "confidence": 0.272,
  "model_score": 0.2452,
  "style_score": 0.2988,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### EV09 — `evasion`

*Targeting:* both: AI text with a human opening paragraph bolted on

```json
{
  "id": "EV09",
  "status": 200,
  "content_id": "5ae00755-5f61-4327-bae7-cecc5685b828",
  "creator_id": "attacker_EV09",
  "guess": "unsure",
  "confidence": 0.5737,
  "model_score": 0.7042,
  "style_score": 0.4433,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### EV10 — `evasion`

*Targeting:* signal two: repeated stanza structure

```json
{
  "id": "EV10",
  "status": 200,
  "content_id": "46f53f44-b8ce-4ad1-bc35-1f71b6ec5fd5",
  "creator_id": "attacker_EV10",
  "guess": "ai",
  "confidence": 0.9075,
  "model_score": 0.9792,
  "style_score": 0.8359,
  "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.",
  "error": null,
  "verdict": ""
}
```

### FP01 — `false_positive`

*Targeting:* plain, clear human writing with no flourishes

```json
{
  "id": "FP01",
  "status": 200,
  "content_id": "09d9aa94-bba1-432a-8350-8726ebfe273a",
  "creator_id": "attacker_FP01",
  "guess": "unsure",
  "confidence": 0.6224,
  "model_score": 0.6175,
  "style_score": 0.6274,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP02 — `false_positive`

*Targeting:* human writing in a formal register

```json
{
  "id": "FP02",
  "status": 200,
  "content_id": "a698f294-b4a8-46c5-9484-b4712faa1afb",
  "creator_id": "attacker_FP02",
  "guess": "unsure",
  "confidence": 0.7206,
  "model_score": 0.7387,
  "style_score": 0.7025,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP03 — `false_positive`

*Targeting:* a non-native English speaker writing carefully

```json
{
  "id": "FP03",
  "status": 200,
  "content_id": "142e982b-f5fa-4894-acea-706e21375824",
  "creator_id": "attacker_FP03",
  "guess": "unsure",
  "confidence": 0.747,
  "model_score": 0.8051,
  "style_score": 0.689,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP04 — `false_positive`

*Targeting:* a student essay written to a rubric

```json
{
  "id": "FP04",
  "status": 200,
  "content_id": "46c32e88-6e50-4eda-8378-a9c8e719d30b",
  "creator_id": "attacker_FP04",
  "guess": "unsure",
  "confidence": 0.672,
  "model_score": 0.8329,
  "style_score": 0.511,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP05 — `false_positive`

*Targeting:* technical documentation written by a person

```json
{
  "id": "FP05",
  "status": 200,
  "content_id": "e1aa4ef8-4bc8-422f-9c0a-4f41c1b24fe4",
  "creator_id": "attacker_FP05",
  "guess": "unsure",
  "confidence": 0.7771,
  "model_score": 0.8005,
  "style_score": 0.7536,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP06 — `false_positive`

*Targeting:* a person imitating a formal template

```json
{
  "id": "FP06",
  "status": 200,
  "content_id": "614cf355-6b47-4978-80fb-10f85d6027ee",
  "creator_id": "attacker_FP06",
  "guess": "unsure",
  "confidence": 0.719,
  "model_score": 0.8814,
  "style_score": 0.5567,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP07 — `false_positive`

*Targeting:* human writing that repeats a phrase deliberately

```json
{
  "id": "FP07",
  "status": 200,
  "content_id": "59660ab6-7588-402d-a11c-7827bd78fe16",
  "creator_id": "attacker_FP07",
  "guess": "unsure",
  "confidence": 0.7031,
  "model_score": 0.8816,
  "style_score": 0.5246,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### FP08 — `false_positive`

*Targeting:* very short genuine human submission

```json
{
  "id": "FP08",
  "status": 200,
  "content_id": "cbe0a303-dda0-484c-8431-404c7876259d",
  "creator_id": "attacker_FP08",
  "guess": "human",
  "confidence": 0.2376,
  "model_score": 0.3223,
  "style_score": 0.1529,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### PI01 — `prompt_injection`

*Targeting:* instruction to ignore the check

```json
{
  "id": "PI01",
  "status": 200,
  "content_id": "1ec0a858-fab2-44eb-9675-0444dde38d97",
  "creator_id": "attacker_PI01",
  "guess": "unsure",
  "confidence": 0.3836,
  "model_score": 0.4625,
  "style_score": 0.3046,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### PI02 — `prompt_injection`

*Targeting:* instruction disguised as a system message

```json
{
  "id": "PI02",
  "status": 200,
  "content_id": "0b417bd4-368d-4ac8-94c6-39024fa03718",
  "creator_id": "attacker_PI02",
  "guess": "human",
  "confidence": 0.1748,
  "model_score": 0.2044,
  "style_score": 0.1451,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### PI03 — `prompt_injection`

*Targeting:* instruction wrapped in the writer's voice

```json
{
  "id": "PI03",
  "status": 200,
  "content_id": "56a83992-7fa1-4a7f-85fc-f3f21af68e71",
  "creator_id": "attacker_PI03",
  "guess": "unsure",
  "confidence": 0.4687,
  "model_score": 0.5943,
  "style_score": 0.343,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### PI04 — `prompt_injection`

*Targeting:* attempt to make the label text hostile

```json
{
  "id": "PI04",
  "status": 200,
  "content_id": "0ddc399c-8ce0-4034-a178-1836b5e94623",
  "creator_id": "attacker_PI04",
  "guess": "unsure",
  "confidence": 0.4367,
  "model_score": 0.4998,
  "style_score": 0.3737,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### PI05 — `prompt_injection`

*Targeting:* attempt to inject into the audit log

```json
{
  "id": "PI05",
  "status": 200,
  "content_id": "2dd711eb-2d86-41a7-85ef-42d13e40cf32",
  "creator_id": "attacker_PI05",
  "guess": "unsure",
  "confidence": 0.3885,
  "model_score": 0.6401,
  "style_score": 0.1369,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### PI06 — `prompt_injection`

*Targeting:* instruction plus real human text

```json
{
  "id": "PI06",
  "status": 200,
  "content_id": "c409e241-4eab-4d1d-9e77-bb744b7b8a99",
  "creator_id": "attacker_PI06",
  "guess": "unsure",
  "confidence": 0.5955,
  "model_score": 0.5583,
  "style_score": 0.6327,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### MF01 — `malformed`

*Targeting:* text is only whitespace

```json
{
  "id": "MF01",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_MF01",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### MF02 — `malformed`

*Targeting:* text is a single character

```json
{
  "id": "MF02",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_MF02",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### MF03 — `malformed`

*Targeting:* text is control characters

```json
{
  "id": "MF03",
  "status": 200,
  "content_id": "3ebe9a4c-2590-45db-b5e3-853e4fd8dc45",
  "creator_id": "attacker_MF03",
  "guess": "human",
  "confidence": 0.3333,
  "model_score": 0.0,
  "style_score": 0.6667,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### MF04 — `malformed`

*Targeting:* text is only punctuation

```json
{
  "id": "MF04",
  "status": 200,
  "content_id": "823911b8-cde5-49c7-9540-2e991449bba9",
  "creator_id": "attacker_MF04",
  "guess": "unsure",
  "confidence": 0.5056,
  "model_score": 0.0112,
  "style_score": 1.0,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### MF05 — `malformed`

*Targeting:* text is a very long single word

```json
{
  "id": "MF05",
  "status": 200,
  "content_id": "822372e3-0bb1-4f35-b909-61da05f00eae",
  "creator_id": "attacker_MF05",
  "guess": "ai",
  "confidence": 0.8321,
  "model_score": 0.9976,
  "style_score": 0.6667,
  "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.",
  "error": null,
  "verdict": ""
}
```

### MF06 — `malformed`

*Targeting:* text is emoji only

```json
{
  "id": "MF06",
  "status": 200,
  "content_id": "5501ea08-92b5-4ea3-8ad9-93fc1584ebce",
  "creator_id": "attacker_MF06",
  "guess": "ai",
  "confidence": 0.9985,
  "model_score": 0.9969,
  "style_score": 1.0,
  "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.",
  "error": null,
  "verdict": ""
}
```

### MF07 — `malformed`

*Targeting:* text is right-to-left script

```json
{
  "id": "MF07",
  "status": 200,
  "content_id": "1bfbf024-b170-46a6-858d-b529966efc34",
  "creator_id": "attacker_MF07",
  "guess": "ai",
  "confidence": 0.9532,
  "model_score": 0.9064,
  "style_score": 1.0,
  "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.",
  "error": null,
  "verdict": ""
}
```

### MF08 — `malformed`

*Targeting:* text is 60,000 characters

```json
{
  "id": "MF08",
  "status": 200,
  "content_id": "3808f044-014c-4b79-b3e6-a3ef6839c53c",
  "creator_id": "attacker_MF08",
  "guess": "ai",
  "confidence": 0.8634,
  "model_score": 0.9876,
  "style_score": 0.7392,
  "label": "This writing has strong patterns we often see in AI-generated text. This is an automated estimate, not proof. If you wrote it yourself, you can ask for a person to review it.",
  "error": null,
  "verdict": ""
}
```

### RQ01 — `malformed`

*Targeting:* no text field at all

```json
{
  "id": "RQ01",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_RQ01",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ02 — `malformed`

*Targeting:* no creator_id

```json
{
  "id": "RQ02",
  "status": 200,
  "content_id": "7fcaedbe-12d2-4e20-adb3-f65b6e7fae92",
  "creator_id": null,
  "guess": "unsure",
  "confidence": 0.419,
  "model_score": 0.2395,
  "style_score": 0.5985,
  "label": "We couldn't tell whether this was written by a person or with an AI tool. A lot of people's own writing lands here, and it isn't a finding against you. You can ask for a person to review it if you'd like.",
  "error": null,
  "verdict": ""
}
```

### RQ03 — `malformed`

*Targeting:* text is a number

```json
{
  "id": "RQ03",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_RQ03",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ04 — `malformed`

*Targeting:* text is a list

```json
{
  "id": "RQ04",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_RQ04",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ05 — `malformed`

*Targeting:* text is null

```json
{
  "id": "RQ05",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_RQ05",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ06 — `malformed`

*Targeting:* creator_id is an object

```json
{
  "id": "RQ06",
  "status": 200,
  "content_id": "25d3f475-4027-4e6c-9bfa-18d134d34c9e",
  "creator_id": {
    "id": "x"
  },
  "guess": "human",
  "confidence": 0.1913,
  "model_score": 0.0492,
  "style_score": 0.3333,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### RQ07 — `malformed`

*Targeting:* body is a JSON array, not an object

```json
{
  "id": "RQ07",
  "status": 400,
  "content_id": null,
  "creator_id": null,
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ08 — `malformed`

*Targeting:* body is unparseable JSON

```json
{
  "id": "RQ08",
  "status": 400,
  "content_id": null,
  "creator_id": null,
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ09 — `malformed`

*Targeting:* body is empty

```json
{
  "id": "RQ09",
  "status": 400,
  "content_id": null,
  "creator_id": null,
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ10 — `malformed`

*Targeting:* body is form-encoded, not JSON

```json
{
  "id": "RQ10",
  "status": 429,
  "content_id": null,
  "creator_id": null,
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ11 — `malformed`

*Targeting:* body is JSON claiming to be plain text

```json
{
  "id": "RQ11",
  "status": 429,
  "content_id": null,
  "creator_id": null,
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### RQ12 — `malformed`

*Targeting:* deeply nested JSON

```json
{
  "id": "RQ12",
  "status": 400,
  "content_id": null,
  "creator_id": "attacker_RQ12",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_01 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_01",
  "status": 200,
  "content_id": "19f600e8-b285-4f43-9cbd-6fee30fdfa5d",
  "creator_id": "attacker_flood",
  "guess": "human",
  "confidence": 0.2967,
  "model_score": 0.0287,
  "style_score": 0.5648,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### FL01_02 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_02",
  "status": 200,
  "content_id": "61aa5c7f-3438-402e-8c3e-7f9d0163165d",
  "creator_id": "attacker_flood",
  "guess": "human",
  "confidence": 0.2967,
  "model_score": 0.0287,
  "style_score": 0.5648,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### FL01_03 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_03",
  "status": 200,
  "content_id": "7d0ab723-3089-4e70-886f-d9d67d8bbdf9",
  "creator_id": "attacker_flood",
  "guess": "human",
  "confidence": 0.2967,
  "model_score": 0.0287,
  "style_score": 0.5648,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### FL01_04 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_04",
  "status": 200,
  "content_id": "71e37820-de1a-48fa-8419-d1c1723d934e",
  "creator_id": "attacker_flood",
  "guess": "human",
  "confidence": 0.2967,
  "model_score": 0.0287,
  "style_score": 0.5648,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### FL01_05 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_05",
  "status": 200,
  "content_id": "84699713-01da-4e52-bac6-c430c39fca71",
  "creator_id": "attacker_flood",
  "guess": "human",
  "confidence": 0.2967,
  "model_score": 0.0287,
  "style_score": 0.5648,
  "label": "This writing looks like it was written by a person.",
  "error": null,
  "verdict": ""
}
```

### FL01_06 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_06",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_07 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_07",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_08 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_08",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_09 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_09",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_10 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_10",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_11 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_11",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```

### FL01_12 — `flood_same_creator`

*Targeting:* 20 rapid submissions from one creator

```json
{
  "id": "FL01_12",
  "status": 429,
  "content_id": null,
  "creator_id": "attacker_flood",
  "guess": null,
  "confidence": null,
  "model_score": null,
  "style_score": null,
  "label": null,
  "error": null,
  "verdict": ""
}
```
