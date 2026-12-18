# What does USDA do?

A web page that draws a random card about one USDA program, in plain language, and then shows what has happened to that program since 2024. Every card links to the page of USDA's budget notes it came from.

This page was constructed by Dr. Cynthia Gibas at the University of North Carolina at Charlotte, as a resource for a Spring 2027 section of CTCM 2530 (Interdisciplinary Critical Thinking and Communication).

**Status: draft.** Verification is in progress, and the banner on the page shows how far along it is. Also, 28 of the 45 sources outside the budget notes still need their citation details checked. Most cards were checked against the budget only, so other changes may be missing.

## What's here

- `index.html`: the whole site in one file. It opens in any browser without a server.
- `data/`: the CSV files the page is built from. These are the primary copy, so make changes here and not in `index.html`.
- `scripts/build.py`: checks the data and builds `index.html` from it and `scripts/template.html`.

| File | One row for each | Notes |
|---|---|---|
| `programs.csv` | program (605) | Card text, official name, 2022 cost, page link and supporting quote. `has_card` is `no` for 46 temporary, ended, pilot and overhead programs. |
| `status.csv` | card (559) | What has happened since 2024, with sources. `budget_line` says whether the amounts belong to the program alone or to a larger line it shares. |
| `amounts.csv` | card and year | Millions of dollars, not adjusted for inflation |
| `staff_programs.csv` | staff count in the budget notes | Full-time jobs by fiscal year. `scope` says whether the count is for the program or a larger line. |
| `staff_agencies.csv` | agency | Full-time jobs by fiscal year, and headcounts for January 2025 and January 2026. The two measures count differently, so don't join them. |
| `sources.csv` | source | APA style. Square brackets mark a description used in place of a title. |

Source cells in the data read `label = link`, with ` | ` between sources.

## How a card is verified

Dr. Gibas reads the quoted passage in the PDF and decides whether the card represents it well. Then the card's row in `programs.csv` gets `verified` = `TRUE`, with `verified_by` and `verified_on` (YYYY-MM-DD). The progress bar counts these rows.

This check covers the card itself: its title, description and official name. It does not cover what has happened since 2024, which comes from other sources listed in `status.csv`.

## How a status is decided

Program descriptions come from USDA's 2024 Explanatory Notes and describe fiscal year 2022. The updates compare fiscal 2024 with fiscal 2026 and with the President's 2027 budget request, mostly from the 2027 notes.

- **Ended:** the program stopped because of a new law, public notice or court decision.
- **Cut:** funding fell by at least 10 percent, promised funding was cancelled, or a new law changed the source of its funding, for example by shifting costs to states. Losing staff does not count as a cut by itself.
- **Under threat:** the 2027 request would cut the program by 25 percent or more. A proposed move to another department does not count.
- **Moved or changed:** the program exists, but its function, rules or home agency changed.
- **Grew:** funding rose by 10 percent or more, or a new law expanded benefits.
- **No major change found**
- **Can't tell:** the budget gives no clear answer.

When a program shares a larger budget line, a cut to that line reads "Can't tell," unless the request would cut the line by half or more. Then it reads "Under threat." Spending that rises and falls with need, such as school meals and crop payments, is never marked "Cut" or "Grew" from the total alone.

## Build

```
python scripts/build.py
```

It needs only the Python standard library. If a check fails, it lists the problems and leaves `index.html` alone.

## License

Code: MIT ([LICENSE](LICENSE)). Data: CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)). Sources keep their own terms. The USDA PDFs are not in this repository.
