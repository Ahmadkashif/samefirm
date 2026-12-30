# samefirm: spec

**User.** An analyst who checks companies and has to decide whether a record in one registry and a record in another are the same firm.

**Core idea.** Write names from any alphabet the same way, set the legal form aside, let rare words count for more than common ones, and show every proposed link with the evidence for and against it. A registration number, where both records have one, overrules the score.

## Acceptance criteria

1. The same name in another script, romanisation or legal-form wording gives the same comparison key. Different words do not.
2. Each proposed pair has one of the answers `same number`, `likely same`, `check`, `different number`, with the facts and points behind it.
3. Two different registration numbers of the same kind rule a link out, even when the names are identical. The same number links two records even when the names differ.
4. Shared common words alone never make a likely link.
5. On real records, with registration numbers hidden from the matcher, right and wrong links are counted on companies not used for tuning, and compared with exact names and plain spelling similarity.
6. Bad input files give a clear error.
7. The demo runs offline on made-up companies and shows both records and the evidence side by side.

## Out of scope

- People, ownership graphs, court records and news articles.
- Deciding whether a company is sanctioned. A link is a lead for a person to check.
- Fetching registry records.
