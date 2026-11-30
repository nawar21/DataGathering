# Discourse Change Study 2015–2026: Northern Branch Leadership

Private academic research. The study asks how the public discourse of the Northern Branch of the Islamic Movement's leadership changed after the ban of 17 Nov 2015. The primary subjects are Raed Salah and Kamal Khatib.

**Collected media (`archive/`, `transcripts/`) is git-ignored and must never be pushed or shared.** The repo tracks only metadata, code and reports.

## Reading the data: [corpus/](corpus/README.md)

Everything collected so far has been converted to readable Markdown text. Browse it on GitHub:

- **[corpus/README.md](corpus/README.md):** the map, with item counts by source and year.
- **[corpus/people/](corpus/people/README.md):** every item that mentions each person, by year.
- **Individual items:** each file has a header (source URL, date, author or channel, official or unofficial, people mentioned) followed by the full text.
- **YouTube transcripts:** these come from YouTube's Arabic captions (usually auto-generated and unreviewed). Each timestamp links to that moment in the video.
- **[corpus/index.csv](corpus/index.csv):** one row per item, for Excel or pandas.
- **Local full-text search:** `python scripts/search.py "كلمة" --person raed-salah --from 2019 --to 2021`. It needs `python scripts/build_corpus.py` to have been run first, which builds `data/corpus.db`.

The pipeline is **text-only**. Collectors turn each page, post or video into text straight away and keep no audio, video or HTML. The text store (`archive/text/`) is about 155 MB. Every item links to its original source, plus a Wayback copy for dead sites.

To rebuild after new collection, run `python scripts/build_corpus.py`.

## Public speech: interviews, radio and broadcasts ([research/](research/README.md))

Follows the *Public Speech Research Guide*. It holds:

- a search log (hits and misses);
- an appearance register in which reposts of one broadcast count once;
- a person × year coverage sheet;
- Whisper transcripts of uncaptioned interviews, run on a rented GPU with no media kept;
- a 12-appearance annotation pilot with its [codebook](research/CODEBOOK.md).

Results so far are in [research/FINDINGS.md](research/FINDINGS.md).

**Website:** [docs/index.html](docs/index.html) is the full browsable site: people with photos, own words, sources, timeline, appearances, coverage and pilot annotations. Rebuild it with `python scripts/build_research.py && python scripts/build_site.py`.

## Phase 1 source map (approved; collection running)

| File | Content |
|---|---|
| `people.csv` | 18 people: 2 primary and 16 secondary. Each row has a source URL proving the person's public role. |
| `sources.csv` | 81 sources: personal channels, official outlets (live and defunct), successor outlets, and media that interviewed the subjects. |

### Key findings from source mapping
- **Official pre-ban web network.** It was recovered from the partner-links list of iaqsa.com (Wayback, 17 May 2015):
  - pls48.net
  - sawt-alhaq.com (the newspaper Sawt al-Haq wal-Hurriya)
  - iaqsa.com (Al-Aqsa Foundation)
  - qpress.ps
  - center-cs.net
  - eqraa.com
  - heraa.net
  - negevlb.org
  - and others
- **pls48.net had a "خطب جمعة" (Friday sermons) section** with sermons by both Salah and Khatib. About 2,075 of its media-page URLs are in Wayback. This is the main P0 baseline.
- **pls48.net today is an unrelated re-use of the domain.** It is not the banned outlet.
- **Mawteni48 (mawteni48.com, since July 2017) is the de facto successor outlet.** It carries columns by both men, Salah's Umm al-Fahm sermons on YouTube @mawteni48, and the "هذه شهادتي" interview series.
- **Khatib has a full set of live official channels:**
  - Facebook: Kamal.Khateb48
  - YouTube: @KamalKhateb
  - Telegram: t.me/kamalkhatib
  - X: @KamalKhatib1948
  - Instagram
  - TikTok
- **Salah's own channels are thin:** Facebook and X only.
- **Gaps:**
  - 2016–2021, when pls48 was offline and Salah was in prison.
  - No web archive found for صحيفة المدينة.
  - No dedicated source yet for Knesset-boycott statements.
  - Facebook and X activity can't be checked without logging in.

### Date markers (for periodization)
- **Ban:** 17 Nov 2015.
- **Knesset elections:** 17 Mar 2015; 9 Apr 2019; 17 Sep 2019; 2 Mar 2020; 23 Mar 2021; 1 Nov 2022; 27 Oct 2026.
- **Municipal elections:** 30 Oct 2018; 27 Feb 2024.
- **Raed Salah:**
  - Arrested 15 Aug 2017.
  - Convicted in 2019. The exact date is still to be verified.
  - Sentenced to 28 months on 10 Feb 2020.
  - Entered prison 16 Aug 2020; released 13 Dec 2021.
  - Detained briefly 28 Jan 2025, when Lajnat Ifsha al-Salam was banned.
- **Kamal Khatib:**
  - Arrested 14 May 2021.
  - Convicted 30 Jun 2025.
  - Sentenced Jul 2026.
- **Both:** barred from Al-Aqsa from Apr 2026.

### Existing scholarship (check before scraping)
- Bartal 2022, *IRD* 10(2): the movement as an underground organization.
- Daoud 2018, *Politics and Religion*.
- Rosmer 2022, *The Islamic Movement in Israel*, UT Press.
- Ghanem & Mustafa 2018, CUP.
- Rudnitzky 2016 (Dayan Center), on al-Wafa wal-Islah.
- Alinat-Abed 2025 (Dayan Center).

### Open questions for approval
1. **people.csv:** these rows are weakly tied to the movement: Mashhour Fawaz, Raed Fathi, Tawfiq M. Jabareen and Khaled Zabarqa. Keep or drop them?
2. **Successor outlets:** treat Mawteni48 and al-Wafa wal-Islah as successor outlets (`official=unclear`)?
3. **Scope of collection:** how much of the pls48.net and sawt-alhaq.com Wayback archive should be collected in Phase 2?
