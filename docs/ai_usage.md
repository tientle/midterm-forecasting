# AI-assisted work record

## December 1, 2026 — initial feasibility assessment

User supplied AGENTS.md instructions and the full “Beyond the Odds” project brief in an attachment. Requested scope: feasibility only; no modeling or website until findings and final scope are discussed.

Codex read AGENTS.md and the attachment, searched primary-source documentation, made read-only API/download probes with network approval, counted historical Senate contest groups, and inventoried 2026 market price-history coverage. It created data_sources.md, a market coverage inventory, compact JSON evidence and standard-library probe scripts. No model was trained, website developed, packages installed, trades placed, or external messages sent.

Proposals, not approved methodological decisions: Polymarket as the sole benchmark; October 27, 2026 at noon EDT cutoff; 24-hour observation age; five core features plus optional education; defer same-seat margin/income/hybrid/swing work. Final eligibility and market price semantics remain unresolved. See data_sources.md for evidence and limitations.

Some official-result and resolution information was visible during access verification; the research must be described as retrospective. No 2026 model comparison was performed.

The original prompt and tool responses remain in this Codex chat. A shareable conversation URL was not available or created. This note does not replace a verbatim conversation export if the course requires one. Preserve the user-supplied brief and export/link this chat through the app when available; do not invent a link.

## December 1, 2026 — data collection and transformation

The user approved the finalized research question, Polymarket-only benchmark, October 27 noon Eastern cutoff, prior-presidential baseline, six core features, a historically evaluated president-party/midterm interaction, chronological split and Brier score. The user requested collection/cleaning and a dataset review before training; website work remained prohibited.

Codex implemented source caching, frozen configuration, candidate/fusion normalization, eligibility rules, pre-election feature reconstruction, archived-vintage BLS extraction, market rule/token/timestamp checks, official-outcome extraction, dataset generation and validation. It used public primary sources through read-only web/API requests and background browser visits, including official PDF/XLSX downloads. A local virtual environment and parsing packages were installed. No subagents, trades, external messages, models, feature-selection comparisons, Brier scores or website were used.

Assistant implementation decisions for review: regular elections only; exclude entire general-runoff and ranked-choice systems rather than select races by whether another round actually occurred; include Louisiana's compatible 2026 Senate general while excluding earlier jungle elections; require one D and one R nominee; keep independent winners as target 0; use the same release's prior-year unemployment rate. These decisions were established before forecast scoring but after the election and after some outcomes were visible. They are not a preregistration.

Codex manually transcribed some official tables and created cited correction inputs. Two MEDSL named write-ins were erroneously marked as Republican non-write-ins (WI 2010, AZ 2022); official FEC records restored those races during quality review. Wyoming 2020 party gaps were corrected against its official candidate roster. Five historical unofficial flags were checked against official binary winners, without relabeling their original vote counts as certified. The final count is 267 rows: 181 train, 59 validation, 27 test. Earlier intermediate counts in the chat are superseded.

Final publication evidence is available for 16 test outcomes. Eight official-source counts remain provisional or ambiguous and three statewide records were not verified. The final target remains blank for all eleven, and a strict completeness check prevents partial-cohort evaluation. Certification dates are separately recorded only when established. Remaining point-in-time provenance limits concern retrospective candidate/incumbent records, market rules retrieved after the election, and historical API price semantics. ACS education was omitted for retrieval/consistency reasons, without using test performance.

The PDF skill guided official-document inspection. The write-page skill's writing/review guidance was applied to the existing repository documentation destination; no external Page was created. `docs/methodology.md`, `docs/dataset_review.md`, `docs/schema.csv`, source hashes and machine-readable checks record the substantive work. Human review should focus on manually transcribed totals, candidate identity/party matching, remaining final outcomes, and the strength of any claim that this reconstruction represents a fully archived real-time backtest. Preserve this chat verbatim separately if the course requires full AI transcripts.
