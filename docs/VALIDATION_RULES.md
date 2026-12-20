# AWFAQI validation rules

For order n, the current rank-position model is:

1. R is n×n. Every row, column and both main diagonals are permutations of 1..n.
2. Q is n×n with entries in 1..n.
3. Every row, column and both main diagonals of Q sum to n(n+1)/2.
4. For each rank r, the Q values in the n cells where R=r are exactly 1..n once each.
5. A is built cell-by-cell using A = n × (R - 1) + Q.
6. A contains 1..n² exactly once.
7. Every row, column and both main diagonals of A sums to n(n²+1)/2.

Important: neither R nor Q is required to be a global permutation of 1..n over all n² cells. R is a rank arrangement; Q is a within-rank position assignment. The within-rank Q condition is essential for normality of A.

Any change to these rules must be documented and covered by tests.
A historical rank list is not proof of approval: approval requires source R/Q/A,
reproducible construction, a complete audit report and recorded provenance.
