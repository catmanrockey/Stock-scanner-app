# Custom screen — the rule builder

The screen takes one line of text and returns the rows that match. It reads
this text with a small parser, not with Python. So a rule can compare numbers
and words, and it cannot run code.

## How to write a rule

- Compare a field with a number: `[P/B] < 1.5`.
- Join comparisons with `and`, `or`, `not`, and use brackets to group.
- Write a field name in square brackets when it holds a space, a slash or a
  bracket. A short name can be written bare: `P/E < 20`.
- A percent field is in percent units. `[ROIC Spread %] > 10` means ten
  percent. A trailing `%` is accepted and ignored.
- Compare a word field with `=` or `!=` and quotes:
  `[Sector] = 'Technology'`.

## Examples

`[P/B] < 1.5 and [Composite Score] > 70`

*You asked for names with P/B under 1.5 and Composite Score above 70.*

`[Shareholder Yield %] > 4 and [F-Score (0-9)] >= 7`

*You asked for names with Shareholder Yield % above 4 and F-Score (0-9) at or above 7.*

`[Altman Z] > 3 and [ROIC Spread %] > 0 and [P/E] < 25`

*You asked for names with Altman Z above 3 and ROIC Spread % above 0 and P/E under 25.*

`[Ohlson O] < -3 and [Sector] = 'Technology'`

*You asked for names with Ohlson O under -3 and Sector equal to “technology”.*

## Fields you can use

| Field | Type | Meaning |
|---|---|---|
| `Ticker` | text | the symbol |
| `Company` | text | company name |
| `Sector` | text | sector |
| `Industry` | text | industry |
| `Country` | text | home country |
| `Cap Tier` | text | size group, e.g. Large Cap |
| `Bucket` | text | the app's grouping, e.g. Core Quality |
| `Status` | text | the app's label, e.g. IN BUY ZONE |
| `Action` | text | the app's suggested action |
| `Gates` | text | risk gates that fired, or PASS |
| `Test Record` | text | passes over tests, e.g. 12/16 |
| `Insider Signal` | text | insider buying or selling summary |
| `200 Trend` | text | price against its 200-day average |
| `Price` | num | last price in dollars |
| `Fair Value` | num | the app's fair value in dollars |
| `Fair Value Gap %` | num | price against fair value, in percent |
| `Buy Zone Gap %` | num | price against the safe buy line, in percent |
| `Analyst Target` | num | average analyst target in dollars |
| `Safe Buy / Stop` | num | the app's safe buy price |
| `52W High` | num | highest price in the last year |
| `52W Low` | num | lowest price in the last year |
| `200-DMA` | num | 200-day average price |
| `52W Pos %` | num | where today sits in the 52-week range, 0 to 100 |
| `P/E` | num | price over earnings |
| `P/B` | num | price over book value |
| `EV / EBIT` | num | enterprise value over operating profit |
| `Div Yield %` | num | dividend as a percent of price |
| `Shareholder Yield %` | num | dividends plus buybacks, in percent |
| `5Y Val Percentile` | num | valuation against its own five-year range, 0 to 100 |
| `Composite Score` | num | the app's 0 to 100 score |
| `Quality Score` | num | the quality model's score |
| `Inst Pts (/20)` | num | institution-style points, out of 20 |
| `Strat Pts (/12)` | num | strategy points, out of 12 |
| `Moat Pillars (/5)` | num | moat checks passed, out of 5 |
| `F-Score (0-9)` | num | Piotroski's nine checks |
| `Altman Z` | num | bankruptcy test; above 3 is safe |
| `Ohlson O` | num | bankruptcy test; below -3 is safe |
| `Beneish M-Score` | num | earnings-manipulation test; below -2.2 is clean |
| `ROE %` | num | return on equity, in percent |
| `ROIC Spread %` | num | return above the cost of money, in percent |
| `ROIIC %` | num | return on new invested capital, in percent |
| `GP/Assets %` | num | gross profit over assets, in percent |
| `Cash Conv %` | num | free cash flow over net income, in percent |
| `SEC SBC %` | num | stock pay over cash from operations, in percent |
| `Interest Cov` | num | times operating profit covers interest |
| `Owner EPS` | num | owner earnings per share |
| `3Y Revenue Growth %` | num | yearly revenue growth over three years |
| `Asset Gr %` | num | yearly growth of total assets |
| `12-1M Mom %` | num | price gain over the past year, skipping the last month |
| `3Y Vol %` | num | how much the price moves, in percent a year |
| `Beta` | num | movement against the market |
| `Short % Float` | num | shares sold short, as a percent of the float |
| `Days to Cover` | num | days of trading needed to close the short |
| `C-Suite Buys` | num | number of executive buys on record |
| `Evidence Coverage %` | num | share of the inputs that were found |

## What the screen cannot do

- It cannot compare two fields with each other. `[P/E] < [P/B]` is refused.
  Every rule compares a field with a fixed number or word.
- It cannot do arithmetic. `[P/E] / 2 < 10` is refused.
- It cannot see fields the scan did not fill. A row with no value for the
  field drops out of the answer instead of counting as zero.
- It cannot rank. It returns a yes or no for each row. Use the app's score
  columns in the rule if you want a ranked list.
- It cannot run code. Words like `import`, `exec`, `eval` and `open(` are
  refused before the rule is read.

## Limits

- Longest rule: 300 characters.
- A rule is read left to right, with `and` and `or` at the same strength.
  Use brackets when you mix them.
- A bad rule returns a message that names the field or word to fix, and a
  near miss suggests the right field: `P/Book` gives “Did you mean P/B?”.
