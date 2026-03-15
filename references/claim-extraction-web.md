# Claim Extraction For Web Materials

Use this guide to identify claims worth checking in articles and reports.

## Claim Types
- Factual claims: statements about events, actions, dates, identities, locations, policies, or quoted facts.
- Numerical claims: percentages, counts, rates, rankings, financial figures, time-series comparisons, and survey results.
- Causal claims: statements that one action, exposure, policy, or trend caused another outcome.
- Attributed claims: quotes or paraphrases assigned to a named person, agency, study, or organization.

## Prioritization Rules
- Prioritize claims that are central to the headline, thesis, executive summary, or conclusions.
- Prioritize claims with health, safety, legal, political, or financial impact.
- Prioritize exact numbers over vague impressions.
- Prioritize cited-study claims and claims that lean on external evidence.
- Deprioritize pure framing, rhetorical flourish, and unsupported opinion unless it embeds a factual claim.

## Extraction Rules
- Split compound sentences into separate checkable units when they can receive different verdicts.
- Preserve the exact number, date, and comparison baseline whenever possible.
- Keep the smallest quote span that still preserves meaning.
- Capture the surrounding sentence when a factual claim depends on qualifiers such as "in 2024", "according to", or "among surveyed adults".

## Output Expectations
- Return concise factual claims, numerical claims, and causal claims in plain language.
- Keep each claim specific enough that it can be matched against primary evidence.
- Mark uncertain or ambiguous passages as lower-priority rather than forcing a verdict.
