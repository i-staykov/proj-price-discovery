# How fast does Bitcoin react to US economic news?

**Within seconds.** US inflation and jobs reports come out at 08:30 New York time, on dates known in
advance. We followed Bitcoin's price second by second on 135 of those days, from 2018 to 2026. On a
typical day, half of the reaction is done about 3 seconds after the release (95% interval: 2 to 4
seconds).

![Typical price move after a release, compared with ordinary days](figures/typical_move.png)

*Median size of the price move, up or down, with 95% intervals. Prices barely move in the first second,
then they jump.*

**[Read the slides](model-explained.pdf)** for the full story, including the maths.

## How it works

1. **Data.** One price per second from Binance around 212 official release times. A rule set in advance
   drops days with too little trading, which leaves 135.
2. **Model.** Price move = size × share of the reaction done + noise. The share follows an exponential
   curve, and the noise is a random walk that is strongest right after the release. Each day has its own
   size, speed and noise level.
3. **Estimation.** Size and noise level are averaged out with an exact formula. The speeds follow a bell
   curve across days, and its centre is the typical day. In textbook terms: a hierarchical Bayesian
   model with a Laplace approximation, written in NumPy and SciPy.
4. **Placebo test.** We give the price moves of every day random directions. That removes any reaction, so
   a good model should notice the difference.

## The first answer was wrong

We published a [plan](PREREGISTRATION.md) before looking at the results. Its model gave a half-time of
8.4 seconds, but it still said 7.5 seconds on placebo data. It also failed the check in the plan: from 1
to 10 seconds, only 53% of days kept moving in the same direction, about a coin flip.

The reason is the quiet first second. The model's curve rises fastest at the start, so only a slow speed
can match a price that does not move yet. We improved the model one change at a time:

<!-- steps -->
| Model | Half-time, real data | Half-time, placebo | Placebos that fit as well |
| :-- | --: | --: | --: |
| First model | 8.4 s | 7.5 s | 9 of 200 |
| + clock starts after 1 s | 3.1 s | 2.1 s | 0 of 200 |
| + noise fades over time | 3.3 s | 1.7 s | 0 of 200 |
| + 13 prices per day, not 5 | 2.9 s | 1.2 s | 0 of 200 |
<!-- /steps -->

*Each row keeps the changes above it. The last row is our main result.*

## Test on new data

The improved model was built after seeing the data, so we tested it on releases we had never opened. The
rules were [public](PREREGISTRATION.md) first: change nothing, run once, and pass if at most 10 of 200
placebos fit as well as the real data.

<!-- unseen -->
| Data | Days | Half-time in seconds | Half-time, placebo (median) | Placebos that fit as well |
| :-- | --: | :-- | --: | --: |
| Data used to build the model | 135 | 2.9 (2.0 to 4.3) | 1.2 | 0 of 200 |
| New CPI and jobs reports | 8 | 1.5 (1.2 to 2.4) | 1.3 | 7 of 200 |
| Producer price reports (PPI) | 58 | 3.5 (1.7 to 10.6) | 3.3 | 8 of 200 |
<!-- /unseen -->

**Both groups pass, but not by much.** Prices keep a direction after new releases too.

**The reaction takes seconds, not minutes.** With a true half-time of one minute, at most 2 of 100 simulated
studies gave intervals this short. The exact number stays open: a placebo keeps the size of every move, so
its half-time is similar.

## What to keep in mind

- **The start of the clock matters.** Later starts skip the first jump and measure only the slow tail,
  which gives 15 to 22 seconds. Starting at the release gives 17. One curve is too simple for a jump and
  a tail. A direct estimate without the model shows the same shape: 48% of the reaction after 2 seconds
  and 77% after 30.
- **The intervals are only roughly right.** In simulations of a market like this one, 94 of 100 contained
  the truth, close to the ideal 95. Across very different markets it was 86.
- **The quiet second is not explained for certain.** S&P 500 futures react
  [within five milliseconds](https://ideas.repec.org/a/oup/rfinst/v31y2018i12p4650-4687..html), so
  traders can be faster. Perhaps the news itself arrives late: since March 2020, journalists may no
  longer use [electronic devices](https://www.bls.gov/bls/changes-to-dol-media-lockup-effective-march-1-2020.htm)
  in the room where they see the reports early.
- **Other news can interfere.** It can fall into the same hour. Some of the ordinary days had smaller
  releases at 08:30 too, such as producer prices.

<details>
<summary>Half-time for every version we tried</summary>

Seconds after the release, with 95% intervals:

<!-- table -->
| Version | Days | Planned model | Improved model |
| :-- | --: | :-- | :-- |
| Main result | 135 | 8.4 (6.8 to 10.4) | 2.9 (2.0 to 4.3) |
| Inflation (CPI) only | 66 | 8.9 (6.3 to 12.5) | 3.7 (2.2 to 6.7) |
| Jobs reports only | 69 | 8.6 (6.4 to 11.7) | 2.1 (1.6 to 3.4) |
| 30 minutes instead of 1 hour | 135 | 8.4 (6.9 to 10.3) | 2.8 (2.0 to 4.3) |
| 4 hours instead of 1 hour | 135 | 8.7 (7.0 to 10.8) | 2.9 (2.0 to 4.4) |
| Start price averaged over 10 s | 135 | 9.4 (6.2 to 14.0) | 1.9 (1.5 to 2.7) |
| Wider prior on the speed | 135 | 8.4 (6.8 to 10.4) | 2.8 (2.0 to 4.2) |
| All days, no trading filter | 212 | 8.3 (6.4 to 10.8) | 5.4 (3.0 to 10.5) |
| Fed rate decisions instead | 50 | 16 (8.4 to 32) | 8.8 (2.7 to 37) |
| Equal noise all hour | 135 | – | 2.7 (2.1 to 3.7) |
| 5 prices per day, not 13 | 135 | – | 3.3 (2.2 to 5.6) |
| Clock starts after 0 s, not 1 s | 135 | – | 17 (7.2 to 39) |
| Clock starts after 2 s, not 1 s | 135 | – | 15 (7.4 to 34) |
| Clock starts after 3 s, not 1 s | 135 | – | 19 (10.9 to 34) |
| Clock starts after 4 s, not 1 s | 135 | – | 22 (11.7 to 45) |
| Clock starts after 5 s, not 1 s | 135 | – | 22 (11.7 to 48) |
<!-- /table -->

</details>

## Run it

Needs [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just).

```sh
just setup     # install
just check     # linter and tests
just results   # rebuild every number and figure: about 20 minutes and a 1.3 GB download
just simulate  # test the model on made-up data
just deck      # rebuild the slides, needs LaTeX
```

The code is in [src/pricediscovery](src/pricediscovery). The reasons behind the main choices are in
[docs/decisions.md](docs/decisions.md).

By Ivaylo Staykov and Peter Staykov.
