# Javanese Modern: Phase 1 extraction

Structured data extracted from the 2007 *Javanese Familiarization Course (200 hrs)*
(I Corps Foreign Language Training Center, Fort Lewis WA, for SOF Language Command).
The source folder `../Javanese - 200hr Course` is read only and is never modified.

## Rebuild

Uses Python 3 from `/usr/local/bin/python3` (the `/usr/bin/python3` stub needs Xcode tools).
Standard library only; no installs needed.

```bash
cd "/Users/lennart/Desktop/Claude/Javanese Modern"
/usr/local/bin/python3 -I scripts/extract.py "../Javanese - 200hr Course" .
/usr/local/bin/python3 -I scripts/build_media.py "../Javanese - 200hr Course" .
/usr/local/bin/python3 -I scripts/image_analysis.py .
```

## Output

| File | Contents |
|---|---|
| `data/course.json` | 20 lessons → ordered pages → activities (number, instruction, type, blocks). Titles (EN + JV) and learning objectives. |
| `data/items.json` | 1,312 audio-linked items: Javanese text, English gloss, speaker/label, kind (word/phrase/sentence/cloze/number/untranscribed), audio id, how the gloss was found. |
| `data/vocabulary.json` | 757 entries from the lesson vocabulary lists; 398 matched to a recording. |
| `data/readings.json` | Cultural readings from each lesson intro (Javanese + English paragraphs, captions, images). |
| `data/grammar.json` | 31 grammar notes, tied to lesson and activity. |
| `data/answer_keys.json` | 118 answer-key sections by exercise number. |
| `data/audio_manifest.json` | 1,306 clips: stable id → original file, duration, number of references. 115 min total. |
| `data/image_inventory.json` | 392 unique images (from 554 references); 71 real photos with a visual review and recommendation. |
| `data/voice_test_set.json` | 20 items for the ElevenLabs pilot, chosen to cover hard sounds (retroflex dh/th, final -a, -ng, glottal -k), numbers, questions and Krama honorifics. |
| `data/voice_test_rating.csv` | Rating sheet for a native speaker (3 voices × 20 items). |
| `data/report.json` | Counts and everything flagged for review. |
| `media/audio/` | All clips copied as `<audio-id>.mp3` (mono, 22 kHz, 56 kbps, not re-encoded yet). |
| `media/images/` | The 71 photos, deduplicated. |

## Quality notes

- **English glosses**: 959 of 1,312 items have one. A random check of 40 found 39 correct (about 95%).
  Glosses found via the row above (`gloss_method: row-above`) are the least reliable.
- **Without gloss (353)**: mostly Javanese-only answer sentences and exercise prompts. These need translating in Phase 2.
- **Untranscribed (88)**: audio links whose link text is just "1.", "A.", "PLAY AUDIO", etc. These are listening
  exercises. Transcribe them with speech-to-text and have a native speaker check the result.
- **Register**: almost all of the content is Krama; a few Ngoko phrases appear (*Kepriye kabare?*, *Apik!*) without
  explanation. Spelling varies (*kula/kulo*, *punika/puniko*, *griya/gria*).
- **Activity gaps**: L03 #7, L07 #12, L10 #7, L14 #2–3 and L16 #7 do not appear in the source pages.
- **Rapid Rote decks (.b4u)**: not parsed. Their text is encoded; the same words are in the HTML.
- **Images**: 28 to keep as reference, 28 to regenerate, 4 outdated (pre-2016 rupiah), 11 to drop
  (private snapshots, wrong country, slot machine, checkpoint search).

## Anki deck

`python3 -I scripts/build_anki.py` → `exports/Javanese_Krama_Course.apkg` (34 MB). Standard library only.

- 1,238 notes: 872 items with the **original native recording** + 366 vocabulary-list entries without audio.
  Left out: items without English (353), untranscribed clips, duplicates.
- Two cards per note: **Listen** (recording → meaning; only with audio) and **Recall** (English → Javanese + recording).
  2,110 cards in total, one subdeck per lesson, new cards in course order.
- Tags: `L01`…`L20`, `word`/`phrase`/`sentence`, `krama`, `audio`/`no-audio`, and `check-gloss` on 319 notes whose
  English was matched by the "row above" layout (the least reliable match; review these in Anki's browser).
- IPA from `data/ipa_lexicon.csv` on the back where available (302 notes); the L20 transcript correction is noted on its card.
- Stable note IDs/GUIDs: re-importing a rebuilt deck updates existing notes and keeps review history.

## Voice pilot (ElevenLabs): stopped 2026-11-27

**Decision: synthetic voices are dropped.** The course uses the original native recordings only. The notes below are
kept for reference; nothing in `media/tts_pilot/` is part of the course. Still useful from this work:
`data/ipa_lexicon.csv` (IPA for card backs), `data/corrections.json` (source transcript fix), `scripts/trim_audio.py`.

Chosen voices (Voice Library, need a paid plan for API use), both on `eleven_v3` with language code `jv`:

| Track | Voice | Voice ID |
|---|---|---|
| `ujang` | Ujang (male) | `KCiLcCPs7bkrLUKGPXsU` |
| `putri` | Putri Maharani (female) | `I7sakys8pBZ1Z5f0UhT9` |

Earlier trial tracks A (George, v3), B (Laura, v3) and C (George, multilingual_v2, which rejects `jv`) stay in
`media/tts_pilot/` for reference but are no longer on the page.

Open `voice_pilot.html` in a browser to compare against the original recordings, rate 1–5 and export a CSV
(`scripts/build_pilot_page.py` rebuilds it). Five Ujang clips are marked "check length": they are unusually long
for single words and may contain pauses or extra sounds.
The request log is in `data/tts_pilot_log.json`. The API key is TTS-only, so it cannot list models or voices.
The original recordings are not padded with silence: many say the word twice (drill format), so do not trim them.

### Round 2 (2026-11-27)

Round 1 native ratings: Ujang 3.9, Putri 3.7 (`data/voice_pilot_ratings_round1.csv`). Fixes applied in round 2:

- `scripts/respell.py` rewrites the TTS input only: open final *a* → *o* (and the penultimate *a* before it),
  e.g. *sanga → songo*, *menapa → menopo*; *dh → d* for Putri only; *Seket → Sĕkĕt* as an experiment.
- `data/corrections.json` fixes L20-p06-i003 (*punapa* → *menapa*, as in the recording).
- `scripts/trim_audio.py` trims leading/trailing silence and end-of-clip clicks and encodes AAC `.m4a`
  (macOS has no MP3 encoder). ElevenLabs clips lost about 35% of their length, mostly trailing silence.

Round-2 clips: `media/tts_pilot/{ujang,putri}_r2_trim/`. `voice_pilot.html` now shows round 2 with the round-1 score
and the exact text sent under each clip.

### Round 3 (2026-11-27)

Round 2 ratings: Ujang 4.4, Putri 4.3 (`data/voice_pilot_ratings_round2.csv`). IPA for all test words is in
`data/ipa_lexicon.csv` (10 from Wiktionary, the rest derived from Wikipedia's Javanese phonology rules).
Round 3 regenerates the 7 weak items with two variants each (`data/voice_round3.json`, `scripts/tts_pilot.py variants`):
accent spellings (*Sèket*, *Sèndhok*, *Ênêm*) and pauses via punctuation. The `speed` voice setting had little or no
measurable effect on `eleven_v3`. Rate on `voice_pilot_round3.html`.

Round 3 results (`data/voice_pilot_ratings_round3.csv`): the best version of every item now scores 4 or 5,
except *Seket* (3). The approved TTS input and clip per item and voice are in `data/tts_lexicon.json`
(ties go to round 3, which fixed the round-2 comments). What worked:

- Hyphenating short two-syllable words: *Se-tu*, *ti-gan* (an ellipsis pause, *Sê... tu*, was too slow).
- A comma between number words: *Enem, likur* (Ujang). Marking schwa with *ê* made things worse.
- Accent spelling *Sèndhok* for Ujang; plain *Sendok* for Putri.
- The a→o respelling (*songo*, *menopo*).

### Round 4 (Seket only)

Four spellings per voice for /sɛ.kət/ (`data/voice_round4.json`): *Sèk-et*, *Sèkət*, *Sek-kut*, *Seck-et*.
Rate on `voice_pilot_round4.html` (`python3 -I scripts/build_round3_page.py 4` rebuilds it).
Result: Putri approved with *Sèkət.* (4).

### Round 5 (Seket, Ujang only)

`voice_pilot_round5.html`: *Secket.*, *Seckət.*, and a voice-changer clip: Putri's approved recording re-voiced as
Ujang with `scripts/tts_pilot.py convert` (speech-to-speech, `eleven_multilingual_sts_v2`; the API key needs the
speech_to_speech permission). The voice changer keeps the source timing (0.66 s → 0.67 s).
Result: *Secket.* scored 5; *Seckət.* and the voice-changer clip both scored 1.

### Pilot result

All 20 test items are approved for both voices (`data/tts_lexicon.json`): Ujang 4.7, Putri 4.6, nothing below 4.
Five items need different input per voice (*songo*, *Sèndhok/Sendok*, *Enem, likur*, *Secket/Sèkət*, *badhe/bade*),
so the full batch needs a per-voice exception list on top of the general rules, plus native spot checks.
The voice changer did not carry a good pronunciation across voices here, so don't rely on it as a fallback.

## 100-item sample (2026-11-27)

`scripts/tts_rules.py` turns course text into per-voice TTS input: notation clean-up (`(=asal)`, `A = B`, `A/ B`),
approved word exceptions, a→o respelling, dh→d for Putri, commas between number words for Ujang. It reproduces all
40 approved pilot inputs (`python3 -I scripts/tts_rules.py`).

`data/sample100.json`: 5 items per lesson (36 words, 34 phrases, 30 sentences), none from the pilot; in 52 a rule
changes the text. 200 clips (3,655 characters) in `media/tts_pilot/{ujang,putri}_s100_trim/`.
Automatic length check (`data/sample100_qa.json`) flagged one clip: Ujang's *nomer gangsal, welas*, where the
number comma splits a compound number (fifteen) and adds a long pause. Rate on `voice_sample100.html`
(`scripts/build_sample_page.py` rebuilds it).

## Secrets

API keys go in `.env` (git-ignored), never in scripts or data files.
