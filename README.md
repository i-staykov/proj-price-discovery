# How fast does Bitcoin react to US economic news?

**Within seconds, not minutes.** We followed Bitcoin's price second by second after 135 US inflation and
jobs reports. Our best estimate is that half of the reaction is done about 3 seconds after the release
(95% interval: 2 to 4 seconds).

![Typical price move after a report, compared with ordinary days](figures/typical_move.png)

*Median size of the price move, up or down, with 95% intervals.*

**[Slides with the full story and the maths](model-explained.pdf)**

## Method

We split every price move into a reaction and random noise. The reaction follows an exponential curve, and
the noise is a random walk that is strongest right after the report. A hierarchical Bayesian model combines
all days into one typical speed.

To test the model, we give the price moves random directions, 200 times. These placebos contain no
reaction, so a good model should fit them worse than the real data.

## Results

The model from our [published plan](PREREGISTRATION.md) gave almost the same half-time on placebos, so we
improved it. Each row adds one change:

<!-- steps -->
| Model | Half-time | Placebo half-time | Placebos that fit as well |
| :-- | --: | --: | --: |
| First model | 8.4 s | 7.5 s | 9 of 200 |
| + clock starts after 1 s | 3.1 s | 2.1 s | 0 of 200 |
| + noise fades over time | 3.3 s | 1.7 s | 0 of 200 |
| + 13 prices per day, not 5 | 2.9 s | 1.2 s | 0 of 200 |
<!-- /steps -->

We then ran the final model once on unseen reports, with the rules published first:

<!-- unseen -->
| Data | Days | Half-time (s) | Placebo half-time (s) | Placebos that fit as well |
| :-- | --: | :-- | --: | --: |
| Data used to build the model | 135 | 2.9 (2.0 to 4.3) | 1.2 | 0 of 200 |
| New CPI and jobs reports | 8 | 1.5 (1.2 to 2.4) | 1.3 | 7 of 200 |
| Producer price reports (PPI) | 58 | 3.5 (1.7 to 10.6) | 3.3 | 8 of 200 |
<!-- /unseen -->

- The reaction also shows up in unseen data.
- It takes seconds, not minutes.
- The exact half-time stays open.

## Limitations

- The check in our plan failed, and we built the improved model after seeing the data.
- The price barely moves in the first second, so we start the clock after it. Other starts give 15 to 22
  seconds, because one curve cannot describe a jump and a slow tail.
- We studied one coin on one exchange, and other news can fall into the same hour.

<details>
<summary>Half-time in seconds for every version we tried</summary>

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
just setup    # install
just check    # linter and tests
just results  # rebuild every number and figure: about 20 minutes and a 1.3 GB download
```

The main choices are explained in [docs/decisions.md](docs/decisions.md).

By Ivaylo Staykov and Peter Staykov.
