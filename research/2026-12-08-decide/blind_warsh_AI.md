# Blind fair — Warsh Dec 9 presser, "AI / Artificial Intelligence" YES
Written 8 Dec ~01:00 CET BEFORE re-reading the n6 memo's fair or looking at the live book.

Rules (gamma + Mentions PDF): intro statement AND Q&A count; source = video/transcripts of FOMC presser.
Listed term is "AI" or "Artificial Intelligence", so the spelled-out form counts here (overrides the PDF's expanded-acronym exclusion). Plural "AIs" counts.
Cancellation (not aired by 10 Dec 23:59 ET) → NQE, all legs NO. Rescheduling within 14 days → still counts.

Status: Warsh is Chair (Fed transcripts "Chairman Warsh's Press Conference" Jun 17, Jul 29, Sep 16, Oct 28 2026; fed PDF 20261028 fetched HTTP 200).
FOMC calendar: Dec 8-9 2026 meeting (SEP meeting), presser 9 Dec 2:30pm ET. Same format as his four prior pressers.

Primary count (my own script warsh_count.py, chair turns only):
| presser | chair AI mentions | in opening | total incl. reporters |
| Jan (Powell) | 6 | 0 | 10 |
| Mar (Powell) | 4 | 0 | 5 |
| Apr (Powell) | 0 | 0 | 0 |
| Jun Warsh | 5 | 1 | 7 |
| Jul Warsh | 4 | 3 | 7 |
| Sep Warsh | 1 | 0 | 4 |
| Oct Warsh | 2 | 0 | 7 |
Warsh 4/4 hit. Sep/Oct hits came only in response to reporter AI questions (reporters asked about AI in 6/7 2026 pressers; AI-investment-boom is a live theme for the Oct/Dec cycle).
Decomposition: P(reporter raises AI) ~.85; P(Warsh says "AI" | raised) ~.92; P(says it unprompted in opening/other answers | not raised) ~.35.
=> .85*.92 + .15*.35 ≈ .78+.05 = .83. Laplace on 4/4 = .83. Cancellation ~0.5%.
**Blind fair YES = 0.83.** Robust (haircut) view: .78.
