# Preregistration

Written before any estimation code exists and before any release-day price data has been examined
beyond the kill-check plots in #6. Deviations from this plan are logged in the deviations section
below, with the reason, rather than edited into the text above it.

## Hypothesis

Scheduled US macro releases are incorporated into the BTCUSDT price within seconds rather than
minutes.

Stated as a testable claim: **the population half-time of incorporation is under 60 seconds.** The
half-time is the $\tau$ at which half the eventual move has occurred, $\phi(\tau) = 1/2$:

$$\tau_{1/2}(\lambda) = \frac{1}{\lambda}\,\ln\frac{2}{1 + e^{-\lambda H}}$$

The claim is that the posterior median of $\tau_{1/2}(\exp(\mu))$ is below 60 s and the 95% credible
interval excludes values above it.

The direction is not predicted. The sign of the move follows the sign of the surprise and the
surprise is unobserved; the study measures speed only.

## Estimand

$\phi(\tau) = m(\tau)/m(H)$, the fraction of the eventual move realised by event time $\tau$, where
$m(\tau) = \mathbb{E}[R(\tau)]$ and $H = 1$ hour. Reported at 1 s, 10 s, 1 min, 10 min and 1 h.

Full statement in `docs/framings/fraction-of-move.md`, symbols in `docs/framings/notation.md`,
decision and rejected alternatives in `docs/adr/0002-estimand-and-primary-sample.md`.

## Sample

BTCUSDT 1-second spot klines from `data.binance.vision`.

CPI and Employment Situation releases from **2017-09-01 to 2026-07-31**, 214 events. Both boundaries
are set by data availability, not by inspection: coverage begins the month after BTCUSDT's listing
day, which is the first month with a full second-by-second record, and ends at the last complete
month in the archive. Counts by year are in `docs/framings/sample.md`.

FOMC statements are excluded from the primary sample. The chair's press conference begins at
14:30 ET, inside the one-hour window, at every meeting since 2019, so $m(H)$ would measure the
statement and the press conference jointly. FOMC is fitted separately as a robustness check and
reported as contaminated by construction.

## Exclusions

Fixed here, before the data is inspected. An event is dropped only if:

1. The daily kline archive for the release date is missing or fails checksum verification.
2. Fewer than 95% of the seconds in $[-300, +3600]$ around the release carry a trade.
3. No trade occurs in the 60 seconds before the release, so $P(0^-)$ is undefined.

No event is dropped for having a small eventual move, an unexpected sign, an implausible rate, or a
poor fit. The count of exclusions and the reason for each is reported alongside the results.

## Analysis

For each event $e$ and horizon $\tau_k$, $R_e(\tau_k) = \log P_e(\tau_k) - \log P_e(0^-)$, where
$P_e(0^-)$ is the last traded price strictly before the release instant.

$$\mathbf{R}_e \sim \mathcal{N}(\mathbf{m}_e, \Sigma_e), \qquad
\Sigma_{e,jk} = \varsigma_e^2 \min(\tau_j, \tau_k)$$

$$m_e(\tau) = M_e\,\frac{1 - e^{-\lambda_e\tau}}{1 - e^{-\lambda_e H}}$$

$$\log\lambda_e = \mu + \sigma z_e, \quad z_e \sim \mathcal{N}(0,1); \qquad
\log|M_e| \sim \mathcal{N}(\mu_M, \sigma_M^2), \ \operatorname{sign}(M_e) \text{ free}$$

Priors:

| Parameter | Prior | Reason |
| :-- | :-- | :-- |
| $\mu$ | $\mathcal{N}(-2.7,\ 1.5^2)$ | centred on a 10 s half-time, spanning 0.5 s to 200 s at two SD |
| $\sigma$ | $\mathrm{HalfNormal}(1)$ | admits $\sigma \to 0$, so homogeneity is not excluded a priori |
| $\mu_M$ | $\mathcal{N}(\log 30,\ 1^2)$ | 30 bp, order of the moves in the #6 grid |
| $\sigma_M$ | $\mathrm{HalfNormal}(1)$ | |
| $\log\varsigma_e$ | $\mathcal{N}(\nu, \omega^2)$, $\nu \sim \mathcal{N}(0, 2^2)$, $\omega \sim \mathrm{HalfNormal}(1)$ | background volatility varies by an order of magnitude across the sample |

The prior on $\mu$ is informed by the nine kill-check events in #6. This is a soft reuse of data
that also enters the sample. It is disclosed rather than avoided: the prior is deliberately wide,
and at $E = 214$ the posterior on $\mu$ is data-dominated. A sensitivity check refits with
$\mu \sim \mathcal{N}(0, 3^2)$ and reports whether the conclusion changes.

Fitted by the No-U-Turn sampler in NumPyro: 4 chains, 1000 warmup and 2000 sampling iterations each,
`target_accept_prob = 0.8`, seeded and recorded.

A fit is accepted only if $\hat{R} < 1.01$ for every parameter, bulk and tail effective sample size
exceed 400, and there are zero divergent transitions.

`target_accept_prob` is fixed here because raising it is the standard way to make divergences
disappear without addressing what caused them. Divergences are a failed fit: they indicate the
sampler could not traverse the posterior geometry, so the draws are biased. If they occur, the
response is to report them and diagnose the geometry, not to retune until they vanish.

Uncertainty is reported as 95% credible intervals, the 2.5th and 97.5th percentiles of the posterior
draws. Every reported number carries one, and derived quantities such as the half-time are computed
per draw rather than from a point estimate.

## Before the real data

Both checks run before any release-day data is loaded, and both have criteria fixed here so that
neither can be declared passed by inspection.

**Prior predictive.** Draw parameters from the priors alone and simulate returns. At least 95% of
simulated $|R(H)|$ must fall below 500 bp, the order of the largest one-hour moves in the #6 grid. A
prior that routinely generates hour-long moves larger than any observed is misspecified regardless
of how the posterior behaves.

**Recovery.** Simulate 100 datasets of 214 events each, with parameters drawn from the priors. Fit
each and record whether the 95% credible interval for the population half-time contains the value
used to generate it. Coverage must fall in [90%, 99%], the two-standard-error band around 95% at 100
replicates rounded to whole percent. Coverage below that means the intervals are too narrow and
every reported uncertainty is overstated.

If either check fails, no release data is fitted until the model is repaired and both are rerun.

## Planned robustness checks

Declared now so that none can be presented later as though it had been planned.

1. **Terminal horizon.** Refit with $H \in \{30\,\mathrm{min},\ 4\,\mathrm{h}\}$. $H$ enters $\phi$
   through $1 - e^{-\lambda H}$, so this matters most when the half-time approaches $H$.
2. **Functional form.** Fit a two-component alternative permitting overshoot and compare by expected
   log predictive density. Two panels of the #6 grid already look like overshoot.
3. **Baseline definition.** Refit with $P(0^-)$ as the mean price over the 10 seconds before
   release, in place of the last tick, to bound bid-ask bounce at the baseline.
4. **Release type.** Estimate $\mu$ separately for CPI and the Employment Situation.
5. **Time.** Estimate a linear trend in $\mu$ over the years in the sample.
6. **Prior sensitivity.** As above, the wide prior on $\mu$.
7. **FOMC.** Fitted separately, reported as contaminated.

Checks 4 and 5 are secondary. At $E = 214$ their intervals are expected to be wide, and a wide
interval will be reported as wide rather than read as a null.

## What would falsify the hypothesis

The hypothesis is falsified if the 95% credible interval for the population half-time lies entirely
above 60 seconds. It is unsupported, rather than falsified, if the interval straddles 60 seconds;
that outcome is reported as an inconclusive measurement with the interval stated, not as a positive
finding.

Two further outcomes are recorded as failures of the study rather than results:

- The residual diagnostic shows systematic overshoot, so no single rate describes the path. The
  incorporation curve would then be uninterpretable and the finding is about the shape instead.
- Sampling does not converge under the criteria above, so the posterior is not characterised.

A null or an inconclusive result is published with the same prominence as a positive one. No
outcome licenses adding an unplanned analysis to obtain a different one.

## Deviations

Each entry states what changed, when, and why.

### 2026-08-30 — primary sample is 212 events, not 214

The verified release calendar (#17, `src/pricediscovery/release_calendar.csv`, sources in ADR 0003)
holds 106 CPI and 106 Employment Situation releases over 2017-09-01 to 2026-07-31, not 107 each. The
2025 federal shutdown removed two: no CPI was released in November 2025 (the September report was
delayed to 2025-10-24) and the October 2025 Employment Situation was cancelled. Both are absent from
the calendar, not imputed (ADR 0001).

The count is a fixed input to one procedure here: the recovery check simulates 100 datasets of
**212** events each, in place of 214. Every "$E = 214$" in `docs/framings/` and `docs/limitations.md`
is now 212. The 214 in the Sample and Analysis sections above is left as written, per the rule
against editing the plan body. FOMC, a robustness input only, is **71** realised scheduled
statements against the 45 + 29 cadence estimate that was in `docs/framings/sample.md`.

### 2026-12-23: a simpler study, fixed before looking at the results

Written and published together with the analysis code, before that code was run on release days.
Until now only the nine pilot dates had been looked at, plus one Fed-day price printed in an old
notebook. The model and decision documents named above are at commit `deca3bd`;
`docs/decisions.md` replaces them.

**Changed**

1. **Size and noise assumptions.** The registered ones fail the plan's own check: 15% of simulated
   one-hour moves exceed 500 bp, against the 5% allowed. They also left the direction of the move
   undefined. A day's move is now drawn from a normal distribution around zero, scaled by that day's
   own noise. The scale varies between days: its logarithm is normal, with mean `N(log 30, 1)` and
   standard deviation `HalfNormal(1)`. The noise level has a flat prior on its logarithm. Nothing is
   measured in absolute basis points any more, so the 500 bp check no longer applies.
2. **Meaning of the average.** Size, noise and speed belong to each day, and the half-time is that of
   the median day. The formula in the plan averages returns across days, where rises and falls cancel.
3. **Calculation.** Only four unknowns remain after integrating out each day's size and noise, so the
   posterior is computed on a grid instead of sampled. The convergence rules have nothing to apply to.
4. **Trading filter.** The rule stays, but Binance also writes a bar for seconds without a trade, so
   trades are counted instead of bars. Many days before 2020 will fail it. A fit on all days is
   reported next to the main one.

**Added**

5. **Direction check.** In simulations where prices only become noisier after the release, without
   any reaction, the model still reports a half-time of about 4 s. So we count how often the next
   stretch of time continues in the direction of the move so far. The half-time is called a reaction
   speed only if the 95% interval for the stretch from 1 to 10 s lies above 50%. If it does not, a
   reaction faster than a second cannot be told apart from noise. An interval below 50% in a later
   stretch is reported as overshooting.
6. **Ordinary days.** The last weekday before each release is shown for comparison.
7. **Resolution.** Prices come once per second, so a shorter half-time is reported as "under 1 s".

**Dropped** to keep the study small: the two-component model (check 2) and the trend over the years
(check 5).

**Recovery test:** 94 of 100 simulated studies had an interval containing the true half-time, inside
the required 90 to 99.

### 2026-12-23: after seeing the results

The entry above and the code it describes were published as commit
[`bb6b298`](https://github.com/i-staykov/proj-price-discovery/commit/bb6b298) in pull request #83, before
the first run.

1. **The direction check failed.** From 1 to 10 s, 53% of days continue in the same direction (95%
   interval 44 to 62%). By the rule above, the planned half-time of 8.4 s (6.9 to 10.5) is not called a
   reaction speed.
2. **Flip test, added.** With a random direction for every stretch of every day, the planned model
   still gives 7.5 s. It mistakes extra noise after a release for a reaction.
3. **Improved model, added.** The clock starts one second after the release, because prices barely move
   before that. Each stretch has its own noise level, with prior `N(0, 1)` on its logarithm relative to
   the last stretch. The half-time is 2.7 s after the release (1.8 to 4.8). On flipped data the model
   gives 1.3 s, and none of 200 flipped versions fits as well as the real data. Starting the clock after 2 s instead gives a much
   longer time, so the result depends on this choice.
4. **Status.** The plan ruled out adding an analysis to get a different outcome. So the planned result
   stands as it is, and the improved one is exploratory.
5. **Calculation.** Both models now use the most probable values and the curvature around them, because
   the extra noise levels do not fit on a grid.
6. **Recovery test of the improved model.** 92 of 100 intervals contain the truth across the starting
   assumptions. In a market like the real one it is 86, below the required 90, and all 14 misses are
   too fast.

### 2026-12-24: more checks of the improved model, exploratory

1. **Later clock starts.** Starting after 2, 3, 4 and 5 s gives 15, 4.8, 28 and 13 s, in no clear
   order. Starting at the release itself gives no stable answer. The exact half-time is therefore
   fragile, and the cause is not known.
2. **Direct estimate, added.** One over the slope of the five-minute move on the move after `t`
   seconds estimates the share done without the model. It gives 48% after 2 s, 65% after 10 s and 90%
   after 1 min.
3. **Noise that fades.** The separate noise levels, one per stretch, are replaced by one curve: variance
   per second `level^2 * (1 + a * exp(-t / tau))`, with `a` and `tau` shared by all days and vague priors
   (medians 5 and 60 s, standard deviation 1.5 on the log scale). It has two parameters instead of four and
   fits as well (log likelihood -1430.8 against -1430.2). The form was chosen after seeing the data.
4. **More prices per day.** The improved model now uses 13 times from 1 s to 1 h instead of 5. The
   half-time becomes 2.9 s (2.0 to 4.3). Before this change it was 2.7 s (1.8 to 4.8).
5. **Later clock starts, again.** With the changes above they give 15, 19, 22 and 22 s, and a start at the
   release gives 17 s. This replaces the unordered values in point 1.
6. **Same placebo test for every model.** Half-time and fit are compared with 200 placebo versions. For the
   planned model, 13 are as slow and 9 fit as well as the real data. After the clock change, none do. So
   the late clock start brings the half-time down, not the noise, as the entry of 2026-12-23 suggested.
7. **Recovery test.** 94 of 100 intervals contain the truth in a market like the real one, and 86 of 100
   across the starting assumptions. The second is below the required 90.

### 2026-12-24: test on unseen releases, fixed before opening their prices

The improved model was built after seeing the data, so it needs new data. The dates are in
`src/pricediscovery/unseen_calendar.csv` and come from the statistics bureau's own archive. None of
their prices had been opened when this entry was published.

1. **Two groups, tested separately.** The 10 CPI and jobs reports from August to December 2026, and 82
   producer price reports (PPI) from 2018 to 2026, also published at 08:30. Of the 111 PPI reports since
   September 2017, 25 are left out because their days already served as ordinary days, and 4 because
   other news in this study came out on the same day.
2. **Nothing is tuned.** The model, its priors, the 13 times, the clock start after 1 s and the trading
   filter stay as they are in the commit that adds this entry (`just unseen`).
3. **Passing.** A group passes if at most 10 of 200 placebo versions fit as well as the real data. A
   placebo version that cannot be fitted counts against the model. If the real data cannot be fitted, the
   group does not pass.
4. **Also reported,** without a pass mark: the half-time with its 95% interval, and the direct estimate.
5. **What to expect.** On random groups of 10 old days, the improved model beat the placebo versions in
   about 72% of cases, so the first group can fail by chance. Bitcoin may also react less to PPI.
6. **One run.** The result is reported whatever it is.

### 2026-12-25: result of the test on unseen releases

Run once, after the rules above were on `main` (commit `c1773a7`). Both groups pass.

1. **New CPI and jobs reports.** 8 of 10 days have enough trading. 7 of 200 placebo versions fit as well.
   The half-time is 1.5 s (1.2 to 2.4), against 1.3 s on placebo data.
2. **PPI.** 58 of 82 days have enough trading. 8 of 200 placebo versions fit as well. The half-time is
   3.5 s (1.7 to 10.6), against 3.3 s on placebo data.
3. **Reading.** Prices keep a direction after unseen releases too. The half-time itself is not confirmed,
   because placebo data give nearly the same value in both groups. The direct estimate is too uncertain to
   help: after 2 s its intervals run from below 0% to above 100%.
4. **Seconds or minutes, added after the result.** With a true half-time of one minute after the clock
   starts, 1 of 100 simulated studies with 8 days and 2 of 100 with 58 days gave an interval that ends
   within 11 s of the release, as both groups do. So the new data also support the plan's claim of a
   half-time under 60 s.
