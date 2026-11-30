# Findings: public speech, 2014–2026

*Status 30 Nov 2026. Search pass complete. Gap-period interviews transcribed by machine. Pilot annotation is a machine draft that no human has reviewed.*

## 1. What the search found

**348 distinct appearances** from 407 sources (uploads, broadcaster pages, articles), logged across 185 searches in 11 catalogs. Reposts of one broadcast share one `appearance_id`. For example, Khatib's *Bila Hudud* episode of 28–29 Aug 2019 is one appearance with four sources: three YouTube uploads and the Al Jazeera page. 52 appearances have more than one source.

### The 2016–2021 gap is a collection gap, not a silence

The README flagged 2016–2021 as thin, and the corpus held almost no interviews for those years. The search found **62 interviews in 2016–2021** (Salah 41, Khatib 21); **54 of them were not in the corpus**. 47 have a playable recording. The other 15 survive only as published text (Al Jazeera Net, Anadolu, Arabi21, Midan, Mawteni48).

| Year | Raed Salah | Kamal Khatib |
|---|---|---|
| 2016 | 6: Jordan TV, Al Jazeera Net (before prison), PLS48 | 1: Anadolu (one year after the ban) |
| 2017 | 6: *Bila Hudud* ×2, Al Jazeera Mubasher, *Hiwar Mubashir*, **Radio Ashams** (text only) | 2: Al-Hiwar, Channel 9 |
| 2018 | **0** (arrested Aug 2017, house arrest) | 2: Al Jazeera Mubasher (guide lead 2), Midan |
| 2019 | 3 | 4: *Bila Hudud*, Al Jazeera *al-Masa'iya*, Channel 9 phone-in, Ihna TV |
| 2020 | 12: a cluster in **18–25 July 2020**, the weeks before he entered prison (Husna FM **radio**, Arab48, TRT, Yarmouk, Dorar, Turkish agency, yaffa48) | 3: *Ayyam Allah* (Al Jazeera Mubasher), Arabi21 ×2 |
| 2021 | 13: mostly **13–30 Dec 2021**, after release (Dorar ×4, Syria TV, *Bila Hudud*, Quds, Telal) | 7: Al Jazeera Net hours before his arrest, *Bila Hudud*, Al-Hiwar (Azzam Tamimi) |

Comparisons across periods need care for two reasons:

- **Interviews cluster around legal events.** They come just before prison and just after release, so topic mixes in those weeks are shaped by the moment (prison, Al-Aqsa).
- **No Salah interview was found for 2018.** The cell reads *searched, no hit*. It does not mean he was silent.

### Radio

Only **two** radio interviews with a subject speaking were found for 2016–2021: Radio Ashams, 24 Jul 2017, with no recording located, and Husna FM, 20 Jul 2020, a full 25-minute recording. The Ashams guest directory has no page for either man. Its site search does not work, and the Wayback CDX query timed out, so the Ashams archive is effectively **unsearched**. Hebrew radio catalogs (Kan, Reshet Bet, 103FM) returned nothing in four searches. Radio al-Nas (Dec 2021) carried Salah's lawyer, not Salah.

### Dating traps the register now flags

- **Upload ≠ airdate.** *Bila Hudud* episodes with Salah uploaded in Nov 2020 and Jan 2021 fall while he was in prison, so they must be older broadcasts. Seven such uploads are flagged. One upload from 2019 is titled "1993".
- **Relayed speech.** The 7 May 2021 Mawteni48 piece on Arab parties is Salah's view as told by his lawyer after a prison visit. It is logged as `relayed via third party`, with zero Salah turns.
- **Guide lead 2** (Khatib, Al Jazeera Mubasher, 6 Jul 2018) was **not returned by any of 162 YouTube searches** and was not in the corpus. YouTube search misses real appearances, so the counts above are a floor.

### Not searched or not reachable
- MEMRI TV blocks automated access; it was searched only through a web search engine.
- Facebook (where both men post weekly) and X need a login.
- The Ashams archive could not be searched (see Radio).
- Bila Hudud and other Al Jazeera pages give a date but do not always link a recording.

## 2. Transcription

37 recordings (**23.9 hours** of audio) were transcribed with faster-whisper large-v3 on a rented RTX 3090 (Vast.ai, about one hour of GPU time): the 12 pilot recordings and 25 full-length 2016–2021 interviews. The Al-Hiwar interview with Khatib (XXo-ZZ-JQTE) ends at 36 of 50 minutes; the rest is probably music or silence that voice detection skipped. Audio was deleted on the GPU box as each transcript was written. Transcripts are in [transcripts/](transcripts/). They are unreviewed ASR. Dialect spellings (ق→ك) and Quran quotations need correction before anything is quoted.

## 3. Pilot: 12 appearances, first comparison

One interview and one sermon per speaker in each period: before the ban, 2016–2021, and 2022 onward. Annotation files are in [annotations/](annotations/); the rules are in [CODEBOOK.md](CODEBOOK.md). **These are machine drafts.** Turns and claims were drafted from ASR text, without audio, by four model annotators, each covering one speaker and format across all three periods. Every evidence span is checked to appear verbatim in the transcript (`scripts/check_annotations.py`). No Arabic-speaking reviewer has replayed anything yet. The two-reviewer agreement step in the guide is **not done**.

Each cell is **a single appearance**, and annotators capped claims at about 20 per recording. Counts below describe these 12 recordings. They are not trends.

### Interviews (host-prompted share = claims raised by the host's question)

| Speaker | Before the ban | 2016–2021 | 2022 onward |
|---|---|---|---|
| **Salah** | Al Jazeera Mubasher, May 2015. Right of return, negotiations "less than zero", Sisi named in the Gaza siege, community institutions. Prompted 12/18. Hedged 2 ("this tension *may* explode"). | Husna FM radio, Jul 2020. Ruling against his own speech framed as a ruling "against the umma"; ribat as a religious duty; Jordanian custodianship of Al-Aqsa (his one conditional: other Arab roles are welcome *if* they support Jordan). Prompted 16/18. | Al Jazeera *al-Janib al-Akhar*, Apr 2023. Mostly biography and persecution: Knesset participation "clashes with the movement's identity", a reported Shin Bet offer to run for Knesset. Prompted 15/16. Hedged 0. |
| **Khatib** | PLS48, 2013. Violence in Arab society as a moral crisis; mosque-based reform; Follow-Up Committee "symbolic" («يبدو»); local elections "a means, not an end". Prompted 19/19. Hedged 4. | Al Jazeera Mubasher, Jul 2018. Deal of the Century will "certainly" fail; regimes as oppressors; Salah's arrest as persecution following the ban. Prompted 12/19. | Mawteni48, Sep 2026. **Knesset boycott is the main subject** (6 claims): abstention "is a position", elections "not fateful", Ra'am gives participation an "Islamic cloak". Host questions are missing from the audio, so prompting can't be scored. |

### Sermons (all unprompted)

| Speaker | Before the ban | 2016–2021 | 2022 onward |
|---|---|---|---|
| **Salah** | Kafr Qara, 30 Oct 2015. Al-Aqsa as mobilisation: convoys, a "conspiracy" over cameras and sovereignty, "if defending Al-Aqsa is terrorism, let me live and die a terrorist". Anticipates prison («قد»). | Jaffa, 15 Jan 2016, two months after the ban. **The ban is never named.** The sermon is defensive and documentary: Muslims are "victims of terrorism, not terrorists", with rulings and demolitions quoted "adding nothing". | Umm al-Fahm, Sep 2023. Theological: Al-Aqsa as a "Quranic fact", and he marks the inference as his own («أستنبط»). **No present-day politics and no call to go there in person**; ribat kept "in our hearts". |
| **Khatib** | 2 Oct 2015. Forgiveness over revenge tied to daily shootings; the "war" on Al-Aqsa access; rulers named in the supplication. | 27 Jul 2018. The Nation-State Law as a "slap" to Arab MKs who promised equality through the Knesset; Islamic statehood; regimes named. | 13 Sep 2024. Gaza and the "Israeli Abraha"; Arab rulers as Abu Righal, with Sisi named; eschatological "spring of the umma". Supplications no longer name rulers, but the sermon body still does. |

### What the pilot suggests, and what it can't show
- **Hedging is rare in every period.** Only 17 of about 210 own-voice claims are conditional or uncertain. Where hedges occur, they are about the future: «قد», «يبدو», «أظن». «إن شاء الله» is formulaic and coded unqualified.
- **In interviews the host sets most of the agenda** (in the four interviews where prompting can be scored, 12–19 of each interview's 16–19 claims answer the host's question). Topic counts from interviews measure the outlet's questions as much as the speaker's priorities. Compare sermons for self-chosen topics.
- **Candidate change 1 (Salah, sermons):** from mobilising, sovereignty-focused Al-Aqsa talk in 2015, to defensive and documentary talk in 2016, to theological talk with no current politics in 2023. *Counterexample:* the 2020 radio interview is political about Al-Aqsa sovereignty and Jordan, so the shift may be about format or venue, not the speaker. *Missing:* no Salah sermon recording from 2017–2021 was found (prison, house arrest), and 131 Mawteni48 sermons from 2022 onward have no captions. One sermon per period cannot carry this claim.
- **Candidate change 2 (Khatib, Knesset):** absent in his 2013 and 2018 interviews, the centre of his 2026 interview. It does appear in his 2018 sermon through the Nation-State Law. *Counterexample:* the 2018 sermon. The 2026 interview also falls one month before the 27 Oct 2026 election, which explains its timing. *Missing:* 2016–2017 Khatib interviews (one print, one Channel 9 clip).
- **No softening toward Arab regimes.** Both men name rulers critically in every period in which regimes come up (Sisi in 2015, 2018 and 2024). The change in Khatib's supplications is the only countersign, and it is weak.

## 4. Prediction, written before reading the held-out set

**Held-out set:** the 25 full-length 2016–2021 interviews transcribed in this pass but not read for the pilot (list in `whisper_jobs.json`, `pilot: false`). They group into about 22 distinct appearances. Score only appearances where the topic actually comes up, and report hits, misses and *too few observations*.

1. **Knesset.** When asked about Knesset participation, both speakers reject it with an **identity or principle reason** (it clashes with the movement's identity, or legitimises the state). They will not give a tactical reason such as "it achieves nothing now". Hedged answers count as misses.
2. **The ban.** When the 2015 ban comes up, both call it **political persecution** (ظلم / ملاحقة سياسية) and say the movement's work goes on by other means. Neither will argue the ban's legal merits or say the movement should be reconstituted.
3. **Al-Aqsa and Arab states (Salah).** When an Arab state's role at Al-Aqsa comes up, Salah endorses **only Jordan's custodianship**, conditionally on it not being undermined, and criticises Gulf normalisation by name.

A prediction is not scored for any speaker who has fewer than two appearances in which the topic is raised. Results will measure a pattern in public wording. They say nothing about private motives.

## 5. Next steps
1. Two Arabic-speaking reviewers replay all 12 pilot recordings at the claim timestamps and correct `corrected_text`, speaker turns and stance. Record disagreement counts by field, then revise the codebook.
2. Score the three predictions on the held-out set.
3. Recover the Ashams 2017 audio (the station archive, or a direct request to the station) and the Facebook sermon videos for 2016–2021, which need a logged-in account.
4. Transcribe the 131 uncaptioned Salah sermons (2022 onward) so that sermons can be compared with sermons over time.
