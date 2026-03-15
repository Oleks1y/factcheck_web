# Verification Methodology

Use this guide to turn extracted claims into sourced verdicts.

## Verification Loop
1. Restate the claim in a precise, checkable form.
2. Search for direct evidence from primary sources first.
3. Trace citations back to the earliest reliable source available.
4. Run adversarial search queries that look for contradictions, corrections, or expert criticism.
5. Compare the claim with the strongest supporting and strongest conflicting evidence before assigning a verdict.

## Source Selection
- Prefer primary sources such as official data releases, original studies, government records, court documents, earnings filings, or direct transcripts.
- Use secondary reporting only to triangulate or to locate the primary sources.
- When primary sources are missing, say so explicitly and lower confidence.

## Verdict Model
- `SUPPORTED`: the claim matches the best available evidence.
- `PARTIALLY TRUE`: the core idea is supported, but important details are missing or overstated.
- `MISLEADING`: the claim uses true fragments in a way that distorts the overall conclusion.
- `UNSUPPORTED`: no adequate evidence was found.
- `CONTRADICTED`: stronger evidence points the other way.
- `CONTESTED`: credible sources disagree and the dispute is still live.
- `UNVERIFIABLE`: the claim cannot be checked with accessible evidence.

## Reporting Rules
- Every verdict must cite the sources used.
- Record when evidence came from primary sources versus secondary summaries.
- Call out time sensitivity, missing records, and unresolved uncertainty instead of hiding them.
