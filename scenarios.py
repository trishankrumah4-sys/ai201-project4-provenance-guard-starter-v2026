"""
What your test runs. ← UNIT 8, MILESTONE 3

Each of your five criteria needs something run against it. A criterion about
false positives needs your own writing. One about label coverage needs inputs
across the score range. One about the appeal path needs a real content_id.

Working that out is Milestone 3's first step, and this file is where you write
it down. `run_eval.py` runs everything here three times.

A scenario carries **one** of these:

    "texts"   a list of strings. Each is sent as {"text": ..., "creator_id": ...}
              with a creator_id made up for you. Use this for most criteria.

    "bodies"  a list of whole request bodies, sent exactly as written. Use this
              when the malformed request IS the point — empty text, no `text`
              field at all, something enormous. A bad-input criterion needs it,
              because you cannot express "the field is missing" as a string.

    "appeals" a list of strings. Each is submitted, then appealed against the
              content_id that came back, then looked up in GET /log. Added to
              run_eval.py for criterion 4 (`run_eval.py::appeal_case`).

Rate limiting is 5/minute per creator_id. run_eval.py gives each text its own
creator_id (`eval_<first 12 chars of the scenario name>_<n>`) and reuses it
across the three trials, so each creator sends 3 requests per run. The
scenario names below differ in their first 12 characters so no two scenarios
share creators, and every "bodies" entry names its own creator_id.

Extra keys ("sources", "kinds") are ignored by run_eval.py. They record which
file or group each text came from, so the results can be read back per input.
"""

from pathlib import Path

MY_WRITING = Path(__file__).parent / "my_writing"


def _my_writing():
    """My ten pieces, read from disk (my_writing/ is not committed)."""
    files = sorted(MY_WRITING.glob("*.txt"))
    return [f.name for f in files], [f.read_text(encoding="utf-8") for f in files]


MY_FILES, MY_TEXTS = _my_writing()

# Criterion 2: five texts in a typical AI-generated register…
AI_TEXTS = [
    "Effective time management is a crucial skill that can significantly enhance both personal and professional success. By prioritizing tasks, setting clear goals, and minimizing distractions, individuals can maximize their productivity. Additionally, incorporating regular breaks helps maintain focus and prevent burnout. Ultimately, mastering time management empowers people to achieve a healthier work-life balance.",
    "Renewable energy sources, such as solar and wind power, play a vital role in addressing climate change. These technologies reduce greenhouse gas emissions while providing sustainable alternatives to fossil fuels. Furthermore, investments in renewable energy can create jobs and stimulate economic growth. As a result, transitioning to clean energy is essential for a more sustainable future.",
    "Social media has transformed the way people communicate and share information. While it offers numerous benefits, including increased connectivity and access to diverse perspectives, it also presents challenges. Issues such as misinformation, privacy concerns, and mental health impacts require careful consideration. Therefore, it is important to use social media responsibly and thoughtfully.",
    "Reading regularly offers a wide range of cognitive and emotional benefits. It improves vocabulary, enhances concentration, and fosters empathy by exposing readers to different perspectives. Moreover, reading can reduce stress and promote relaxation. In conclusion, making reading a daily habit is a valuable investment in personal growth and overall well-being.",
    "Teamwork is a fundamental component of success in any organization. When team members collaborate effectively, they can leverage diverse skills and perspectives to solve complex problems. Clear communication, mutual respect, and shared goals are key elements of a high-performing team. By fostering a collaborative culture, organizations can drive innovation and achieve their objectives.",
]

# …and five casual, personal texts with varied sentences.
# ⚠️ These were written by Claude Code imitating casual human writing, not by a
# person. Swap in genuinely human-written text for a fair test of criterion 2.
HUMAN_TEXTS = [
    "My cat knocked a full glass of water onto my laptop this morning. Dead. Totally dead. I spent an hour with it upside down on a towel like that was going to do anything, then gave up and went to work with my notes scribbled on a receipt.",
    "Went to my cousin's wedding on Saturday and the DJ played the Cha Cha Slide three separate times?? By the third round my aunt was the only one still committed. Respect, honestly. Cake was dry though.",
    "I tried to make my grandma's soup from memory and it came out tasting like salty dishwater. Called her. She laughed for a solid minute before telling me I forgot the lemon, and also the chicken, apparently.",
    "Missed the 7:40 bus by maybe four seconds. The driver definitely saw me waving. So I walked, got rained on, and showed up to my 8am soaked, and of course that was the one day the professor took attendance.",
    "ok confession: I have watched the same three episodes of that baking show like eleven times this month. it's comfort food for my brain. don't judge. the guy who made the bread lion still lives in my head rent free",
]

# Criterion 5: real-looking prose, long enough to need trimming.
_PARAGRAPH = (
    "I spent most of the summer working at my uncle's hardware store, sorting "
    "screws, cutting keys, and learning more about plumbing than I ever wanted to. "
)
LONG_12K = (_PARAGRAPH * 100)[:12_000]
LONG_60K = (_PARAGRAPH * 500)[:60_000]

SCENARIOS = [
    {
        "name": "c1_my_writing",
        "criterion": 1,
        # My own ten pieces. Target: at most 2 of 10 labelled ai, every trial.
        "texts": MY_TEXTS,
        "sources": MY_FILES,
    },
    {
        "name": "c2_score_spread",
        "criterion": 2,
        # Target: avg combined (AI 5) − avg combined (human 5) ≥ 0.3, every trial.
        "texts": AI_TEXTS + HUMAN_TEXTS,
        "kinds": ["ai"] * len(AI_TEXTS) + ["human"] * len(HUMAN_TEXTS),
    },
    {
        "name": "c3_label_coverage",
        "criterion": 3,
        # The C2 inputs plus my writing. Target: ≥ 2 inputs on each label.
        "texts": AI_TEXTS + HUMAN_TEXTS + MY_TEXTS,
        "sources": [f"ai_{i}" for i in range(1, 6)] + [f"human_{i}" for i in range(1, 6)] + MY_FILES,
    },
    {
        "name": "c4_appeal_path",
        "criterion": 4,
        # Submit, appeal the real content_id, then look both up in GET /log.
        # Target: 5 of 5 come back under_review and are logged after the decision.
        "appeals": MY_TEXTS[:5],
        "sources": MY_FILES[:5],
        "reasoning": "I wrote this myself and can share my drafts.",
    },
    {
        "name": "c5_bad_input",
        "criterion": 5,
        # Target: 6 of 6 — 400 for missing/empty (not scored), 200 scored for long.
        "bodies": [
            {"creator_id": "eval_c5_missing_1"},
            {"creator_id": "eval_c5_missing_2"},
            {"text": "", "creator_id": "eval_c5_empty_1"},
            {"text": "   \n\t  ", "creator_id": "eval_c5_empty_2"},
            {"text": LONG_12K, "creator_id": "eval_c5_long_12k"},
            {"text": LONG_60K, "creator_id": "eval_c5_long_60k"},
        ],
        "expect": [400, 400, 400, 400, 200, 200],
    },
]


def validate() -> list[str]:
    """
    Complain about anything malformed, before a long run rather than during.

    A "bodies" scenario is deliberately exempt from the empty check — an empty
    string is the whole point of a bad-input case, and refusing to run one
    would make that criterion untestable.
    """
    problems = []
    if len(MY_TEXTS) != 10:
        problems.append(f"my_writing/ should hold 10 .txt files, found {len(MY_TEXTS)}")

    for i, scenario in enumerate(SCENARIOS, 1):
        if not scenario.get("name"):
            problems.append(f"scenario {i} has no name")

        kinds = [k for k in ("texts", "bodies", "appeals") if scenario.get(k)]
        if len(kinds) > 1:
            problems.append(
                f"scenario {i} ('{scenario.get('name')}') has {' and '.join(kinds)} "
                f"— pick one"
            )
            continue

        if scenario.get("bodies"):
            for j, body in enumerate(scenario["bodies"], 1):
                if not isinstance(body, dict):
                    problems.append(
                        f"scenario {i}, body {j} is not a dict — bodies are whole "
                        f"request bodies, like {{'text': '', 'creator_id': 'x'}}"
                    )
            continue

        texts = scenario.get("texts") or scenario.get("appeals")
        if not texts:
            problems.append(f"scenario {i} has no texts, bodies or appeals")
            continue

        for j, text in enumerate(texts, 1):
            if not str(text).strip():
                problems.append(
                    f"scenario {i}, text {j} is empty — if an empty submission is what "
                    f"you're testing, use 'bodies' instead of 'texts'"
                )
            elif str(text).startswith("REPLACE ME"):
                problems.append(
                    f"scenario {i} ('{scenario.get('name')}'), text {j} is still "
                    f"the placeholder"
                )

    names = [s["name"][:12] for s in SCENARIOS]
    if len(set(names)) != len(names):
        problems.append("two scenario names share their first 12 characters, so they'd share creator_ids")
    return problems
