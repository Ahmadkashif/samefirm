# Data sources and terms

## GLEIF company list (Legal Entity Identifier golden copy)

- **Source:** Global Legal Entity Identifier Foundation, https://www.gleif.org/. Full LEI file, CSV, published 2026-12-30 16:00, from the official golden copy download service.
- **Fetched:** 2026-12-30, one direct download of 495 MB.
- **Terms:** "The data available through the Access Service are provided under the CC0 licence, see CC0 1.0 Universal (CC0 1.0)." Read at https://www.gleif.org/en/meta/lei-data-terms-of-use on 2026-12-30.
- **In the repo:** `src/samefirm/words.json`, a table of how many records use each common word. No company record.

## US sanctions list (SDN list)

- **Source:** US Department of the Treasury, Office of Foreign Assets Control, https://ofac.treasury.gov/sanctions-list-service. File `SDN.XML`, list dated 12/18/2026.
- **Fetched:** 2026-12-30, one direct download of 30 MB from the official list service.
- **Terms:** a work of the US Government. "Copyright protection under this title is not available for any work of the United States Government" (17 U.S.C. 105, read at https://www.copyright.gov/title17/92chap1.html on 2026-12-30). We found no separate licence notice on the list service page.
- **In the repo:** none of it. Only counts and fitted weights.

## Made-up registries

`examples/registry-a.csv` and `examples/registry-b.csv` are synthetic. We wrote them by hand. The companies, addresses and numbers are invented, and any likeness to a real company is accidental. MIT licence, like the code.

## Software

`anyascii` (ISC licence) is installed as a dependency and is not copied here. It turns other scripts into Latin letters.

The MIT licence covers our code only, not the data above.
