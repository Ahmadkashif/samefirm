# Status

**State:** done.

**Tests:** `uv run pytest`: `36 passed in 0.14s`

**Demo:** `uv run samefirm demo` (offline, about a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Same key across scripts and forms | `tests/test_names.py` |
| 2. Answer with facts and points | `test_example_registries_link_as_intended`, `test_points_explain_the_score` |
| 3. Numbers overrule the score | A7 and B7, A8 and B9 in `test_example_registries_link_as_intended`; number tests in `tests/test_match.py` |
| 4. Common words never make a likely link | `test_example_registries_link_as_intended` (A6), `tests/test_match.py` |
| 5. Measured on held-out companies against simple methods | `study/results.json`, README table |
| 6. Clear input errors | `test_bad_files_are_errors` |
| 7. Offline demo page | `test_demo_is_self_contained_and_shows_the_saved_study` |

## Known gaps

- A Chinese name in one list and an English translation in the other are not matched.
- The answer key covers only companies with a registration number in both lists, and many are Russian.
- The test half was scored once before the last fixes, as the README explains.
- The demo page's confirm buttons keep decisions only while the page is open.
