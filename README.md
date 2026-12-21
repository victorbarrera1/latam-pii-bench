# latam-pii-bench

[![CI](https://github.com/victorbarrera1/latam-pii-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/victorbarrera1/latam-pii-bench/actions/workflows/ci.yml)
![Data: CC0](https://img.shields.io/badge/data-CC0-lightgrey)
![Code: MIT](https://img.shields.io/badge/code-MIT-green)

**How well do PII tools hide Latin American personal data before it reaches an LLM?**
An open benchmark of 3,000 Spanish and Portuguese documents with RUTs, CPFs, CNPJs,
CURPs, CUITs, RUCs, phone numbers and cards, mixed with order numbers, prices and dates
that look like them.

![Overview of results](results/overview.png)

## Results (21 December 2026)

| System | Version | Personal data fully hidden | ...counting typos | Look-alikes wrongly flagged | False alarms per 1,000 docs | Docs per second |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [tachar](https://github.com/victorbarrera1/tachar) | 0.1.0 | **96.7%** | 92.9% | **1.5%** | **17.7** | 9,500 |
| [Presidio Analyzer](https://github.com/microsoft/presidio) | 2.2.366 | 46.6% | 45.0% | 7.1% | 78.7 | 520 |
| python-stdnum scan | 2.2 | 63.0% | 60.9% | 4.1% | 48.0 | 9,300 |
| Naive regexes | – | 86.0% | 86.3% | 48.8% | 1,076.7 | 26,400 |

"Fully hidden" means every character of the value was covered. Masking `12.345.` of
`12.345.678-5` still leaks the rest, so it counts as a miss. Speeds are from one CPU
core of a Linux cloud machine and only show orders of magnitude.

![Recall by kind](results/by-kind.png)

### What we learned

1. **Default tooling misses most LatAm IDs.** With its default recognizers, Presidio
   hides emails, cards and phones well, but almost no RUTs, CURPs, RFCs, CLABEs, CBUs,
   RUCs or Uruguayan cédulas. Its 99% on Colombian NITs comes from the phone recognizer
   matching them, not from knowing what a NIT is.
2. **Check digits alone get you to 63%.** Validating every token with python-stdnum
   is precise for IDs that have a check digit, but it misses phones, IDs that need a
   keyword (Argentinian and Peruvian DNI, Colombian cédula), CLABEs (no stdnum module)
   and many cards written with spaces.
3. **Loose regexes trade one leak for another.** They hide 86% of the data but flag
   almost half of the prices, order numbers and ticket numbers. In a prompt that means
   the model loses the amounts and references it needs to answer.
4. **Typos are an open problem.** A RUT with a mistyped check digit is still someone's
   RUT. Every tool that validates check digits lets these through, tachar included (6%).
   Only the loose regexes catch them, at the cost above.

![Where each tool loses data](results/conditions.png)

### Where tachar falls short

The same run shows four gaps in tachar 0.1.0, all reproducible from
`results/results.json`:

- **Typos:** 6% of mistyped IDs hidden, as above.
- **National phone formats without a label:** `33 5003 1450` (Mexico) or
  `988 420 620` (Peru) are missed unless "cel." or "teléfono" is nearby. Phones overall:
  85%.
- **Bare IDs without a label:** a RUT written as `123456785` or a Uruguayan cédula
  written as `1234567-2` with nothing around it is ignored on purpose, to avoid flagging
  order numbers. This costs a few points on CL_RUT and UY_CI.
- **Keyword reach:** a "DNI" or "cédula" label can carry over to the next number in the
  sentence, so a price or ticket number right after it gets flagged. This causes most of
  its 1.5% wrongly flagged look-alikes.

## Fairness and conflicts of interest

- **The author of this benchmark also wrote tachar.** tachar 0.1.0 was finished and
  tagged before this dataset existed, and it was not changed after seeing these results.
  The dataset is built with python-stdnum's code, not tachar's.
- **Presidio is not built for this.** It is included because it is the default many
  teams reach for, run with all its pattern recognizers and no extra configuration. No
  spaCy NER model is loaded, which only affects names and places, and those are out of
  scope here. Presidio supports custom recognizers, and a team that writes LatAm ones
  would score very differently. Contributions of such a configuration are welcome.
- **Synthetic data has limits.** 23 templates can't capture how people really write.
  See the [dataset card](data/README.md).
- **No LLM-based redactor was run.** Running a local model was not possible on the
  machine that produced these numbers. A runner for an OpenAI-compatible endpoint is the
  first item on the roadmap.

## Reproduce

```bash
git clone https://github.com/victorbarrera1/latam-pii-bench && cd latam-pii-bench
pip install -r requirements.txt
python -m bench.generate --n 3000 --seed 2026     # rebuilds data/latam-pii-v1.jsonl byte for byte
python -m bench.evaluate                          # writes results/results.json
python -m bench.plots                             # redraws the charts
```

Each system is a function from text to spans in [`bench/systems.py`](bench/systems.py).
To add one, write a `make_yourtool()` that returns it and register it in `FACTORIES`.

## Layout

| Path | Contents |
| --- | --- |
| `data/latam-pii-v1.jsonl` | The dataset, with its [card](data/README.md) |
| `bench/generate.py` | Builds the dataset from templates and python-stdnum |
| `bench/systems.py` | Adapters for each system under test |
| `bench/evaluate.py` | Scoring: fully hidden, look-alikes flagged, false alarms |
| `bench/plots.py` | The charts in `results/` |
| `results/results.json` | Every number above, broken down by kind, country, keyword and typo |

## Roadmap

- Runner for LLM-based redaction through any OpenAI-compatible endpoint (Ollama, vLLM).
- A Presidio configuration with community LatAm recognizers.
- A second split written by people instead of templates.
- Ecuador, Bolivia, Paraguay and Venezuela.

## License

Code under [MIT](LICENSE). The dataset is synthetic and released under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
