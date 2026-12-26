# Changelog

## December 2026

- Every filer counted as a bank. At the end of 2023 that added $5.8 trillion to $22.2 trillion, of
  which $3.0 trillion were branches of foreign banks, $1.3 trillion Edge corporations and $1.5 trillion
  savings institutions and other charters. Up to 26% of total assets in a quarter did not belong. It
  also created breaks: large Edge corporations in 2001, savings institutions in 2012Q1, and 2012Q4,
  when the raw table lacks most branches of foreign banks.
- 3,058 rows had zero total assets.
- Banks were assigned to a quartile once, by the assets in their first quarter, which compared dollars
  of 1976 with dollars of 2023. The value-weight groups held 41%, 28%, 22% and 10% of assets in 1976Q1
  instead of 25% each, and the "largest banks" had 1 to 6 members, never JPMorgan Chase Bank, Wells Fargo Bank or today's
  Bank of America, N.A. The weights were the assets of the first quarter as well.
- The documentation named the item `bhck2170`, which belongs to holding companies (FR Y-9C).

Effect on the last quarter, 2024Q1, in millions of dollars:

| Series | Q1 | Q2 | Q3 | Q4 |
|------|------|------|------|------|
| Equal-weight, before | 968 | 1,015 | 1,228 | 19,903 |
| Equal-weight, now | 87 | 232 | 530 | 21,761 |
| Value-weight, before | 5,890 | 92,143 | 420,394 | 518,930 |
| Value-weight, now | 17,571 | 271,014 | 1,338,516 | 3,101,873 |
