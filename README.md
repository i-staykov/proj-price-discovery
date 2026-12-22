# How fast does Bitcoin react to economic news?

US inflation and jobs reports come out at 08:30 New York time, on dates announced in advance. This
project measures how many seconds Bitcoin's price takes to complete half of its move over the
following hour, using 212 releases from 2017 to 2026.

**Status:** the data pipeline is done and tested, and the
[analysis plan](PREREGISTRATION.md) was published before any results. The analysis has not been run.

<!-- results -->
<!-- /results -->

## Run it

Needs [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just).

```sh
just setup   # install
just check   # linter and tests
just results # rebuild every number and figure from raw prices
```

## Find your way around

- [PREREGISTRATION.md](PREREGISTRATION.md): the plan, and every change made to it since.
- [docs/decisions.md](docs/decisions.md): what is measured and why.
- [src/pricediscovery](src/pricediscovery): release calendar, price download, alignment.

By Ivaylo Staykov and Peter Staykov.
