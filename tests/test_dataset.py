import hashlib
import json
from pathlib import Path

import pytest
from stdnum.ar import cbu, cuit
from stdnum.br import cnpj, cpf
from stdnum.cl import rut
from stdnum.co import nit
from stdnum.mx import curp, rfc
from stdnum.pe import ruc

from bench.generate import generate

DATA = Path(__file__).parent.parent / "data" / "latam-pii-v1.jsonl"
CHECKS = {
    "CL_RUT": rut.is_valid,
    "BR_CPF": cpf.is_valid,
    "BR_CNPJ": cnpj.is_valid,
    "MX_CURP": curp.is_valid,
    "MX_RFC": lambda v: rfc.is_valid(v, validate_check_digits=True),
    "AR_CUIT": cuit.is_valid,
    "AR_CBU": cbu.is_valid,
    "CO_NIT": nit.is_valid,
    "PE_RUC": ruc.is_valid,
}


@pytest.fixture(scope="module")
def docs():
    return [json.loads(line) for line in DATA.open(encoding="utf-8")]


def test_published_file_matches_the_generator(docs):
    regenerated = [d.__dict__ for d in generate(len(docs), 2026)]
    assert regenerated == docs


def test_spans_point_at_their_text(docs):
    for d in docs:
        for s in d["spans"] + d["negatives"]:
            assert d["text"][s["start"] : s["end"]] == s["text"], (d["id"], s)


def test_valid_spans_pass_stdnum_and_typos_fail(docs):
    for d in docs:
        for s in d["spans"]:
            check = CHECKS.get(s["kind"])
            if check is None:
                continue
            assert check(s["text"]) is (s["variant"] == "valid"), (d["id"], s)


def test_negatives_never_overlap_personal_data(docs):
    for d in docs:
        for n in d["negatives"]:
            for s in d["spans"]:
                assert n["end"] <= s["start"] or s["end"] <= n["start"]


def test_generator_is_deterministic():
    a = [d.text for d in generate(50, 1)]
    b = [d.text for d in generate(50, 1)]
    c = [d.text for d in generate(50, 2)]
    assert a == b != c


def test_dataset_checksum_is_documented(docs):
    digest = hashlib.sha256(DATA.read_bytes()).hexdigest()
    card = (DATA.parent / "README.md").read_text(encoding="utf-8")
    assert digest in card
