# AWFAQI validation rules

For order n, the current recorded rules are:

1. R and Q are n × n normal squares containing 1..n exactly once.
2. Every row, column, main diagonal and anti-diagonal of R and Q sums to n(n+1)/2.
3. A is built cell-by-cell using A = n × (R - 1) + Q.
4. A contains 1..n² exactly once.
5. Every row, column and both main diagonals of A sums to n(n²+1)/2.
6. Rank labels, represented by R, do not repeat within any row, column or either main diagonal.

Any change to these rules must be documented and covered by tests.
A historical rank list is not proof of approval: approval requires source R/Q/A,
reproducible construction, a complete audit report and recorded provenance.
