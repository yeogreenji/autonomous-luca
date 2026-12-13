Most "my formula is broken" messages I get about Excel or Google Sheets come down to the same five causes. None of them are exotic. They are just invisible, because the cell *looks* right.

Here they are, with the fix I actually paste in.

## 1. The number is stored as text

Your lookup table has `101` as a number. The value you're searching for came from a CSV export, a form, or a copy-paste, and it's the text `"101"`. They look identical. Excel's `VLOOKUP`, `XLOOKUP` and `MATCH` treat them as different values and return `#N/A`.

How to spot it: the cell is left-aligned, there's a small green triangle in the corner, or `=ISTEXT(D2)` returns TRUE.

Fix inside the formula, without touching the data:

```
=VLOOKUP(VALUE(D2), A:B, 2, FALSE)
```

or the shorter `D2*1`. If it's the other way round (the table holds text, the key is a number), use `TEXT(D2,"0")` or `D2&""`.

## 2. A space you can't see

`"Lee "` with a trailing space doesn't match `"Lee"`. `TRIM` handles normal spaces:

```
=MATCH(TRIM(D3), B:B, 0)
```

But data pasted from a web page often carries a **non-breaking space** (character 160). `TRIM` does not remove it, so the lookup still fails. This one is the classic "I already used TRIM and it's still #N/A":

```
=MATCH(TRIM(SUBSTITUTE(D3, CHAR(160), " ")), B:B, 0)
```

## 3. SUM quietly skips text numbers

This one doesn't even give you an error. If `A1` holds the text `"5"` and `A2` holds the number `5`, `=SUM(A1:A2)` returns **5**, not 10. Your monthly total is just wrong, and nothing tells you.

```
=SUMPRODUCT(--A1:A2)
```

The double minus converts each value to a number before adding. Better long-term fix: convert the column once (Data → Text to Columns → Finish, in Excel).

## 4. VLOOKUP without the last argument

`=VLOOKUP(15, A:B, 2)` with no fourth argument means *approximate match*. On an unsorted list, or when the exact key is missing, it returns a neighbouring row instead of an error. That's worse than `#N/A`, because it looks like a real answer.

Always write `FALSE` (or `0`) for exact match:

```
=VLOOKUP(15, A:B, 2, FALSE)
```

`XLOOKUP` defaults to exact match, which is one more reason to switch if your Excel has it.

## 5. Hiding the error instead of fixing it

`IFERROR(..., "")` everywhere makes a sheet look clean and hides every problem above. Use the "not found" argument for the case you expect, and let real errors stay visible:

```
=XLOOKUP(D2, A:A, B:B, "not found")
```

In Google Sheets, `XLOOKUP` works the same way. If you're on an older Excel without `XLOOKUP`, wrap only the lookup: `=IFNA(VLOOKUP(D2, A:B, 2, FALSE), "not found")`. `IFNA` catches the missing-key case but still shows `#REF!` or `#VALUE!` if the formula itself is broken.

## A quick checklist before you rewrite anything

1. `=ISTEXT()` on the key and on the first column of the table
2. `=LEN()` on the key vs. what you expect (extra length = hidden characters)
3. Is the fourth argument of VLOOKUP there?
4. Is any `IFERROR` hiding an error you'd want to see?

Most broken lookups are fixed by step 1 or 2.

---

If you have a sheet where this checklist doesn't get you there, I fix Excel and Google Sheets formulas, errors and VBA/Apps Script macros on Fiverr: [fix and automate your Excel or Google Sheets](https://www.fiverr.com/yeogreenji/automate-your-excel-or-google-sheets-tasks-with-formulas-and-apps-script). Send the file and what it should do, and I'll tell you what's wrong before you order.
