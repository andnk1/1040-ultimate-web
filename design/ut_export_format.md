# UT data entry export — the file format (the contract with UT Data Entry)

The browser app only **produces** this file. UT Data Entry is a separate app on Lady's computer: it reads the file, types the
`bot` rows into UltraTax Source Data Entry and skips the `hand` rows. The file is the only link between the two apps
(`APPS_ARCHITECTURE.md`, rule 3). A change here is agreed with Lady and built in both apps together.

The test `tests\test_ut_export_format.py` reads the two tables below and checks the export against them (column names and
order, Part II items, every rule in "Rules per column"). Change this file and the code together, or the test fails.

The export covers K-1s (1065) from the K-1 UT page ("Export for UT data entry"), and since 2026-12-01 every form tab the
program reads (W2, 1098-M, 1099-R, 1099-Comp …: **Export for UT data entry** under the tab, one CSV per form type) - same
columns, rules for those forms under "Other forms (the form tabs)". UT Data Entry reads only K-1s today; the other forms wait
for its Tab maps.

## File
- CSV, UTF-8, comma-separated, a header row, then one row per line of one form. Fields with commas are quoted (standard CSV).
- Only verified data: the corrected amount when there is one, else the amount on the document. A copy of the same form is
  exported once. Only K-1s marked Ready on the K-1 UT page are exported. A form tab exports every form on it, with the tab's
  corrections.

## Columns

| Column | Example | What it holds |
|---|---|---|
| `form` | 1065 | the form type: 1065 (K-1), or a form tab's (table "Forms" below) |
| `doc_id` | 3f9a1c0b2d4e5f60#2 | one form: the file's fingerprint (16 characters) `#` the page of that K-1 in its file (a form tab: the form's number in the file, 1, 2 …) — the bot groups lines by it (and `form`: a brokerage statement is one `doc_id` split by form) |
| `payer_ein` | 12-3456789 | partnership / employer / payer EIN as printed |
| `payer_name` | DEMO PARTNERS LP | as printed |
| `recipient_id` | XXX-XX-1234 | partner ID as printed (K-1 box E); a form tab: the last 4 of the SSN (W-2 box a, else the first SSN on the form's pages) |
| `box` | 20 | the box number, or a Part II item (table below) |
| `code` | A | the box code; blank for boxes without codes and for Part II items |
| `amount` | 63.00 | a box line: the amount with cents (UT Data Entry rounds), or `X` for a ticked check box. A Part II item: its value as text. `K1_…`: the ending amount with cents |
| `valid_in_ut` | Y | `Y` / `N` from the 1040's code list; blank for boxes without codes and for Part II items |
| `entry` | bot | `bot` = the bot types it; `hand` = typed by hand in UltraTax, the bot skips it. Blank when the `ut_entry` setting is off |
| `entry_reason` | Only 3 rows in Source Data Entry | why `hand`; blank for `bot` |
| `note` | see statement | free text, ignored by the bot (`from statement` / `added line` for lines added on the K-1 pages) |

## Part II items (K-1 1065)

Exported before the K-1's box lines, one row each, value as printed. An item not read is left out (`N` when every amount is 0).

| Item | Entry | `amount` example |
|---|---|---|
| `G` | hand | `Limited` / `General` |
| `H1` | hand | `Domestic` / `Foreign` |
| `J` | hand | `Profit 0.718528% -> 0.665511%; Loss …; Capital …` (beginning -> ending) |
| `K1_nonrecourse` | bot | `67.00` (ending; a 0 is left out) |
| `K1_qualified` | bot | `0.00` is never exported (a 0 is left out) |
| `K1_recourse` | bot | `12.50` |
| `L` | hand | `36588 -> 23164` (beginning -> ending) |
| `M` | hand | `Yes` / `No` |
| `N` | hand | `0 -> 691058` (beginning -> ending) |

## Other forms (the form tabs)
Built 2026-12-01 (`coreormexport.py`). One row per box with a value: an empty box, a 0 and an unticked check box are left
out. Each box's description is in `note`. `payer_ein` = the W-2's box b (other forms: blank - not read); `payer_name` = the
W-2's employer, the 1098's lender, else the issuer read from the document. `entry` is blank (no entry rules for these forms
yet - K-1s only), except the lines the bot can't type: `hand` with the reason.

### Forms

| Tab | `form` | Notes |
|---|---|---|
| W2 | W2 | |
| 1098-M | 1098 | |
| 1098-E | 1098-E | |
| 1098-T | 1098-T | |
| 1095-A | 1095-A | line 33 column C = box `33C` |
| 1099-R | 1099-R | |
| 1099-SA | 1099-SA | |
| SSA-1099 | SSA-1099 | |
| 1099-Comp, 1099-B, 1099-DIV, 1099-INT, 1099-OID, 1099-MISC, 1099-NEC | 1099-INT, 1099-OID, 1099-DIV, 1099-B, 1099-MISC, 1099-NEC | split by form; §1256 (box 11) goes on 1099-B; the federal withholding (box 4) on the form the reader read, else the statement's first form with an amount |

No 1099-DA (Lady, 2026-12-01): digital assets go into UltraTax from the crypto report (Koinly), which includes and reconciles
the 1099-DA. The 1099-DA tab has no export, and a statement's Form 8949 boxes G–L are left out.

### Codes

The `code` column on these forms. `valid_in_ut` is `Y` / `N` only for a code from a code list; blank otherwise.

| Form | Boxes | `code` holds | `valid_in_ut` |
|---|---|---|---|
| W2 | 12 | the box 12 code (A … II) | Y / N (the IRS list) |
| W2 | 15, 16, 17 | the state (2 letters) | blank |
| W2 | 18, 19 | the locality name | blank |
| 1099-B | 1d, 1e, 1f, 1g, gain | the Form 8949 box (A–F; X = term not known); blank = no box printed | Y (A–F) / N (X) |

1099-B lines are the totals per Form 8949 box (the firm's way): proceeds 1d, cost 1e, market discount 1f, wash sale 1g.
The gain is not exported (UltraTax works it out) - only when no proceeds / cost was read: box `gain`,
`hand`. A term with no Form 8949 box printed: its totals with no code, `hand`.

### Text boxes

`amount` holds the box as printed (not a number) on these boxes.

| Form | Box | `amount` |
|---|---|---|
| W2 | 15 | the state ID number |
| 1098 | 3 | the mortgage origination date |
| 1098 | 8 | the property's address or description |
| 1098 | 9 | the number of properties |
| 1099-R | 7 | the distribution code(s) (the IRA/SEP/SIMPLE box is its own box 7 row with `X`) |
| 1099-R | 8 | other (amount / %, as printed) |
| 1099-R | 9a | your percentage of total distribution |
| 1099-R | 11 | 1st year of designated Roth contributions |
| 1099-R | 13 | date of payment |
| 1099-R | 15 | state / payer's state no. |
| 1099-R | 18 | name of locality |
| 1098 | 11 | the mortgage acquisition date |
| 1099-INT | 7 | foreign country or U.S. territory |
| 1099-INT | 14 | tax-exempt and tax credit bond CUSIP no. |
| 1099-DIV | 8 | foreign country or U.S. possession |
| 1099-SA | 3 | the distribution code |
| 1099-SA | 5 | HSA / Archer MSA / MA MSA |

## Rules per column (what the test checks)
1. The header row is exactly the column names above, in that order.
2. `form` is `1065` (K-1 UT) or one of the forms in the table "Forms".
3. `doc_id` is 16 lowercase hex characters (a brokerage package split by account: `~` and the account's last 4 after them),
   `#`, a number.
4. `box` is a box number (digits, sometimes with a letter, e.g. `9a`, `13`, `33C`), one of the Part II items above, or `gain`
   (1099-B).
5. A Part II item row: `code` and `valid_in_ut` blank; `K1_…` rows have an amount with two decimals, not 0.
6. A box line: `amount` has two decimals (a minus sign for a loss), is `X`, or (a box in "Text boxes") text; `valid_in_ut`
   is `Y` / `N` when the line has a code from a code list (K-1 codes; table "Codes"), blank otherwise.
7. `entry` is `bot`, `hand` or blank; `entry_reason` is filled for `hand` and blank for `bot`. The Part II items take the
   entry shown in the table above.
8. Every row of one `doc_id` has the same `payer_ein`, `payer_name` and `recipient_id`.
