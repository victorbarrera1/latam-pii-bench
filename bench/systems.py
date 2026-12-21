"""Adapters: each system takes a text and returns predicted spans.

A prediction is ``(start, end, label)``. Labels are only used for reporting; the
headline metrics ask whether the personal data was hidden, whatever it was called.
"""

from __future__ import annotations

import re
from collections.abc import Callable

Span = tuple[int, int, str]
System = Callable[[str, str], list[Span]]  # (text, lang) -> spans

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


# ------------------------------------------------------------------ tachar


def make_tachar() -> System:
    import tachar

    def run(text: str, lang: str) -> list[Span]:
        return [(f.start, f.end, f.kind) for f in tachar.detect(text)]

    run.version = tachar.__version__  # type: ignore[attr-defined]
    return run


# ---------------------------------------------------------------- presidio

PRESIDIO_IGNORE = {"DATE_TIME", "URL", "NRP", "LOCATION"}


def make_presidio(model_dir: str | None = None) -> System:
    """Presidio Analyzer with its default recognizers.

    No spaCy NER model is loaded (a blank Spanish pipeline instead), so names are
    out of scope here, as they are for the whole benchmark. Every pattern recognizer
    Presidio ships is active.
    """
    import spacy
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider

    if model_dir is None:
        import tempfile

        model_dir = tempfile.mkdtemp(prefix="blank-es-")
        spacy.blank("es").to_disk(model_dir)
    conf = {
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "es", "model_name": model_dir}],
    }
    engine = NlpEngineProvider(nlp_configuration=conf).create_engine()
    analyzer = AnalyzerEngine(nlp_engine=engine, supported_languages=["es"])

    def run(text: str, lang: str) -> list[Span]:
        res = analyzer.analyze(text=text, language="es")
        return [(r.start, r.end, r.entity_type) for r in res if r.entity_type not in PRESIDIO_IGNORE]

    from importlib.metadata import version

    run.version = version("presidio-analyzer")  # type: ignore[attr-defined]
    return run


# ---------------------------------------------------- python-stdnum scanner


def make_stdnum() -> System:
    """Validate every token-like run with python-stdnum's LatAm validators.

    What you'd write in an afternoon: no keywords, no formats, just check digits.
    """
    from stdnum import luhn
    from stdnum.ar import cbu, cuit
    from stdnum.br import cnpj, cpf
    from stdnum.cl import rut
    from stdnum.co import nit
    from stdnum.mx import curp, rfc
    from stdnum.pe import ruc

    checks = [
        ("CL_RUT", rut.is_valid),
        ("BR_CPF", cpf.is_valid),
        ("BR_CNPJ", cnpj.is_valid),
        ("MX_CURP", curp.is_valid),
        ("MX_RFC", rfc.is_valid),
        ("AR_CUIT", cuit.is_valid),
        ("AR_CBU", cbu.is_valid),
        ("CO_NIT", nit.is_valid),
        ("PE_RUC", ruc.is_valid),
    ]
    token = re.compile(r"(?<![\w.\-/])[0-9A-Za-z][0-9A-Za-z.\-/]{6,24}[0-9A-Za-z](?![\w\-/])")

    def run(text: str, lang: str) -> list[Span]:
        out: list[Span] = [(m.start(), m.end(), "EMAIL") for m in EMAIL_RE.finditer(text)]
        for m in token.finditer(text):
            value = m.group(0)
            if "@" in text[m.start() - 1 : m.end() + 1]:
                continue
            compact = re.sub(r"[.\-/]", "", value)
            if compact.isdigit() and 13 <= len(compact) <= 19 and luhn.is_valid(compact):
                out.append((m.start(), m.end(), "CARD"))
                continue
            for kind, ok in checks:
                if ok(value):
                    out.append((m.start(), m.end(), kind))
                    break
        return out

    import stdnum

    run.version = stdnum.__version__  # type: ignore[attr-defined]
    return run


# ------------------------------------------------------------ naive regexes

NAIVE = [
    ("CL_RUT", r"\b\d{1,2}\.?\d{3}\.?\d{3}-?[\dkK]\b"),
    ("BR_CPF", r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),
    ("BR_CNPJ", r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"),
    ("MX_CURP", r"\b[A-Z]{4}\d{6}[HM][A-Z]{5}[0-9A-Z]\d\b"),
    ("MX_RFC", r"\b[A-ZÑ&]{3,4}-?\d{6}-?[A-Z\d]{3}\b"),
    ("MX_CLABE", r"\b\d{18}\b"),
    ("AR_CUIT", r"\b\d{2}-?\d{8}-?\d\b"),
    ("AR_CBU", r"\b\d{22}\b"),
    ("DNI", r"\b\d{1,2}\.?\d{3}\.?\d{3}\b"),
    ("CARD", r"\b(?:\d[ -]?){13,19}\b"),
    ("PHONE", r"\+?\(?\d{1,3}\)?[\s-]?\d{2,4}[\s-]?\d{3,4}[\s-]?\d{3,4}"),
]


def make_regex() -> System:
    """Copy-paste regexes of the kind found in tutorials and Stack Overflow answers."""
    compiled = [(k, re.compile(p)) for k, p in NAIVE]

    def run(text: str, lang: str) -> list[Span]:
        out: list[Span] = [(m.start(), m.end(), "EMAIL") for m in EMAIL_RE.finditer(text)]
        for kind, rx in compiled:
            out.extend((m.start(), m.end(), kind) for m in rx.finditer(text))
        return out

    run.version = "1"  # type: ignore[attr-defined]
    return run


FACTORIES: dict[str, Callable[[], System]] = {
    "tachar": make_tachar,
    "presidio": make_presidio,
    "stdnum-scan": make_stdnum,
    "naive-regex": make_regex,
}
