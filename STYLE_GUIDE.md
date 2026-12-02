# Style guide: Basa Jawa · Krama

One page. Every learner-facing text in the app follows it: lesson intros, goals, tips, scene settings, English
translations. The critic pass checks against this page.

## Who we write for

An English speaker, adult, curious, maybe visiting Java, married into a Javanese family, or working there. No military
context. Assume no linguistics: never say "morpheme", "copula", "affix" without explaining it in passing, and never show IPA.

## Voice

- **Talk to the learner**: "you", short sentences, contractions are fine ("you'll", "don't").
- **Warm, plain, a little dry.** Like a friend who speaks Javanese explaining over coffee. No hype ("Amazing!"), no
  textbook throat-clearing ("In this lesson we will learn…", "It is important to note that…").
- **Show, then name.** Lead with an example, then the rule in one line. A tip is at most ~60 words plus examples.
- **Say why when it helps.** "You'll hear *sugeng ndalu* both as a greeting and when leaving at night" beats a table.
- **Be honest about uncertainty.** If usage varies by region or speaker, say so in one clause.

## Goals

Write them as can-do statements the learner can check: "Say where you're from", not "Possessive pronouns".
Four to six per lesson.

## English translations

- Natural English a person would actually say, matching the Javanese's tone: *Sae-sae kemawon* → "Fine, thanks."
  Not over-literal ("Good-good only"), not freer than the Javanese (don't add "too" if the Javanese has no *ugi*).
- One meaning per line. If a line's Javanese has two sentences, the English has the same two.
- Names: keep *Pak / Bu* as is ("Pak Harto"), don't turn them into "Mr."
- Glosses for single words are short and lowercase: "he, she", "to live (in)".

## Javanese spelling

Standard modern Latin spelling (as in current dictionaries), applied course-wide by `data/spelling.json`:

- **a, not o**: *kula, punika, punapa, tiyang* (written *a* is said like *o* here; the Guide explains it).
- **enjing**, not *injing*; **inggih** (yes); **dh / th** kept where the standard has them (*gadhahan*).
- **j, not dj** (pre-1972 spelling): *Jono, Jogja*. Place names as Indonesians write them today: *Madiun, Yogyakarta / Jogja*.
- No editorial clutter in learner text: no "Hey/Eee", "(=asal)", slashes. Variants go in a tip instead.
- We only respell; we never change *what is said*, because the text must match the recording. Wording changes wait for
  new audio (dialogue voice generation) or a native-speaker correction (`data/corrections.json`).

## Scenes

- Settings are one or two sentences of everyday life: who, where, what's going on. Present tense.
- A scene must make sense as a conversation. If the source is really a drill that contradicts itself, split it into
  short exchanges with different speakers, or drop the lines from the scene (they stay in the sentence list).
- Ngoko lines get a short note the first time they appear.

## Krama details worth a tip

- Politeness depends on the person you speak to *and* the person you speak about (Krama inggil for others: *asma*
  vs. *nami*). Mention it when a lesson's language touches it; don't pile it all into Lesson 1.

## Review flags

Anything a native speaker should confirm goes in the lesson file's `review` list as a plain question. Never present
an unconfirmed claim as certain in the app; soften it or leave it out until checked.
