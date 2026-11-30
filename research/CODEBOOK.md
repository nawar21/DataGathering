# Annotation codebook (pilot)

Scope: what a speaker **said in public**, to a given audience, on a given date. Not what they privately believe.

## Records (`research/annotations/<appearance_id>.json`)

One file per appearance: `{appearance_id, source_id, transcript_origin, turns: [...], claims: [...]}`.

### Turn
| Field | Meaning |
|---|---|
| `turn` | Running number within the recording |
| `start`, `end` | Seconds from the start of **this exact upload** (`source_id`) |
| `speaker` | person slug (`raed-salah`, `kamal-khatib`), `host`, `caller`, `other:<name>`, `unknown`, or `overlap` |
| `speaker_evidence` | How the speaker was identified: `introduction`, `handoff` (host names guest), `question-form`, `single-speaker sermon`, `inferred from content` |
| `question_ref` | Turn number of the host question this answers (empty if unprompted) |
| `raw_text` | ASR or caption text as produced, unchanged |
| `corrected_text` | Empty until a human Arabic reviewer replays the passage |
| `review_status` | `machine draft` → `reviewed` → `disputed` |

### Claim
| Field | Meaning |
|---|---|
| `turn` | Turn the claim comes from |
| `evidence` | Exact span from `raw_text` (Arabic, as transcribed) |
| `issue` | One code from the list below |
| `position` | Short English statement of the position taken |
| `stance` | `unqualified`, `conditional`, `uncertain`, `reported` (someone else's view, not endorsed), `rejects` |
| `reason` | Reason the speaker gives, in English; `none stated` if none |
| `condition_or_uncertainty` | The condition or hedge, quoted (e.g. «إن شاء الله», «ممكن», «إذا…»); empty if none |
| `whose_view` | `speaker` or who is being quoted/described ("they say…" → the people quoted) |
| `prompted` | `yes` if the host's question raised the issue; `no` if the speaker raised it |
| `alt_reading` | A plausible different reading, if any |

## Issue codes
| Code | Covers |
|---|---|
| `aqsa` | Al-Aqsa, Jerusalem, holy sites, Temple Mount groups |
| `ban-persecution` | The 2015 ban, arrests, trials, prison, police/Shin Bet pressure |
| `knesset` | Participation in or boycott of Knesset elections |
| `arab-parties` | Ra'am / Mansour Abbas, Joint List, Arab MKs, the Southern Branch |
| `self-reliance` | Building independent community institutions (المجتمع العصامي, national fund, Follow-Up Committee) |
| `violence-crime` | Crime and violence in Arab society, police complicity, Ifsha al-Salam |
| `arab-regimes` | Arab governments, normalisation, Gulf states, Egypt, Turkey |
| `gaza-resistance` | Gaza, wars, armed resistance, Palestinian factions |
| `identity` | Palestinian/Islamic identity of the "interior", Israelisation (الأسرلة) |
| `religion-dawa` | Faith, worship, da'wa, morality, patience, religious duty |
| `eschatology` | End times, caliphate on the prophetic method, promised victory |
| `other` | Anything else (describe in `position`) |

## Rules
- One claim = one proposition. If a sentence carries two positions, make two claims.
- «هم يقولون…» ("they say…") opens a **separate claim** with `stance: reported` and `whose_view` = the people quoted.
- Quran and hadith recitations are not claims unless the speaker applies them to a present issue (then code the application).
- A claim inside the host's question is not the guest's claim.
- Leave fields empty rather than guessing. A missing recording is not evidence of silence.
