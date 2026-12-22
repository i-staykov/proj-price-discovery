# How fast does Bitcoin react to economic news?

**Within seconds.** US inflation and jobs reports come out at 08:30 New York time, on dates known in
advance. We followed Bitcoin's price second by second on 135 of those days and compared them with
ordinary days.

![Typical price move after a release, compared with ordinary days](figures/typical_move.png)

- For one second, almost nothing happens.
- Then the price jumps. Half of the reaction is done about 2 seconds after that first move (95%
  interval: under 1 to 4 seconds).
- The price keeps drifting in the same direction for up to a minute. After that, no clear direction
  is left.

**[The project in 12 slides](model-explained.pdf)**

## How it works

1. **Data.** One price per second from Binance, lined up with 212 official release times. Days with
   too little trading are left out by a rule set in advance, which leaves 135.
2. **Model.** The move after `t` seconds is `size × share done(t) + noise`. The share done follows an
   exponential curve, and the noise is a random walk.
3. **Maths.** Every day has its own size, noise level and speed. The first two are integrated out by
   hand, and the speeds are assumed to follow a bell curve across days.
4. **Fit.** The most probable values are found numerically, and the uncertainty is read from the
   curvature around them.

## The first answer was wrong

We published a [plan](PREREGISTRATION.md) before looking at the results. Its model gave a half-time
of 8.4 seconds. To test it, we gave every stretch of every day a random direction, which removes any
real reaction. The model still said 7.5 seconds. It had measured when prices become jumpy, not how
fast they react.

Two changes fixed this: the clock starts after the first second, and each stretch of time gets its own
noise level. None of 200 randomly flipped versions of the data fits this model as well as the real
days do.

## Results

Half-time with its 95% interval. The planned model counts from the release, the improved model from
one second later.

<!-- table -->
| Version | Days | Planned model | Improved model |
| :-- | --: | :-- | :-- |
| Main result | 135 | 8.4 s (6.8 to 10.3) | 1.8 s (<1 to 4.0) |
| Inflation (CPI) only | 66 | 8.9 s (6.3 to 12.5) | 2.5 s (1.0 to 6.2) |
| Jobs reports only | 69 | 8.6 s (6.4 to 11.5) | <1 s (<1 to 2.1) |
| 30 minutes instead of 1 hour | 135 | 8.4 s (6.9 to 10.2) | 1.3 s (<1 to 2.4) |
| 4 hours instead of 1 hour | 135 | 8.7 s (7.0 to 10.7) | 1.8 s (<1 to 4.3) |
| Start price averaged over 10 s | 135 | 9.5 s (6.3 to 14.3) | <1 s (<1 to 1.1) |
| Vaguer starting assumption | 135 | 8.4 s (6.8 to 10.3) | 1.6 s (<1 to 3.7) |
| All days, no trading filter | 212 | 8.3 s (6.5 to 10.5) | <1 s (<1 to 1.6) |
| Fed statements instead | 50 | 16 s (8.2 to 32) | 3.1 s (<1 to 10.7) |
<!-- /table -->

## What to keep in mind

- The improved model was built after seeing the data. New releases would be the real test.
- The exact half-time depends on the version, but it never exceeds a few seconds. In simulations of a
  market like this one, 86 of 100 intervals contained the truth, so they are slightly too narrow.
- We cannot tell whether the quiet first second comes from the publication, the exchange's clock or
  the traders.
- This is one coin on one exchange, and other news can fall into the same hour.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just).

```sh
just setup     # install
just check     # linter and tests
just simulate  # test the model on made-up data, 2 minutes
just results   # rebuild every number and figure, 6 minutes plus a 1.3 GB download
just deck      # rebuild the slides, needs LaTeX
```

The code is in [src/pricediscovery](src/pricediscovery), and the reasons behind the main choices are
in [docs/decisions.md](docs/decisions.md).

By Ivaylo Staykov and Peter Staykov.
