# Decisions

Choices that would be expensive to change, and why they were made.

**What we measure.** The share of the expected one-hour move that has happened after `t` seconds,
summarised by the half-time: the `t` at which that share reaches one half. It is a ratio of
expected moves, not of observed ones. On a day when the price ends the hour where it started,
dividing by the observed move would divide by almost zero, and dropping such days would select
events by their outcome.

**Which releases.** Inflation (CPI) and jobs (Employment Situation) reports, both at 08:30 New York
time. Federal Reserve statements are analysed separately, because the press conference 30 minutes
later falls inside the one-hour window.

**Release dates.** CPI and jobs dates are the first-publication dates in ALFRED, the St. Louis Fed's
archive, of the series without seasonal adjustment (`CPIAUCNS`, `PAYNSA`). The adjusted series list
extra dates for yearly revisions, and the statistics bureau's own site blocks automated downloads.
Fed dates come from the Fed's meeting calendars, scheduled meetings only.

**Time zones.** Release times are stored as New York clock time and converted to UTC with the time
zone database. A fixed offset would shift part of every year by an hour.

**Alignment.** Prices are one-second bars, and a bar's closing price is known only when the bar ends.
Bar 0 opens at the release, so the price `k` seconds after the release is the close of bar `k - 1`.

**Improved model.** On data without a reaction, the planned model gave almost the same half-time. The
improved one starts its clock after the quiet first second, lets the noise fade after a release and uses
13 prices per day instead of 5. The [plan](../PREREGISTRATION.md) logs each change.

**Averaging out size and noise.** Divide the move in each of the `K` stretches of time by the noise
expected there, so that $y = M x(\lambda) + \sigma\varepsilon$ with standard normal $\varepsilon$. With
$M \sim N(0, s^2\sigma^2)$, the covariance of $y$ is $\sigma^2 (I + s^2 x x^\top)$. Its determinant is
$\sigma^{2K}(1 + s^2\,x \cdot x)$, and its inverse gives the squared distance
$Q/\sigma^2$ with $Q = y \cdot y - s^2 (x \cdot y)^2 / (1 + s^2\,x \cdot x)$. Integrating
$\sigma^{-K} e^{-Q/(2\sigma^2)}$ over $\log \sigma$ leaves $Q^{-K/2}$, so
$p(y \mid \lambda, s) \propto (1 + s^2\,x \cdot x)^{-1/2}\, Q^{-K/2}$. A test compares this with the
integral done numerically.

**Rejected measures.** Mutual information reduces to a correlation when returns are normal. Measures
based on the surprise in the number need analysts' forecasts, which are not free.
