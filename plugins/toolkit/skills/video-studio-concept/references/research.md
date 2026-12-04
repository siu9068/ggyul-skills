# Research: query batches and credibility

Research is the raw material for concepts, not a summary of the topic. Its job is to find what the
video can stand on: a number that surprises, a question real people keep asking, a belief that is
wrong, a recent event, a primary source with a name. Generic statements ("X is important") are not
findings and are not recorded.

## Scope first (one line each, no questions to the user)

- Topic, split into the whole and its parts ("how Saturn's rings formed": Saturn rings, ring age,
  Cassini ring measurements).
- Audience and platform from brief.md. They change the queries: a general audience gets "what is",
  "explained simply", "why does"; developers get "implementation", "benchmark", "vs"; buyers get
  "cost", "case study".
- Languages: search in the video's primary language and in English. A Korean video about a global
  topic still needs English primary sources; a Korean-only topic (a local law, a Korean company) needs
  Korean sources (government sites, Korean press, Naver).
- Today's date. Put the current year in freshness queries.

## Batches

Run each batch as several WebSearch calls in one message so they run in parallel. Totals: at least 10
searches, at most 25. Stop early when the last batch added nothing new.

| Batch | Goal | Query shapes (adapt the words) |
|---|---|---|
| 1 Landscape | What videos and articles already exist, which angles are worn out, what is missing | `<topic> explained site:youtube.com`; `<topic> explainer video`; `<topic> guide OR breakdown -site:youtube.com`; Korean: `<주제> 설명 영상`, `<주제> 정리` |
| 2 Freshness | What happened recently that makes the topic timely | `<topic> <current year>`; `<topic> announcement OR launch OR study <current year>`; `<topic> news`; `<주제> <연도> 발표` |
| 3 Data | Citable numbers with an owner | `<topic> statistics <year>`; `<topic> study OR report OR survey`; `"<topic>" "according to"`; `<topic> vs <neighbour> benchmark`; `<topic> site:gov OR site:edu OR site:int` |
| 4 Audience | What people ask, get wrong, complain about | `<topic> site:reddit.com why OR confused OR ELI5`; `<topic> myths OR misconceptions`; `why is <topic> so <hard / expensive / slow>`; `<topic> "nobody tells you"`; Korean: `<주제> 오해`, `<주제> 궁금` and community sites |
| 5 Experts and primary | The people and documents the claims come from | `<topic> researcher OR inventor interview`; the official spec, paper, agency page or dataset behind each number found in batch 3 |
| 6 Negative space (optional) | Angles nobody covers | `<topic> overlooked`; `<topic> "nobody talks about"`; `<topic> -<the saturated subtopic>` |

When a query returns nothing useful, vary the noun before giving up (statistics, survey, report,
data, benchmark). An empty freshness batch is a finding: the topic is evergreen, so the hook leans on
a question or a myth instead of news.

## From search result to fact

1. Never record a fact from a search snippet. WebFetch the page and find the sentence that says it.
2. Copy that sentence or phrase into `quote` while the fetched page is in front of you, character for
   character: the number with its unit, the name, the date, exactly as the page writes them. One
   sentence, at most 300 characters; cut from either end, never from the middle, and never translate
   or tidy it. A claim's `evidence` must later be a substring of this quote, so a number that is not
   in the quote cannot reach the screen. A page that has no such sentence gives no fact.
3. Write `text` as one specific statement in your words that the quote supports exactly: "Cassini's
   2017 measurements put the rings at 10 to 100 million years old", not "the rings are young".
   Keep the number, the unit, the year and who measured it. Every number in `text` must appear in
   `quote` in the same digits (the checker compares them; "1,000" equals "1000"). When it cannot,
   because the page spells the number out, uses another unit or scale, or the year comes from the
   page's date line, add `derived`: one sentence that states the conversion ("the page says 'twenty';
   20 is that number", "2017 is the paper's publication year"). `derived` switches the number check
   off for that fact, so use it only for a conversion a reader can redo from the quote.
4. `url` is the page that says it, https only. For a number reported by the press, follow it to the
   primary source and record that URL; keep the press URL only when the primary is unreachable, and
   then rate it medium at most.
5. `date` is when the source published or last updated the statement (YYYY-MM-DD). A page with no
   visible date: use the dated event the statement describes when the page names one, else drop the
   fact. A month-only date becomes the 1st of that month.
6. `credibility`, see below.
7. Optional `kind`: `landscape`, `news`, `data`, `audience` or `expert`. It helps the concept step find
   material, and the checker accepts it.

A fact without a URL, a date or a verbatim quote from the page is dropped, however good it sounds.

Landscape and audience findings are facts too: "The most-viewed Korean video on this topic (2024)
explains formation and skips the age debate" with the video URL and its upload date; "A recurring
r/askscience question asks why the rings are flat" with the thread URL and date. Their `quote` is the
video title or the question as posted. They are rated low and never reach the screen as claims, but
concepts may be grounded in them.

## Credibility

| Rating | Sources | May appear on screen |
|---|---|---|
| high | The primary owner of the statement: a peer-reviewed paper, a government or statistics agency, a standards body, an official specification, a company's own docs about its own product, court records, the dataset itself | yes |
| medium | Reputable reporting on a primary source that you could not open; encyclopedias with citations; textbooks; established trade press | yes, prefer a high one when both exist |
| low | Blogs, forums, social posts, video comments, vendor marketing about competitors, AI-generated pages | no; use for audience questions, myths and the landscape only |

Rules:
- At least two different sites across the facts (the checker enforces this); aim for at least two
  high facts.
- Fast-moving topics (AI, prices, laws, rankings, records): a source older than two years needs a newer
  confirmation or a note in the concept that the number is dated. Stable topics (physics, history)
  may use old primary sources.
- Two sources disagree: record both as separate facts, prefer the primary or the newer, and say so in
  the concept that uses it. Never average numbers from different sources.
- A number with no owner ("studies show", "experts say") is not a fact.
- Quotes: only verbatim from the page, attributed to the named person, with the page as `url`.

## research.json

Contract in video-studio's `references/handoff.md`:

```json
{"topic": "토성의 고리",
 "facts": [{"id": "f01", "text": "...", "quote": "<verbatim from the page>", "url": "https://...",
            "date": "2025-03-01", "credibility": "high", "kind": "data"}],
 "angles": [{"id": "a1", "pitch": "...", "grounded_in": ["f01", "f04"]}]}
```

Targets: 8 to 15 facts (at least 5), 3 to 5 angles. Each angle is one sentence that predicts what the
video argues or shows, grounded in facts that support it. Angles differ in type: at least one built on
a recent finding when one exists, one that will still hold in a year, one that is surprising or goes
against what the audience believes. No two angles rest on the same facts only.

Run `python3 <skill>/scripts/check_research.py videos/<slug>` after writing it. A research.json written
before `quote` existed fails with `quote missing` on every fact: fetch each url again and add the
quotes. The checker never opens a page, so it cannot tell a copied quote from an invented one; that
part is on you at fetch time.
