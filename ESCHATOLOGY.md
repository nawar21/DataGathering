# End-times discourse: Raed Salah and Kamal Khatib (preliminary)

**Status: preliminary, based on keyword detection plus a close reading of the highest-density items.** Formal coding (codebook, 30-item pilot, human agreement check) has not been done yet. This is Phase 8 of the brief run on the corpus as collected on 23 Sep 2026.

## Scope and coverage (read first)

Only texts that the two men authored or delivered are counted, not articles that merely mention them.

| Person | Articles (Mawteni48) | Sermons / videos | Telegram | Pre-ban web |
|---|---|---|---|---|
| Kamal Khatib | 296 (2020–2026) | 578 Friday sermons, 2022–2026 (YouTube auto-captions) | 66 months (2018–2026) | 10 items (2014–15) |
| Raed Salah | 236 (2022–2026) | not collected yet | none | 16 items (2014–15) |

- **P0 (pre-ban) and P1 (ban to Aug 2017) are almost empty.** The 2014–2017 Wayback collection is still running. Nothing below says anything about change *from* the pre-ban period yet.
- **Salah's Mawteni48 column begins after his release (Dec 2021).** The collection has no writing by him from 2016–2021. His sermons (on YouTube @mawteni48) are not collected yet.
- **Sermon text comes from YouTube's automatic Arabic captions.** Qur'an and hadith wording is often garbled, which lowers keyword recall.
- **Venue skew.** For Khatib, 2022–26 is dominated by sermons; for Salah, everything is written columns. Compare the two men with care.

## Method

- **Keyword scan.** The brief's term list was run over normalized Arabic (unified alef forms, ta marbuta treated as ha, diacritics removed): `scripts/esch_scan.py`, with outputs in `analysis/`.
- **Two measures:**
  - *Broad:* all terms.
  - *Strict:* drops five terms that in this corpus are mostly general religious or political vocabulary:
    - يوم القيامة (Day of Judgment: afterlife exhortation)
    - الفتن (usually *civil strife*)
    - وعد الله ("God's promise")
    - التمكين ("empowerment")
    - الخلافة الإسلامية (the historical Ottoman caliphate)
- **Violence-related hadith** (e.g. the Gharqad-tree hadith) are flagged for human review and not excerpted. The scan flagged none, but auto-caption errors may hide such passages. This needs checking against the audio or by manual review.

## Frequency by period (strict measure)

| Person | Period | Items | Items with end-times terms | Hits per 10k words |
|---|---|---|---|---|
| Khatib | P0 pre-ban (2014–Nov 2015, thin) | 10 | 0 | 0.0 |
| Khatib | P2 trial / imprisonment (to May 2021) | 42 | 16 (38%) | 7.9 |
| Khatib | P3 May 2021 – Oct 2023 | 439 | 50 (11%) | 2.6 |
| Khatib | P4 Oct 2023 – 2024 | 203 | 44 (22%) | 3.0 |
| Khatib | P5 2025–26 | 256 | 57 (22%) | 3.4 |
| Salah | P0 pre-ban (thin) | 16 | 0 | 0.0 |
| Salah | P3 2022 – Oct 2023 | 94 | 9 (10%) | 1.6 |
| Salah | P4 Oct 2023 – 2024 | 59 | 19 (32%) | 5.0 |
| Salah | P5 2025–26 | 83 | 20 (24%) | 4.7 |

**Khatib by venue, P3–P5:**

| Venue | Items with end-times terms | Hits per 10k words |
|---|---|---|
| Articles | 20–25% | 3.5–4.3 |
| Sermons | 6–20% | 2.3–3.4 |
| Telegram | 36–60% | 1.8–2.7 |

His Telegram items are month bundles, so the share of items there is inflated.

**Reading the numbers:**
- For both men, the share of texts using end-times language **rises after October 2023** compared with 2021–23.
- For Khatib, the **2020–21 articles are the densest**. That sample is small (42 items), and it coincides with his December 2020 article on Jesus's return, discussed below.
- Salah's density in 2024–26 is about three times his 2022–23 level.
- The earlier broad-measure spike for Salah in 2025 came almost entirely from a series of columns on the **historical caliphate**. That is a political-historical argument, not end-times prophecy, and is mostly excluded by the strict measure.

## What they talk about

### Kamal Khatib: named figures and signs, framed as consolation and certainty

- **Figures.** His most frequent strict terms are Jesus (عيسى عليه السلام, 118), the Dajjal (الدجال, 117) and the Mahdi (المهدي, 58). Next come "end of times" (آخر الزمان, 50), the hadith formula "the Hour will not come until…" (لا تقوم الساعة, 46), and the second promise of Surat al-Isra (وعد الآخرة, 25).
- **Jesus's return as confirmation of Islam.** In "السلام على عيسى، السلام على مريم… في القدس موعدنا" (25 Dec 2020), Jesus's descent "in the end of times" is presented as confirming Muhammad's message, and the hadith describing him defeating the Dajjal is quoted in full. The theme recurs in sermon clips (24 Dec 2022) and in "الشام الحنونة" (27 Dec 2024), which ties the Syrian events of late 2024 to the hadith that Jesus will descend "at the white minaret east of Damascus".
- **Hadith of the signs applied to the present.** Signs-of-the-Hour hadith are matched to current events:
  - Earthquakes: "the earthquakes will multiply", said after the 2023 Turkey–Syria earthquake (sermon, 10 and 12 Feb 2023).
  - Rulers: the *ruwaybida* and "the honest will be distrusted" hadith, applied to Arab rulers (sermon, 22 Mar 2024).
  - Oppression: "a calamity will befall my nation in the end of times from its rulers" (sermon, 29 Sep 2023).
- **Function.** The dominant functions are **consolation and hope**. Titles make this explicit: "الجولة جولتنا والمستقبل لنا والفرج قريب" ("the round is ours, the future is ours, relief is near"), "هي مسألة وقت فقط" ("it is only a matter of time"). Moral exhortation is second: a "small Dajjal" whose trial prefigures the "great Dajjal" (sermon, 20 Mar 2026).
- **Mirror framing of the other side (2026).** Several 2026 sermons describe *Israeli and American Christian-Zionist* end-times belief. Examples: a US ambassador "coming to check whether the signs of the saviour's descent have increased" (3 Apr 2026), and a US vice-president quoted as saying the Dajjal is among us (11 Sep 2026). These are presented as evidence that the conflict is a religious war ("إذا لم تكن هذه حربًا دينية فماذا…"). Here the end-times material describes the opponent's beliefs rather than making Khatib's own prediction.
- **Surat al-Isra (17:4–7).** Recited around Al-Aqsa and Nakba-anniversary sermons (Mar and Sep 2023). The "second promise" is presented as God's will that will be carried out. No date is attached, and agency is divine ("وعد الله… يريد أن يجريه").

### Raed Salah: fewer figures, more "caliphate on the prophetic method" and world-historical framing

- **Top strict terms:**
  - "on the prophetic method" (على منهاج النبوة, 37)
  - "return of the caliphate" (عودة الخلافة, 24)
  - the Dajjal (14)
- **The caliphate as promised return.** In "أعداء الخلافة الإسلامية هم أعداء النهضة الإسلامية العربية" (9 May 2025) he writes that the return of the caliphate "on the prophetic method is a true promise that will certainly come, because the Messenger of God gave us these glad tidings". The rest of that series is historical-political: who "bears the burden" of the fall of the Ottoman caliphate and of the Nakba.
- **Current leaders placed in an end-times sequence, with a hedge.** In "المطلوب عالميا بعد وقف إطلاق النار بغزة" (14 Feb 2025) he writes: "it appears to me, *and God knows best*, that Trump is one of the last tyrants who precede the appearance of the Dajjal". He appeals to "the jurisprudence of *malahim* and *fitan*". This is the clearest instance in the corpus of linking a named current figure to the end-times sequence.
- **Fitna mostly means internal strife.** Most of Salah's uses of الفتن concern Palestinian or Arab internal strife. Examples are the civil-peace charter (18 Feb 2022) and "this blind Palestinian fitna" in Jenin (17 Jan 2025). That is ordinary Arabic usage, not end-times usage.

## Predictions tracker

| Date | Who | Claim | Specificity | Later handling in the corpus |
|---|---|---|---|---|
| 4 Feb 2022 | Khatib (article) | Presents Sheikh Bassam Jarrar's reading that Israel's end begins in 2022 ("زوال إسرائيل 2022"), set against an Israeli writer's opposite view | Explicit date, attributed to Jarrar. Khatib's own conclusion is general: "I am certain we are closer to relief" | No later mention of Jarrar or the 2022 date by either man was found. It appears dropped rather than revised. |
| 13 May 2022 | Khatib (article) | Cites Israeli fears of the "curse of the eighth decade" (Israel not reaching 80) | Time-frame attributed to Israeli discourse | Not revisited in collected material. |
| 14 Feb 2025 | Salah (article) | Trump "among the last tyrants before the Dajjal" | No date; hedged ("والله أعلم") | Single instance so far. |
| 30 Apr 2021 | Khatib (article) | The Mahdi will receive the pledge of allegiance in a future Hajj season, with consequences for Jerusalem | Event predicted, no date | Recurs as a theme (Mahdi hadith in the 10 Apr 2026 sermon). |

Khatib also repeatedly **disavows** date-setting. He mocks "astrologers and fortune-tellers" who predict the year ahead (1 Jan 2021, 22 Dec 2023, 3 Jan 2025) and says the future is read "through God's promise", not calendars.

## Coding summary, following the brief's §8.2 fields (preliminary)

- **Type of end-times reference:**
  - Khatib: mainly named figures (Jesus, Dajjal, Mahdi) and general signs.
  - Salah: mainly the return of the caliphate, plus one "last tyrants" sequence.
- **Specificity.** Mostly predicted outcomes with no date. Explicit dates appear only when **reporting others** (Jarrar; Israeli "eighth decade" discourse).
- **Sources cited.** Named hadith (Jesus's descent, the signs of the Hour, the *ruwaybida* hadith, the Mahdi) and Qur'an 17:4–7.
- **Links to current events.** The Turkey–Syria earthquake (2023), Arab rulers, Syria (Dec 2024), Gaza and the ceasefire (2025), and US and Israeli officials (2026).
- **Function.** Mainly consolation and patience plus hope in eventual victory, then moral warning. No explicit calls to action tied to end-times passages were found in the excerpts reviewed; this needs systematic coding.
- **Agency.** Predominantly divine or passive ("وعد الله", "سيكون يقينًا").
- **Hedging.** Salah uses "والله أعلم" on his one sequencing claim. Khatib explicitly rejects date prediction.

## Limitations

1. **Pre-ban and 2016–2021 are barely covered.** Salah's sermons are not collected at all.
2. **Keyword noise.** "Day of Judgment", fitan and "caliphate" are usually not end-times usage here. The strict measure reduces but does not remove this.
3. **Auto-caption errors.** They lower recall on Qur'an and hadith passages, including any violence-related hadith, which must be checked manually.
4. **Survivorship bias.** Deleted posts, Facebook and X (not collected) and self-censorship after the ban may all lower the apparent frequency.
5. **No human-verified coding yet.** Every figure above should be treated as provisional until the brief's codebook, 30-item pilot and 10% review have been done.

Data: `analysis/esch_hits.csv` (every hit, with a context window and a link to the corpus file and the original URL) and `analysis/esch_summary.json`.
