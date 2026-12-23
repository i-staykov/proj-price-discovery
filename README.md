# How fast does Bitcoin react to economic news?

**Within seconds.** US inflation and jobs reports come out at 08:30 New York time, on dates known in
advance. We followed Bitcoin's price second by second on 135 of those days and compared each with the
last ordinary weekday before it.

![Median price move after a release, compared with ordinary days](figures/typical_move.png)

*Median size of the price move, with 95% intervals. The blue line keeps rising mostly because prices
stay jumpier than usual after a release, in both directions. The model separates that from the
reaction itself.*

- On a typical day, almost nothing happens in the first second. Then the price jumps.
- Half of the reaction is done about 3 seconds after the release (95% interval: 2 to 5 seconds).
- Some days take longer. From 10 seconds to a minute, 65% of them keep moving in the same direction,
  against 52% of ordinary days. After a minute, no clear direction is left.

**[The project in 12 slides](model-explained.pdf)**

## How it works

1. **Data.** One price per second from Binance, lined up with 212 official release times. Days with
   too little trading are left out by a rule set in advance, which leaves 135.
2. **Model.** The move after `t` seconds is `size × share done(t) + noise`. The share done follows an
   exponential curve, and the noise is a random walk.
3. **Maths.** Every day has its own size, noise level and speed. Size and noise level are averaged out
   with an exact formula. The logarithm of the speed is assumed to follow a bell curve across days.
4. **Fit.** The most probable values are found numerically, and the uncertainty is read from how
   sharply the probability peaks there. In textbook terms, this is a hierarchical Bayesian model with
   a Laplace approximation, written in NumPy and SciPy.

## The first answer was wrong

We published a [plan](PREREGISTRATION.md) in August and simplified its model just before the first
run. That model gave a half-time of 8.4 seconds, but it failed our own check: from 1 to 10 seconds,
only 53% of days kept moving in the same direction, about a coin flip.

So we tested the model itself. We cut each hour into five stretches and gave each one a random
direction, which removes any real reaction. The model still said 7.5 seconds. It assumes equally
strong noise all hour, so the extra jumpiness after a release looked like a reaction.

The improved model starts its clock after the quiet first second and gives each stretch its own noise
level. With random directions it gives 1.3 seconds instead of 2.7, and none of 200 randomly flipped
versions of the data fits as well as the real days do.

## Results

Half-time in seconds after the release, with its 95% interval:

<!-- table -->
| Version | Days | Planned model | Improved model |
| :-- | --: | :-- | :-- |
| Main result | 135 | 8.4 (6.8 to 10.4) | 2.7 (1.8 to 4.8) |
| Inflation (CPI) only | 66 | 8.9 (6.3 to 12.5) | 3.5 (2.0 to 7.0) |
| Jobs reports only | 69 | 8.6 (6.4 to 11.7) | 2.0 (1.5 to 3.0) |
| 30 minutes instead of 1 hour | 135 | 8.4 (6.9 to 10.3) | 2.2 (1.7 to 3.3) |
| 4 hours instead of 1 hour | 135 | 8.7 (7.0 to 10.8) | 2.7 (1.7 to 5.1) |
| Start price averaged over 10 s | 135 | 9.4 (6.2 to 14.0) | 1.7 (1.4 to 2.1) |
| Vaguer starting assumption | 135 | 8.4 (6.8 to 10.4) | 2.5 (1.7 to 4.6) |
| All days, no trading filter | 212 | 8.3 (6.4 to 10.8) | – |
| Fed statements instead | 50 | 16 (8.4 to 32) | 4.1 (1.9 to 11.5) |
| Clock starts after 2 s, not 1 s | 135 | – | 15 (6.5 to 41) |
<!-- /table -->

The improved model needs steady trading, so it has no value for all days.

## What to keep in mind

- **The improved model was built after seeing the data.** Its result is exploratory, and new releases
  would be the real test.
- **The start of the clock matters.** Starting after 2 seconds misses the first jump and gives a much
  longer time. The reaction is a fast jump with a slower tail, which one curve describes only roughly.
- **The intervals are too narrow.** In simulations of a market like this one, 86 of 100 contained the
  truth instead of 95, and all 14 misses were too fast.
- **The quiet second is unexplained.** It could come from the publication, the exchange's clock or the
  traders. S&P 500 futures react
  [within five milliseconds](https://ideas.repec.org/a/oup/rfinst/v31y2018i12p4650-4687..html).
- **This is one coin on one exchange.** Other news can fall into the same hour. About half of the
  ordinary days are Thursdays, when weekly US jobless claims also come out at 08:30.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just).

```sh
just setup     # install
just check     # linter and tests
just simulate  # test the model on made-up data, a few minutes
just results   # rebuild every number and figure, a few minutes plus a 1.3 GB download
just deck      # rebuild the slides, needs LaTeX
```

The code is in [src/pricediscovery](src/pricediscovery), and the reasons behind the main choices are
in [docs/decisions.md](docs/decisions.md).

By Ivaylo Staykov and Peter Staykov.
