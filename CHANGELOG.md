# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Dataset versions change only when the data changes; results can be re-run on any version.

## [Unreleased]

## [1.0.1] - 2026-12-21

### Fixed
- Tests now find the `bench` package without installing it.
- Git keeps the dataset byte for byte on Windows, so its checksum matches the card.

## [1.0.0] - 2026-12-21

### Added
- Dataset `latam-pii-v1`: 3,000 synthetic documents in Spanish and Portuguese with
  4,805 personal-data spans and 3,476 look-alikes, generated with python-stdnum.
- Adapters for tachar, Presidio Analyzer, a python-stdnum scanner and naive regexes.
- Scoring for fully hidden values, typos, keyword presence, look-alikes and speed.
- Results for 21 December 2026 and three charts.

[Unreleased]: https://github.com/victorbarrera1/latam-pii-bench/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/victorbarrera1/latam-pii-bench/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/victorbarrera1/latam-pii-bench/releases/tag/v1.0.0
