# Contributing

## Adding a system

1. Write `make_<name>()` in `bench/systems.py`. It returns a function that takes
   `(text, lang)` and returns a list of `(start, end, label)` spans.
2. Register it in `FACTORIES` and add its package to `requirements.txt` with a pinned version.
3. Run `python -m bench.evaluate` and `python -m bench.plots`, and include the new
   `results/` files in the pull request.
4. Describe how the system was configured. Results for a tuned configuration are welcome
   as long as the tuning is described.

## Changing the dataset

The published dataset never changes in place. A change makes a new version
(`latam-pii-v2`), with its own card and checksum, so earlier results stay comparable.
Please open an issue before writing a large change.

## Real-world samples

Never contribute real personal data. If you have a real document where a tool fails,
replace every identifier with a synthetic one of the same format before sharing it.

## Branches and commits

Branch from `develop` as `feature/<topic>` and open the pull request against `develop`.
Commits are small and follow `type(scope): description`.
