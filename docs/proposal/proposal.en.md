# BidNexus AI · Bid on more tenders, win more, without adding staff

**Round 1 Proposal** · VNPT AI Hackathon 2026 · Track 1 The Dreamer · **Challenge 06 Bidding** · Version of 23/12/2026

> **Summary.** Labour-intensive non-consulting service contractors (cleaning, security, landscaping, facility operations) are always stuck between two choices. Bid on too few tenders and staff sit idle. Bid on too many and some weeks bring several wins at once: they run short of staff and must either withdraw or under-deliver. BidNexus AI answers one question: **"which tenders should we bid on this week, at what price, to maximise expected profit while keeping the probability of exceeding capacity below α?"** The system has three pillars: (1) reading tender documents (HSMT) with SmartReader and an LLM, where every clause needs a citation that matches the right page; (2) a model of win probability for each price level; (3) chance-constrained CP-SAT portfolio optimisation, i.e. airline-style "overbooking" with backup consortium partners. All three are built on an MVP that already runs: PDF → verification → optimisation → approval → DOCX. A first version of pillar (3) runs in the web app on assumed data. In total, 122 backend tests pass.

## 1. Relevance

### 1.1 The challenge and how BidNexus answers it

Challenge 06 asks for AI that helps businesses *reach more tender opportunities and raise their win rate without a matching increase in resources*. Each part of the challenge maps to one pillar.

| Part of the challenge | Current barrier | BidNexus pillar |
| --- | --- | --- |
| Reach more opportunities | Each tender document is read by hand; criteria are split between the PDF and the E-HSMT webform (Circular 79/2025/TT-BTC); many documents are scans | ① Tender reading with page citations and restrictive-clause detection |
| Win more often | Prices are set by gut feeling, with no estimate of the win probability at each price | ② P(win) curve against the bid-to-package-price ratio |
| No extra resources | Contractors fear winning too much at once and cap the number of bids | ③ Overbooking portfolio against weekly capacity, with backup consortium partners |

### 1.2 Target users

- **Customers:** labour-intensive non-consulting service SMEs. Industrial cleaning is the first sector. Its main resource is staff per shift and per week, contracts usually run for 12 months, and margins are thin.
- **Users:** the bid manager reads tender documents and sets prices. The operations director manages staff and equipment schedules. The director approves the portfolio.

### 1.3 Problem analysis

1. **Competition means no tender is a sure win.** In 2025 each online tender drew 2.78 bidders on average [3]. If bidders are evenly matched, the chance of winning one tender is about 1/2.78 ≈ 36%. The team collected a sample of 8 real cleaning tenders (Hanoi, Ho Chi Minh City, Da Nang): 8 of the 23 bids won, or 35%. So "can we deliver if we win everything" is rarely the real question. The real question is **how many tenders to bid on so that expected profit is high and the risk of winning too many stays acceptable**.
2. **Price drives the outcome but is not quantified.** In those 8 tenders, the winning-price / package-price ratio has a median of 0.812 and ranges from 0.617 to 0.999. The sample is small, but it already shows how wide the pricing range is.
3. **Reading documents is costly and things get missed.** The public TNH tender document the team collected is 61 pages and fully scanned. Its operational requirements are spread across pages 42–43, such as being on site within 15 minutes of an incident and replacing staff within 2 hours. These requirements set staffing needs, and staffing needs set capacity.
4. **Restrictive clauses.** Article 44(3) of Procurement Law 22/2023/QH15 forbids tender documents from setting conditions that restrict bidders. Article 44(4) makes such content void. SMEs rarely have the legal staff to spot these clauses in time to request clarification.

### 1.4 Problem validation: what we have and what we lack

| Evidence | Status |
| --- | --- |
| National 2025 statistics: 2.78 bidders per tender, 106,113 online tenders [2][3] | Public source |
| 8 tenders, 23 real bids, source link on every row (`data/market/`); 3 tenders have every bidder's price (9 bids, 6 of them losing) | Collected, small sample |
| 1 TNH tender document (61 scanned pages) and 4 E-HSMT PDFs with a text layer; 19 draft labels across the 5 documents | Collected, **not cross-reviewed, not yet gold labels** |
| Bid-practitioner interviews using `data/interviews/guide.md` | **No interview recorded yet.** Target: 3 by 26/12, 5–8 before Round 2 |

The interviews will test three hypotheses. Each has a clear rejection criterion:

- **H1.** Firms have skipped suitable tenders for fear of winning too many at once. *Rejected* if fewer than half of the respondents confirm it.
- **H2.** Reading one tender document takes half a working day or more.
- **H3.** Firms are willing to pay a monthly fee for the tool. Willingness to pay is recorded in the `willingness_to_pay_vnd_month` column.

## 2. Value proposition and potential

### 2.1 Customer value

- **More opportunities with the same team.** Tender documents take less time to read. The portfolio lets a firm bid beyond its nominal capacity within a risk level it chooses.
- **More wins without underpricing.** The system suggests the price that maximises expected profit. The price floor comes from an actual cost estimate.
- **Fewer delivery failures.** The firm sees ahead of time which weeks may run short and has consented backup consortium or subcontract partners in place.
- **Impact KPIs to be measured in the pilot** (no figures yet): tenders bid per month with the same team, win rate, weeks over capacity, and time to read one tender document.

### 2.2 TAM-SAM-SOM

| Layer | Definition | Figures and sources |
| --- | --- | --- |
| **TAM** | All contractors on the National e-Procurement System | 220,360 registered contractors. In 2025 there were 106,113 online tenders worth about VND 1.2 quadrillion [2] |
| **SAM** | Labour-intensive non-consulting service contractors: cleaning (VSIC 8121/8129), security, landscaping, facility operations | **Being collected**: firm count by VSIC code, intersected with firms that have bid before |
| **SOM** | The share of SAM reachable in 1–2 years through VNPT channels | Formula: SAM × channel reach rate × conversion rate. **SOM needs validation and is not fixed yet.** Year-one target: a pilot with 2–3 firms |

The 2025 figures cover the whole system and do not directly represent the cleaning sector. The team will replace them with VSIC-based counts and interview results before Round 2.

### 2.3 Business model

- **Distribution through VNPT is an advantage.** Every contractor that bids online needs a digital signature. BidNexus can be bundled with VNPT-CA and VNPT Invoice and hosted on VNPT Cloud.
- **Plans:**
  - Freemium: 3 tender documents read per month.
  - Pro: subscription priced by the number of tenders analysed per month.
  - Success fee: a small percentage of contracts won. This model needs a legal review before use.
- Price points will be set once interviews provide willingness-to-pay data.

## 3. Innovation

### 3.1 Core idea: overbooking for contractors

Airlines sell more tickets than seats because they know the no-show rate. Contractors can likewise bid beyond capacity because they know their win rate. The conditions are a measured win probability and a backup plan for when many bids win.

**Illustrative example** (assumptions, not measurements). A team has 12 staff. Each tender needs 4 staff and earns VND 60M profit, with a 30% win probability, and tenders are independent. The table below uses the binomial distribution.

| Tenders bid | Expected profit | P(need more than 12 staff) |
| --- | --- | --- |
| 3 (the "only bid what fits" mindset) | VND 54M | 0% |
| 4 | VND 72M | 0.8% |
| 5 | VND 90M | 3.1% |
| 6 | VND 108M (double) | 7.0% |

Expected profit in the table does not deduct the cost of handling overflow. The real model puts that cost, and the backup consortium or subcontract option, into the objective (section 4.3).

### 3.2 Competitor comparison

| Core capability | DauThau.info | Lucius / AutogenAI / Altura | **BidNexus** |
| --- | --- | --- | --- |
| Tender discovery and classification | Yes (AI classification) [4] | Yes | Reuses public sources |
| Competitor price statistics | Yes (VIP3 plan) [5] | Partial | Yes |
| Clause extraction with source page, blocking when evidence is missing | Not observed | Yes (English, EU/US) [6] | **Yes, Vietnamese, following the Circular 79/2025 webform** |
| Restrictive-clause detection with draft clarification request | Not observed | Not observed | **Yes** |
| Win probability for each price level | Not observed | Not published | **Yes** |
| Multi-tender portfolio selection against weekly capacity | Not observed | Not observed (per-tender assessment) | **Yes** |
| Overbooking with a risk constraint and backup consortium | Not observed | Not observed | **Yes** |

The BidNexus column describes the product targeted for Round 2; section 5.3 lists what already runs. Competitor entries are based on public material, listed under Sources. The team has not tried their paid tiers and will attach screenshots as evidence.

### 3.3 More than 30% different in core features

- 4 of the 7 core capabilities (57%) were not observed in any competitor.
- Dropping one disputed capability still leaves 3/7 (43%), above the 30% threshold.
- BidNexus does not replace DauThau.info. The two complement each other: DauThau.info is the lead source, and BidNexus is the capacity-aware portfolio decision layer.

## 4. AI methodology

### 4.1 Tender reading: SmartReader OCR → LLM → citation check → rule engine

1. **Intake** (running). Each PDF is attached to a tender with a checksum and a version. The system never assigns fake page numbers. The next step is to store criteria entered on the webform with `source_type=webform` and their table/row location.
2. **OCR.** Pages without a text layer currently return `NEEDS_OCR` (running). The SmartReader (VNPT) adapter returns per-page text and is configured through environment variables. The code is tested against simulated responses. The live request format awaits integration documents and access from the organisers.
3. **LLM extraction.** Candidate pages are first selected by section heading and keywords. SmartBot or an external LLM then extracts JSON following the `VerifiedRequirement` schema: type, operator, threshold, unit, mandatory, applicability, `page_number`, `evidence_text`. PDF content is always treated as data, not instructions, to resist prompt injection. A Gemini adapter exists today. In a trial on a synthetic two-page PDF it returned 6 quotes that matched their pages. That trial only checks the adapter. The LLM step is not yet connected to the API and has not been measured on real documents.
4. **Citation check** (key differentiator). After normalisation, `evidence_text` must match the text of the declared page, and the threshold and unit must appear in the quoted evidence. If not, the suggestion is rejected with a reason, such as wrong page or threshold missing from the quote (coded and tested). A suggestion that passes is still `UNVERIFIED`. A mandatory clause that is not verified evaluates to `UNKNOWN` and blocks the decision until a user verifies it (this blocking rule already runs).
5. **Rule engine.**
   - Deterministic eligibility compares verified clauses with the firm's capabilities (running).
   - The detector for potentially restrictive clauses uses 8 rules based on Procurement Law Article 44(3) (running in the web app). Examples: staff or equipment counts far above the estimated need, revenue or similar-contract values that are large for the tender, mandatory site visits, and named brands or origins. Each flag carries its legal basis and a draft clarification request for the user to review. The thresholds are the team's assumptions and have not been reviewed by a legal practitioner. Comparison with the Circular 79/2025 templates and a rule on geographic limits come next.

### 4.2 Win-probability model P(win)

- **Target.** Estimate P(win | r, x). Here r is the bid-to-package-price ratio and x covers the procuring entity, province, sector, procedure and method.
- **Data.** Public online bid-opening minutes, which disclose every bidder's price, including the losers' [7].
- **Model.** Start with logistic regression because it is easy to explain, and measure its calibration curve (coded and tested). Move to gradient boosting only once there is enough data.
- **Price suggestion.** Choose r\* that maximises (r·G − C)·P(win | r, x), where G is the package price and C is cost. The price may not fall below the floor that the existing cost model computes.
- **Leakage control.**
  - The winning price and the actual number of bidders are never used as features, because neither is known at bid time.
  - Competitor count is replaced by an expectation computed from the procuring entity's history.
- **Method benchmark.** Run on Paraguay DNCP 2025 open data, which has per-bidder prices. With a split by time (4,069 training bids, 798 test bids), AUC is 0.554 and Brier is 0.257, while guessing the overall win rate gives a Brier of 0.247. **This is a weak result**: ranking is barely better than chance and the probabilities are not usable. One possible cause is that Paraguay runs multi-round reverse auctions, so the first offer says little about who wins. The team reports this separately and draws no conclusion from it about Vietnam.
- **Status in Vietnam.** Only 3 tenders have every bidder's price (9 bids). The code refuses to train on fewer than 30 fully priced tenders. Until then, the price curves in the product are assumptions and are labelled as such. Collecting bid-opening minutes is data priority 1.

### 4.3 Chance-constrained CP-SAT portfolio (overbooking)

- **Variables.** x(t,k) ∈ {0,1}: bid on tender t at price level k. Each tender takes at most one price level. The existing `conflict_group` constraints are kept.
- **Scenarios.** Generate S seeded Monte Carlo win/loss scenarios. Each (s, t) pair uses one random number u(s,t), shared across all price levels. The tender is won when u(s,t) < P(win | t, k), so a lower price wins in at least every scenario where a higher price wins.
- **Capacity.** For each scenario s, firm, week and resource type: demand from won tenders ≤ remaining capacity + contracted backup + M·z(s). The variable z(s) = 1 marks a scenario where capacity is exceeded.
- **Risk constraint (SAA).** Σ z(s) ≤ α·S, so the estimated probability of exceeding capacity is at most α.
- **Objective.** Maximise expected profit across scenarios minus the cost of using backup consortium or subcontract partners. Consortium options are considered only with consent and declared work shares. Money is integer VND and margins are in basis points.
- **Validation.**
  - Out-of-sample check: re-measure the overflow rate on fresh, independently drawn scenarios. In a 7-tender test case, 200 scenarios broke α = 5% on re-check in 18 of 40 seeds; 1,000 scenarios did so in 0 of 15. The default is therefore 1,000.
  - Regression test: with P(win) = 1 the problem reproduces the current CP-SAT result (B+C, VND 205M profit).

### 4.4 Evaluation plan

The metrics below **have not been measured on Vietnamese data**. The only measurements so far are P(win) on Paraguay (section 4.2) and the out-of-sample overflow rate on assumed data (section 5.3). Any target is a goal the team has set, not a result.

| Component | Metrics | Data and split | Baseline |
| --- | --- | --- | --- |
| Clause extraction | Precision, recall, F1; exact match of threshold and unit; missed-mandatory rate | 30 labelled E-HSMT (≥ 5 scanned), train/dev/test split by **tender ID**; 2 annotators cross-label ≥ 10 documents, kappa reported | Current regex parser |
| Citation check | Page accuracy; false-acceptance rate when the page or threshold is deliberately shifted | As above, plus generated perturbation cases | No citation check |
| OCR | CER on scanned pages | Sample pages of the TNH document with manual transcriptions | No OCR |
| Restrictive clauses | Precision, recall | `restrictive` field in the labels, reviewed by a legal reader | — |
| P(win) | AUC, Brier, calibration curve | Bid-opening minutes, split **by time** (train on older months, test on the most recent) and by tender; Paraguay as a separate benchmark | Base win rate per procuring entity |
| Portfolio | Expected profit, out-of-sample overflow rate ≤ α, solve time | Seeded synthetic fixtures; pilot data when available | Bid exactly at nominal capacity |
| Tender Q&A | Answer accuracy | ViBidLQA (3,013 pairs; based on Decree 24/2024, which has been superseded, so filtering is needed) | — |

## 5. Design and architecture

### 5.1 User flow

Opportunity inbox → read and verify the tender document (source pages, restrictive flags) → price curve → **"Portfolio risk" screen** (expected profit, weekly P(over capacity), backup options) → Live Control (what-if, versions, undo) → approval → DOCX export.

### 5.2 Architecture

```
Web React / Expo  →  FastAPI (modular monolith, bidnexus_api)
                        ├─ ai/        tender reading, OCR adapter, LLM, citation check, P(win)
                        ├─ decision/  eligibility, weekly capacity, costing, CP-SAT, consortium, Shapley
                        ├─ contracts/ shared Pydantic schemas (VerifiedRequirement…)
                        └─ store      PostgreSQL (Compose) / SQLite (local)
External services via adapters:  SmartReader (OCR) · SmartBot / LLM · VNPT Cloud or Modal
```

- AI only makes suggestions. Decisions go through the rule engine and a human approver.
- Every decision can be traced: PDF version, source page, verified clauses, input snapshot, result and approver.

### 5.3 What already runs

- **122 backend tests pass.** The team ran `pytest` on 23/12/2026. The tests cover:
  - Regression case A/B/C: selects B+C for VND 205M profit. Raising B's cost by VND 70M switches the choice to A+C for VND 160M. Forcing A+B is infeasible.
  - Consortium case X/Y/Z and Shapley split 60/15/15.
  - `UNKNOWN` clauses blocking the decision.
  - Weekly staff shortfall.
  - A partner withdrawing.
  - Overbooking, citation checking, restrictive clauses and leakage control in the P(win) model.
- **"Portfolio risk" screen in the local web app**, with 8 tenders and **assumed** price curves. Team of 12 staff, α = 5%:

  | Selection | Tenders bid | Expected profit | P(staff shortage), out of sample |
  | --- | --- | --- | --- |
  | Bid only what fits | 4 | VND 72.4M | 0% |
  | Overbooking | 6 | VND 92.8M | 3.68% |
  | Overbooking with 4 backup staff | 8 | VND 117.4M | 3.4% |

- **PDF → DOCX workflow in the local web app:** upload a PDF, view source pages, verify clauses, enter schedules and productivity rates, compute the portfolio, create what-if versions, approve, and export a DOCX of exactly the approved snapshot (see `docs/progress.md`).
- A synthetic-data demo runs on Modal, plus an Expo app.

### 5.4 Round 2 MVP scope

| In the MVP | Out of scope |
| --- | --- |
| SmartReader OCR and LLM extraction with citation check; restrictive-clause detector | Automatic submission to the portal |
| P(win) and price suggestion; overbooking with backup consortium; Portfolio risk screen | Automated scraping of muasamcong |
| Login and tenants for the public demo; SmartBot Q&A with page citations | Fine-tuning large models |

## 6. Feasibility and risk

### 6.1 Data: what we have and what we need

| Group | Available (23/12/2026) | Target |
| --- | --- | --- |
| Vietnamese tender results | 8 tenders, 23 bids (8 won / 15 lost), Hanoi · HCMC · Da Nang; 3 tenders have every bidder's price | 300 tenders, 24 months, 2–3 provinces |
| E-HSMT | 32 tender IDs as leads, 4 downloaded; plus 1 TNH document (61 scanned pages); 19 draft labels, not cross-reviewed | 30 labelled documents, ≥ 5 scanned |
| Firms | 3 leads, not yet contacted, no agreement | 2–3 consenting firms |
| Legal, benchmarks | Law 22/2023, Decree 214/2025, Circular 79/2025, Circular 168/2026; ViBidLQA; BidCorpus; Paraguay DNCP | Sufficient |

### 6.2 Legal and compliance

- **Personal data:** Decree 13/2023/ND-CP applies. Firm data is taken only with consent, anonymised, kept out of Git and access-restricted.
- **No bulk scraping** of the National e-Procurement System. Data is opened and downloaded tender by tender or taken from licensed sources, with a source link on every row.
- **Human in the loop:** AI only suggests. Mandatory clauses must be verified by a user. A portfolio must be approved as a specific version before export.
- **Anti-collusion** (Procurement Law Article 16(3), bid rigging):
  - Planned prices or bid intentions are never shared between competing bidders.
  - P(win) learns only from public historical results.
  - Consortia are formed only between parties that have consented, for the declared work shares.
  - Each customer's prices and confidential data are isolated per tenant.
- **Success fees** need legal advice before use.

### 6.3 Main risks

| Risk | Mitigation |
| --- | --- |
| Not collecting 300 bid-opening minutes in time | Benchmark the method on Paraguay; report confidence intervals; overbooking still runs with a user-entered P(win) |
| The LLM extracts wrongly or hallucinates | Page-level citation check, rejection on mismatch; human verification |
| No access to SmartReader/SmartBot yet | Adapters configured through environment variables; the text parser and the `NEEDS_OCR` fallback still work |
| P(win) drifts as the market changes | Time-based recalibration; α chosen by the user; a backup option is always available |
| User hypotheses are wrong | Interviews with rejection criteria (section 1.4) before the business model is fixed |

## 7. Team

| Role | Workspace | Responsibilities |
| --- | --- | --- |
| Member 1 · AI | `ai/` | SmartReader/LLM, citation check, restrictive-clause detector, P(win), evaluation suite |
| Member 2 · Decision | `decision/` | Chance-constrained CP-SAT overbooking, weekly capacity, costing, consortium, Shapley |
| Member 3 · Product | `product/` | API, web, mobile, deployment, security, end-to-end demo |
| Economics / BA | `data/market/`, `docs/` | Interviews, data collection, TAM-SAM-SOM, business model, bilingual proposal |

Shared schemas live in `contracts/`. Any schema change needs approval from all three technical members.

## 8. Roadmap

| Milestone | Deliverables |
| --- | --- |
| **26/12/2026 · Round 1 submission** | Bilingual proposal; first overbooking version on fixtures; SmartReader → LLM → page-check pipeline design; 3 interviews |
| 29/12/2026 · Top 20 | Collect bid-opening minutes and E-HSMT, label ≥ 10 documents |
| **02/01/2027 · Round 2 submission** | SmartReader and LLM integrated; recall and page-accuracy measurements; P(win) with AUC/Brier on a held-out set; overbooking and price suggestion in the API; Portfolio risk screen; public demo with login; demo video |
| 04/01/2027 · Top 5 | Error analysis, model limitations, 4-minute demo script |
| **07/01/2027 · Final** | 10-minute pitch and 5-minute Q&A; algorithm explained with the 12-staff example |

## Sources

1. VNPT AI Hackathon 2026 rules: https://vnptai.io/sovereign-intelligence-now
2. 2025 online procurement statistics, Thanh Nien: https://thanhnien.vn/nam-2025-gan-100-goi-thau-trien-khai-qua-he-thong-dau-thau-qua-mang-quoc-gia-18525122909584617.htm
3. Average bidders per tender, Vietstock/Investing: https://vn.investing.com/news/economy-news/nhung-con-so-an-tuong-cua-dau-thau-qua-mang-trong-6-thang-dau-nam-2026-2717414
4. DauThau.info uses AI to classify tenders: https://dauthau.asia/news/tin-tuc/dauthau-info-thanh-cong-ung-dung-ai-de-phan-loai-goi-thau-theo-linh-vuc-nganh-nghe-1597.html
5. DauThau.info VIP3 plan: https://dauthau.asia/news/tin-tuc/gioi-thieu-goi-vip3-1434.html
6. 2026 comparison of AI bid tools, TenderRender: https://www.tenderrender.com/en-us/blog/best-ai-bid-management-software
7. Online bid opening discloses bid prices: https://huongdandauthau.com/huong-dan-dau-thau/cho-nguoi-moi-bat-dau/mo-thau-qua-mang-la-gi-172.html
8. Procurement Law 22/2023/QH15 (Articles 16 and 44); Decree 214/2025/ND-CP; Circular 79/2025/TT-BTC; Circular 168/2026/TT-BTC. Downloaded copies and SHA-256 hashes are in `data/external/MANIFEST.json`.
