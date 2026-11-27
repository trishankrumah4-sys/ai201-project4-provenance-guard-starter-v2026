"""
Signal two: the style signal. ← YOU BUILD THIS IN MILESTONE 4

Signal one reads the text for meaning. This one measures it *as text* — the
shape of it, without understanding a word.

Three measures are stubbed below because the brief names those three. They are
stubs, not implementations: what they compute is yours, and so is how you
combine them.

    sentence_length_spread   do sentences vary in length, or march in step?
    type_token_ratio         how much of the vocabulary repeats?
    punctuation_density      how much punctuation, and how varied?

Why these might differ between human and AI writing: generated prose tends
toward even, mid-length sentences and a narrower band of vocabulary, because
that's what "most likely next word" produces on average. Human writing is
lumpier — a three-word sentence next to a forty-word one.

⚠️ **The blind spot, which you have to name in Milestone 1.**

This signal cannot read. It has no idea what the text says. Anything that
changes the shape without changing the substance moves it — adding typos,
breaking up sentences, pasting in a quotation. That is a very cheap thing for
someone to do on purpose, and unit 8's attack set will do it to you.

Build each function on its own and call it from a terminal before you wire
anything together:

    python stylometry.py "some text to look at"
"""

import re
import statistics


def sentences(text: str) -> list[str]:
    """Split into sentences. Rough and good enough — given to you."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p.strip()]


def words(text: str) -> list[str]:
    """Split into lowercase words, punctuation stripped. Given to you."""
    return re.findall(r"[a-z0-9']+", text.lower())


# ── The three measures — YOU BUILD THESE ─────────────────────────────────────

def sentence_length_spread(text: str) -> float:
    """
    How much sentence length varies. ← TODO

    Returns:
        A float. Decide yourself what scale it's on and which direction means
        "more human" — then write that down, because your combining rule
        depends on knowing it.

    A hint on what you're reaching for: the standard deviation of sentence
    lengths, probably divided by the mean so a long text and a short one are
    comparable. `statistics.stdev` is imported for you.

    Watch the edge case: a one-sentence submission has no spread at all, and
    `stdev` raises on fewer than two values. Decide what that should return
    before the attack set decides for you.

    Mine: stdev of the word count per sentence, divided by the mean (the
    coefficient of variation). 0.0 = every sentence the same length. Higher =
    more varied = more human-like. Fewer than 2 sentences returns 0.0.
    """
    lengths = [len(words(s)) for s in sentences(text)]
    lengths = [n for n in lengths if n > 0]
    if len(lengths) < 2:
        return 0.0
    mean = statistics.mean(lengths)
    return round(statistics.stdev(lengths) / mean, 4)


def type_token_ratio(text: str) -> float:
    """
    Unique words over total words. ← TODO

    Returns:
        A float between 0 and 1. Higher means more varied vocabulary.

    Worth knowing before you rely on it: this measure falls as text gets
    longer, because common words repeat. Two texts of different lengths aren't
    directly comparable on it, and if your test inputs vary a lot in length,
    that alone can look like a signal.

    Mine: unique words / total words. 0 words returns 0.0.
    """
    tokens = words(text)
    if not tokens:
        return 0.0
    return round(len(set(tokens)) / len(tokens), 4)


def punctuation_density(text: str) -> float:
    """
    How much punctuation, relative to length. ← TODO

    Returns:
        A float. Whether you count all punctuation or only some kinds — commas,
        semicolons, dashes — is a real choice. Semicolons and em dashes are
        more interesting than full stops, because they vary more between
        writers.

    Mine: punctuation marks per word. Ordinary marks (. , ! ? " …) count 1;
    the more distinctive ones (; : — – ( )) count 2. Apostrophes and hyphens
    inside words aren't counted. 0 words returns 0.0.
    """
    tokens = words(text)
    if not tokens:
        return 0.0
    marks = sum(1 for ch in text if ch in _ORDINARY_PUNCT)
    marks += 2 * sum(1 for ch in text if ch in _DISTINCTIVE_PUNCT)
    return round(marks / len(tokens), 4)


_ORDINARY_PUNCT = set('.,!?"…“”')
_DISTINCTIVE_PUNCT = set(";:—–()")


# ── Combining them ───────────────────────────────────────────────────────────

def style_signal(text: str) -> float:
    """
    The style signal as a 0–1 score. **Higher means more likely AI.** ← TODO

    Combine your three measures into one number. Same direction as
    `detector.model_signal`, so that `scoring.combine_signals` can treat them
    the same way — if one of your signals runs backwards, everything above it
    is wrong in a way that's hard to see.

    Two things to decide and write down:

      1. Which direction each measure points. Low spread means more AI-ish, so
         it needs flipping. Work out which of your three need that.
      2. How to get each onto a comparable scale. A raw type-token ratio sits
         between 0 and 1; a raw punctuation count doesn't. Adding them
         unscaled means whichever has the bigger numbers wins by default.

    Test it on the four calibration inputs from Milestone 4 — clearly AI,
    clearly human, plain conventional human writing, lightly-edited AI — before
    you trust it. Plain and ordinary, not formal: formal prose reads as *human*
    to signal one, and it is plain writing that gets accused.

    Mine: each measure is mapped onto 0–1 with clamped linear scaling, flipped
    so that higher = more AI-like, and the three are averaged equally.

        measure                 AI-like end (1.0)   human-like end (0.0)
        sentence_length_spread  0.0                 0.8 or more
        type_token_ratio        0.60 or less        0.95 or more
        punctuation_density     0.05 or less        0.25 or more

    Why these ranges: on the Milestone 3 texts, spread ran from 0.04 (AI) to
    1.08 (casual human), so 0.8 marks "clearly varied". Short texts all have a
    type-token ratio around 0.80–0.85, so its range is narrow and this measure
    moves the score only a little. Punctuation per word sat between 0.12 and
    0.16 on all three, so 0.05–0.25 brackets that with room either side.
    """
    spread = _scale(sentence_length_spread(text), ai_end=0.0, human_end=0.8)
    ttr = _scale(type_token_ratio(text), ai_end=0.60, human_end=0.95)
    punct = _scale(punctuation_density(text), ai_end=0.05, human_end=0.25)
    return round((spread + ttr + punct) / 3, 4)


def _scale(value: float, ai_end: float, human_end: float) -> float:
    """Clamped linear map: `ai_end` -> 1.0 (AI-like), `human_end` -> 0.0."""
    score = (human_end - value) / (human_end - ai_end)
    return min(max(score, 0.0), 1.0)


if __name__ == "__main__":
    import sys

    text = " ".join(sys.argv[1:]) or (
        "The system works well. It handles most cases correctly and provides "
        "good results. Users generally find it easy to use and understand."
    )

    print(f"{len(sentences(text))} sentences, {len(words(text))} words\n")
    print(f"sentence_length_spread   {sentence_length_spread(text)}")
    print(f"type_token_ratio         {type_token_ratio(text)}")
    print(f"punctuation_density      {punctuation_density(text)}")
    print(f"style_signal             {style_signal(text)}   (higher = more likely AI)")
    print("\nAll zeros? These are stubs — Milestone 4 is where you build them.")
