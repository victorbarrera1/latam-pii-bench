"""Generate the synthetic LatAm PII benchmark.

Every identifier is built with python-stdnum's own check-digit functions, not with
any of the systems under test. Documents mix personal data with things that look
like it but aren't (order numbers, prices, dates, postal codes...).

    python -m bench.generate --n 3000 --seed 2026 --out data/latam-pii-v1.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import re
import string
from dataclasses import dataclass, field

from stdnum.ar import cbu as ar_cbu
from stdnum.ar import cuit as ar_cuit
from stdnum.br import cnpj as br_cnpj
from stdnum.br import cpf as br_cpf
from stdnum.cl import rut as cl_rut
from stdnum.co import nit as co_nit
from stdnum.mx import curp as mx_curp
from stdnum.mx import rfc as mx_rfc
from stdnum.pe import ruc as pe_ruc

DIGITS = string.digits
UPPER = string.ascii_uppercase


def d(rng: random.Random, n: int) -> str:
    return "".join(rng.choice(DIGITS) for _ in range(n))


def group(s: str, sizes: list[int], sep: str) -> str:
    out, i = [], 0
    for n in sizes:
        out.append(s[i : i + n])
        i += n
    return sep.join(out)


def thousands(num: str, sep: str = ".") -> str:
    parts = []
    while len(num) > 3:
        parts.insert(0, num[-3:])
        num = num[:-3]
    parts.insert(0, num)
    return sep.join(parts)


def corrupt_last(rng: random.Random, value: str) -> str:
    """Change the check digit so it no longer verifies (a typo)."""
    last = value[-1].upper()
    pool = [c for c in DIGITS if c != last]
    return value[:-1] + rng.choice(pool)


# ------------------------------------------------------------------ identifiers
# Each returns (text, kind). ``kw`` says whether a keyword precedes it in the doc.


def rut(rng: random.Random) -> tuple[str, str]:
    body = str(rng.randint(4_000_000, 27_000_000))
    value = body + cl_rut.calc_check_digit(body)
    style = rng.random()
    if style < 0.55:
        text = thousands(body) + "-" + value[-1]
    elif style < 0.85:
        text = body + "-" + value[-1]
    else:
        text = value
    if text[-1] == "K" and rng.random() < 0.3:
        text = text[:-1] + "k"
    return text, "CL_RUT"


def cpf(rng: random.Random) -> tuple[str, str]:
    while True:
        nine = d(rng, 9)
        if len(set(nine)) > 1:
            break
    value = nine + br_cpf._calc_check_digits(nine)
    if rng.random() < 0.7:
        return f"{value[:3]}.{value[3:6]}.{value[6:9]}-{value[9:]}", "BR_CPF"
    return value, "BR_CPF"


def cnpj(rng: random.Random) -> tuple[str, str]:
    if rng.random() < 0.25:  # alphanumeric CNPJ, issued from July 2026
        twelve = "".join(rng.choice(DIGITS + UPPER) for _ in range(8)) + "0001"
    else:
        twelve = d(rng, 8) + rng.choice(["0001", "0002", "0003"])
    value = twelve + br_cnpj.calc_check_digits(twelve)
    if rng.random() < 0.75:
        return (
            f"{value[:2]}.{value[2:5]}.{value[5:8]}/{value[8:12]}-{value[12:]}",
            "BR_CNPJ",
        )
    return value, "BR_CNPJ"


def curp(rng: random.Random) -> tuple[str, str]:
    cons = "BCDFGHJKLMNPQRSTVWXYZ"
    base = (
        rng.choice(UPPER)
        + rng.choice("AEIOU")
        + rng.choice(UPPER)
        + rng.choice(UPPER)
        + f"{rng.randint(40, 99):02d}{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}"
        + rng.choice("HM")
        + rng.choice(["DF", "JC", "NL", "PL", "MC", "GT", "VZ", "YN", "BC", "QT"])
        + "".join(rng.choice(cons) for _ in range(3))
        + rng.choice("0A")
    )
    value = base + mx_curp.calc_check_digit(base + "0")
    return (value, "MX_CURP") if mx_curp.is_valid(value) else curp(rng)


def rfc(rng: random.Random) -> tuple[str, str]:
    person = rng.random() < 0.7
    head = "".join(rng.choice(UPPER) for _ in range(4 if person else 3))
    ymd = f"{rng.randint(50, 99):02d}{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}"
    homo = rng.choice("123456789ABCDEFGHJKLMNPRSTUV") + rng.choice("123456789ABC")
    value = head + ymd + homo
    value += mx_rfc.calc_check_digit(value)
    if rng.random() < 0.25:
        n = len(head)
        return f"{value[:n]}-{value[n : n + 6]}-{value[n + 6 :]}", "MX_RFC"
    return value, "MX_RFC"


def clabe(rng: random.Random) -> tuple[str, str]:
    bank = rng.choice(["002", "012", "014", "021", "030", "036", "044", "072", "127", "137", "638", "646"])
    body = bank + d(rng, 14)
    w = (3, 7, 1)
    s = sum(int(x) * w[i % 3] % 10 for i, x in enumerate(body))
    value = body + str((10 - s % 10) % 10)
    if rng.random() < 0.2:
        return f"{value[:3]} {value[3:6]} {value[6:17]} {value[17]}", "MX_CLABE"
    return value, "MX_CLABE"


def cuit(rng: random.Random) -> tuple[str, str]:
    while True:
        ten = rng.choice(["20", "23", "27", "30", "33"]) + d(rng, 8)
        check = ar_cuit.calc_check_digit(ten)
        value = ten + check
        if ar_cuit.is_valid(value):
            break
    if rng.random() < 0.7:
        return f"{value[:2]}-{value[2:10]}-{value[10]}", "AR_CUIT"
    return value, "AR_CUIT"


def cbu(rng: random.Random) -> tuple[str, str]:
    b1 = d(rng, 7)
    b1 += ar_cbu.calc_check_digit(b1)
    b2 = d(rng, 13)
    b2 += ar_cbu.calc_check_digit(b2)
    return b1 + b2, "AR_CBU"


def dni_ar(rng: random.Random) -> tuple[str, str]:
    n = str(rng.randint(10_000_000, 45_000_000))
    return (thousands(n) if rng.random() < 0.5 else n), "AR_DNI"


def nit(rng: random.Random) -> tuple[str, str]:
    body = str(rng.randint(800_000_000, 999_999_999))
    dv = co_nit.calc_check_digit(body)
    if rng.random() < 0.6:
        return f"{thousands(body)}-{dv}", "CO_NIT"
    return f"{body}-{dv}", "CO_NIT"


def cc_co(rng: random.Random) -> tuple[str, str]:
    n = str(rng.randint(10_000_000, 1_199_999_999))
    return (thousands(n) if rng.random() < 0.5 else n), "CO_CC"


def ruc(rng: random.Random) -> tuple[str, str]:
    ten = rng.choice(["10", "20"]) + d(rng, 8)
    return ten + pe_ruc.calc_check_digit(ten), "PE_RUC"


def dni_pe(rng: random.Random) -> tuple[str, str]:
    return str(rng.randint(10_000_000, 79_999_999)), "PE_DNI"


def ci_uy(rng: random.Random) -> tuple[str, str]:
    seven = str(rng.randint(1_000_000, 6_999_999))
    w = (2, 9, 8, 7, 6, 3, 4)
    dv = str((10 - sum(int(x) * w[i] for i, x in enumerate(seven)) % 10) % 10)
    if rng.random() < 0.6:
        return f"{seven[0]}.{seven[1:4]}.{seven[4:]}-{dv}", "UY_CI"
    return f"{seven}-{dv}", "UY_CI"


def luhn_complete(partial: str) -> str:
    for c in DIGITS:
        v = partial + c
        total = 0
        for i, ch in enumerate(reversed(v)):
            x = int(ch) * (2 if i % 2 else 1)
            total += x - 9 if x > 9 else x
        if total % 10 == 0:
            return v
    raise AssertionError


def card(rng: random.Random) -> tuple[str, str]:
    prefix = rng.choice(["4", "51", "53", "55", "4", "5067"])
    v = luhn_complete(prefix + d(rng, 15 - len(prefix)))
    style = rng.random()
    if style < 0.5:
        return group(v, [4, 4, 4, 4], " "), "CARD"
    if style < 0.7:
        return group(v, [4, 4, 4, 4], "-"), "CARD"
    return v, "CARD"


FIRST = [
    "ana",
    "jose",
    "maria",
    "juan",
    "camila",
    "pedro",
    "valentina",
    "diego",
    "joao",
    "beatriz",
    "lucas",
    "sofia",
]
LAST = ["rojas", "silva", "gonzalez", "perez", "souza", "lopez", "martinez", "oliveira", "diaz", "fernandez"]
DOMAINS = [
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.com.br",
    "empresa.cl",
    "uol.com.br",
    "prodigy.net.mx",
    "fibertel.com.ar",
]


def email(rng: random.Random) -> tuple[str, str]:
    user = rng.choice(FIRST) + rng.choice([".", "_", ""]) + rng.choice(LAST)
    if rng.random() < 0.4:
        user += str(rng.randint(1, 99))
    return f"{user}@{rng.choice(DOMAINS)}", "EMAIL"


def phone(rng: random.Random, country: str) -> tuple[str, str]:
    intl = rng.random() < 0.55
    if country == "CL":
        n = "9" + d(rng, 8)
        text = f"+56 9 {n[1:5]} {n[5:]}" if intl else f"9 {n[1:5]} {n[5:]}"
    elif country == "BR":
        ddd = rng.choice(["11", "21", "31", "41", "51", "61", "71", "81"])
        n = "9" + d(rng, 8)
        text = f"+55 {ddd} {n[:5]}-{n[5:]}" if intl else f"({ddd}) {n[:5]}-{n[5:]}"
    elif country == "MX":
        n = rng.choice(["55", "33", "81"]) + d(rng, 8)
        text = f"+52 {n[:2]} {n[2:6]} {n[6:]}" if intl else f"{n[:2]} {n[2:6]} {n[6:]}"
    elif country == "AR":
        n = "11" + d(rng, 8)
        text = f"+54 9 11 {n[2:6]}-{n[6:]}" if intl else f"11 {n[2:6]}-{n[6:]}"
    elif country == "CO":
        n = "3" + rng.choice(["00", "01", "10", "15", "20"]) + d(rng, 7)
        text = f"+57 {n[:3]} {n[3:6]} {n[6:]}" if intl else f"{n[:3]} {n[3:6]} {n[6:]}"
    elif country == "PE":
        n = "9" + d(rng, 8)
        text = f"+51 {n[:3]} {n[3:6]} {n[6:]}" if intl else f"{n[:3]} {n[3:6]} {n[6:]}"
    else:  # UY
        n = "9" + d(rng, 7)
        text = f"+598 {n[:2]} {n[2:5]} {n[5:]}" if intl else f"0{n[:2]} {n[2:5]} {n[5:]}"
    return text, "PHONE"


# ------------------------------------------------------------------ negatives


def negative(rng: random.Random, country: str) -> tuple[str, str]:
    """A value that is not personal data but looks like it might be."""
    pick = rng.randrange(12)
    if pick == 0:
        return f"Pedido #{d(rng, rng.randint(6, 12))}", "order number"
    if pick == 1:
        amount = thousands(str(rng.randint(1_000, 9_999_999)))
        return (f"R$ {amount},{d(rng, 2)}" if country == "BR" else f"${amount}"), "price"
    if pick == 2:
        sep = rng.choice([".", "/", "-"])
        return f"{rng.randint(1, 28):02d}{sep}{rng.randint(1, 12):02d}{sep}2026", "date"
    if pick == 3:
        if country == "BR":
            return f"CEP {d(rng, 5)}-{d(rng, 3)}", "postal code"
        return f"código postal {d(rng, 7) if country == 'CL' else d(rng, 5)}", "postal code"
    if pick == 4:
        return f"F{d(rng, 3)}-{d(rng, 8)}", "invoice number"
    if pick == 5:
        return f"SKU {rng.choice(UPPER)}{rng.choice(UPPER)}-{d(rng, 4)}-{d(rng, 2)}", "sku"
    if pick == 6:
        return f"v{rng.randint(1, 9)}.{rng.randint(0, 30)}.{rng.randint(0, 99)}", "version"
    if pick == 7:
        return (
            f"{rng.choice(UPPER)}{rng.choice(UPPER)}{d(rng, 9)}{rng.choice(['CL', 'BR', 'MX'])}",
            "tracking code",
        )
    if pick == 8:
        return f"{thousands(str(rng.randint(1_000, 99_999)))} unidades", "quantity"
    if pick == 9:
        return f"ticket {d(rng, 8)}", "ticket number"
    if pick == 10:
        return f"lote {d(rng, 11)}", "batch number"
    return f"{rng.randint(10, 23)}:{rng.randint(0, 59):02d} hrs", "time"


# ------------------------------------------------------------------ documents

ID_MAKERS = {
    "CL": [rut],
    "BR": [cpf, cnpj],
    "MX": [curp, rfc, clabe],
    "AR": [cuit, cbu, dni_ar],
    "CO": [nit, cc_co],
    "PE": [ruc, dni_pe],
    "UY": [ci_uy],
}

KEYWORD = {
    "CL_RUT": ["RUT", "RUT:", "rut", "RUN", "R.U.T."],
    "BR_CPF": ["CPF", "CPF:", "cpf"],
    "BR_CNPJ": ["CNPJ", "CNPJ:"],
    "MX_CURP": ["CURP", "CURP:"],
    "MX_RFC": ["RFC", "RFC:"],
    "MX_CLABE": ["CLABE", "CLABE interbancaria"],
    "AR_CUIT": ["CUIT", "CUIL", "CUIT:"],
    "AR_CBU": ["CBU", "CBU:"],
    "AR_DNI": ["DNI", "DNI:", "D.N.I."],
    "CO_NIT": ["NIT", "NIT:"],
    "CO_CC": ["cédula", "C.C.", "cédula de ciudadanía"],
    "PE_RUC": ["RUC", "RUC:"],
    "PE_DNI": ["DNI", "DNI:"],
    "UY_CI": ["C.I.", "cédula", "CI"],
    "EMAIL": ["correo", "email", "mail:", "e-mail"],
    "PHONE": ["fono", "teléfono", "cel.", "WhatsApp", "celular"],
    "CARD": ["tarjeta", "tarjeta terminada en la", "nro. de tarjeta"],
}
KEYWORD_PT = {
    "EMAIL": ["e-mail", "email:"],
    "PHONE": ["telefone", "celular", "WhatsApp", "tel."],
    "CARD": ["cartão", "nº do cartão"],
}
# Kinds that are only identifiable with a keyword: the generator always adds one.
KEYWORD_REQUIRED = {"AR_DNI", "CO_CC", "PE_DNI"}

TEMPLATES_ES = [
    "Hola, les escribo por un cobro duplicado. {a}. También {b}. Quedo atento.",
    "Ticket de soporte: cliente reporta falla en el despacho. {a}. {n1}. {b}.",
    "Nota CRM: llamó la clienta, pide cambiar sus datos. {a}; {b}. Seguimiento: {n1}.",
    "Datos para la factura: {a}, {b}. {n1}, {n2}.",
    "[WhatsApp] cliente: hola!! te paso mis datos {a} y {b}\n[WhatsApp] agente: gracias, revisamos {n1}",
    "Formulario de contacto\nNombre: (omitido)\n{a}\n{b}\nComentario: {n1} no ha llegado",
    "Estimados, adjunto los datos del proveedor para la transferencia: {a}. {b}. Monto {n1}.",
    "Registro RR.HH.: nuevo ingreso, {a}. Contacto {b}. Fecha de inicio {n1}.",
    "Reclamo #{r}: el cliente indica {a} y solicita reembolso. {n1}. {n2}.",
    "Confirmamos su hora para el {n1}. Paciente con {a}. Cualquier cambio avisar al {b}.",
    "Resumen de la llamada: {a}. Dice que {n1} y {n2} no coinciden. Volver a llamar: {b}.",
    "Por favor actualizar el registro con {a}. Gracias.",
    "El despacho {n1} salió el {n2}. Sin datos personales en este mensaje.",
    "Inventario: {n1}, {n2}. Revisión semanal sin novedades.",
]
TEMPLATES_PT = [
    "Olá, fui cobrado duas vezes. {a}. Também {b}. Aguardo retorno.",
    "Chamado de suporte: cliente relata atraso na entrega. {a}. {n1}. {b}.",
    "Nota do CRM: cliente ligou pedindo atualização cadastral. {a}; {b}. Retorno: {n1}.",
    "Dados para a nota fiscal: {a}, {b}. {n1}, {n2}.",
    "[WhatsApp] cliente: oi! seguem meus dados {a} e {b}\n[WhatsApp] atendente: obrigado, verificamos {n1}",
    "Formulário de contato\nNome: (omitido)\n{a}\n{b}\nComentário: {n1} não chegou",
    "Prezados, seguem os dados do fornecedor para o pagamento: {a}. {b}. Valor {n1}.",
    "Por favor atualizar o cadastro com {a}. Obrigado.",
    "O pedido saiu em {n2}. Nenhum dado pessoal nesta mensagem. {n1}.",
]


@dataclass
class Doc:
    id: str
    country: str
    lang: str
    template: int
    text: str = ""
    spans: list[dict] = field(default_factory=list)
    negatives: list[dict] = field(default_factory=list)


def _slot(rng: random.Random, country: str, lang: str) -> tuple[str, str, str, str]:
    """Return (keyword prefix, kind, value, variant) for a personal-data slot."""
    roll = rng.random()
    if roll < 0.55:
        value, kind = rng.choice(ID_MAKERS[country])(rng)
    elif roll < 0.72:
        value, kind = email(rng)
    elif roll < 0.88:
        value, kind = phone(rng, country)
    else:
        value, kind = card(rng)
    variant = "valid"
    if kind not in ("EMAIL", "PHONE", "AR_DNI", "CO_CC", "PE_DNI") and rng.random() < 0.08:
        value = corrupt_last(rng, value)
        variant = "typo"
    words = (KEYWORD_PT if lang == "pt" else {}).get(kind) or KEYWORD[kind]
    with_kw = kind in KEYWORD_REQUIRED or variant == "typo" or rng.random() < 0.7
    prefix = rng.choice(words) + " " if with_kw else ""
    return prefix, kind, value, variant


def make_doc(rng: random.Random, i: int) -> Doc:
    country = rng.choice(["CL", "CL", "BR", "BR", "MX", "MX", "AR", "AR", "CO", "PE", "UY"])
    lang = "pt" if country == "BR" else "es"
    templates = TEMPLATES_PT if lang == "pt" else TEMPLATES_ES
    t = rng.randrange(len(templates))
    tpl = templates[t]
    doc = Doc(id=f"{country.lower()}-{i:05d}", country=country, lang=lang, template=t)
    out, pos = [], 0
    for m in re.finditer(r"\{(\w+)\}", tpl):
        out.append(tpl[pos : m.start()])
        name = m.group(1)
        current = "".join(out)
        if name in ("a", "b"):
            prefix, kind, value, variant = _slot(rng, country, lang)
            start = len(current) + len(prefix)
            out.append(prefix + value)
            doc.spans.append(
                {
                    "start": start,
                    "end": start + len(value),
                    "kind": kind,
                    "text": value,
                    "variant": variant,
                    "keyword": bool(prefix),
                }
            )
        elif name in ("n1", "n2"):
            value, label = negative(rng, country)
            doc.negatives.append(
                {"start": len(current), "end": len(current) + len(value), "label": label, "text": value}
            )
            out.append(value)
        elif name == "r":
            out.append(d(rng, 6))
        pos = m.end()
    out.append(tpl[pos:])
    doc.text = "".join(out)
    return doc


def generate(n: int, seed: int) -> list[Doc]:
    rng = random.Random(seed)
    return [make_doc(rng, i) for i in range(n)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="data/latam-pii-v1.jsonl")
    args = ap.parse_args()
    docs = generate(args.n, args.seed)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        for doc in docs:
            f.write(json.dumps(doc.__dict__, ensure_ascii=False) + "\n")
    spans = sum(len(x.spans) for x in docs)
    print(f"{len(docs)} documents, {spans} personal-data spans -> {args.out}")


if __name__ == "__main__":
    main()
