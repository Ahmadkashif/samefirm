# samefirm

The same company can sit in two registries under different alphabets, spellings and legal-form names, often with no shared number. samefirm proposes which records match and puts the evidence for and against beside each one, so a person confirms instead of searching.

![Demo page: two made-up company records side by side with the evidence, then the study results](demo/screenshot.png)

## Quick start

```sh
uv run samefirm demo          # offline, two made-up registries, writes demo/index.html
```

Compare your own files:

```sh
uv run samefirm link examples/registry-a.csv examples/registry-b.csv
```

A file needs `id` and `name`. It can also have `other_names` (split by `|`), `address`, `city`, `postcode`, `country` (two letters) and `number`. Add `--json` for machine output.

| Answer | Meaning |
|---|---|
| `same number` | Both records carry the same registration number |
| `likely same` | No shared number, but the rest agrees strongly |
| `check` | Some agreement. Most of these need a person, and many are wrong |
| `different number` | The names look alike, but the numbers show two companies |

## How it works

1. **Write names the same way.** Every script is turned into Latin letters. Spelling habits are folded together, so Юхнов, Yukhnov and Iukhnov agree.
2. **Set the legal form aside.** OOO, LLC and "obshchestvo s ogranichennoy otvetstvennostyu" are one form. It counts as evidence of its own.
3. **Rare words count for more.** "Trading" says little and "Kvartsit" says a lot. The weights come from word counts in 3.5 million company records.
4. **Weigh the rest.** Country, city, postcode and street add or take away points. The points come from a small logistic regression with 11 inputs, saved in `src/samefirm/model.json`, so every score can be added up by hand.
5. **Numbers overrule.** Company numbers from Germany, the US, Canada, the UAE and Mexico are ignored, because there the same number can belong to unrelated companies in different local registers.

No language model is used.

## Measured results

We matched the 10,133 companies and other bodies on the US Treasury (OFAC) sanctions list against all 3,544,228 records in the GLEIF company list. Registration numbers were hidden from the matcher and used as the answer key. Listed companies were split in two: 166 known pairs to tune on and 193 to test on. Every method with a cutoff was tuned to be right 95% of the time.

| Method | Right | Wrong | Unsettled | Known pairs found | Right share of settled links |
|---|---|---|---|---|---|
| **samefirm** | 157 | 3 | 37 | 81.3% (75% to 86%) | 98.1% (95% to 99%) |
| similar spelling after romanising, same country | 145 | 4 | 42 | 75.1% (69% to 81%) | 97.3% (93% to 99%) |
| similar spelling, same country | 130 | 3 | 36 | 67.4% (60% to 74%) | 97.7% (94% to 99%) |
| exact name, same country | 129 | 3 | 32 | 66.8% (60% to 73%) | 97.7% (94% to 99%) |
| samefirm, likely or check | 180 | 162 | 500 | 93.3% (89% to 96%) | 52.6% (47% to 58%) |

- **More links found at the same care.** samefirm found 12 more right links than spelling similarity after romanising (95% interval 5 to 20) and 28 more than exact names (18 to 38).
- **Much of the gain comes from step 1 alone.** Romanising before comparing spelling already lifts a plain method from 130 to 145 right links.
- **Unsettled** links are ones where the numbers can neither confirm nor rule out the match. They are not in the "right" share, and nobody has checked them by hand.
- **By script of the GLEIF name**, samefirm found 98 of 117 Cyrillic pairs, 54 of 61 Latin ones and only 3 of 13 Chinese, Japanese or Korean ones.
- **`check` is a wide net.** With it, 180 of the 193 known pairs are found, but only about half of the settled proposals are right.

To run it again:

```sh
sh scripts/fetch.sh                    # 525 MB in two downloads; the lists change daily
uv run python scripts/prepare.py       # about 5 minutes
uv run samefirm study                  # about 9 minutes with 6 processes
```

## Limits

- **Translated names are missed.** If one list has a Chinese name and the other an English translation, there is nothing to compare. This is most of the Chinese gap.
- **Arabic and Persian are weak.** Those scripts leave out short vowels, so romanised names rarely agree. There were only 2 known test pairs.
- **The answer key is partial.** It covers companies that have a number in both lists. Many are Russian firms, so the results say most about Russian names.
- **The test half was scored once before the last fixes.** That first version was no better than spelling similarity. The fixes came from reading mistakes in the tuning half only: a lower cap on word rarity, an exact-copy signal, Hong Kong filed under China, and dropping number systems that are only local. The last one also changed the answer key.
- **One company, one LEI.** We count any other LEI for a matched company as wrong. A few of those are branches or duplicates.
- Companies only. People, ownership links, court records and news are not covered.
- A proposed link is a lead for a person to check. It does not say that any company is sanctioned. This is not legal or compliance advice.

## Data

GLEIF data is CC0. The sanctions list is a US Government work. No record from either is in this repo, only word counts, fitted weights and totals. The example registries are synthetic. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Licence

MIT, for the code.
