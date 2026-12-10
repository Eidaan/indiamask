"""Synthetic Indian documents with exact ground truth, for measuring detection quality.

Every value is fake but valid by its own rules (checksums included), so a detector cannot
score well by matching shapes alone; hard negatives (order ids, amounts, timestamps, numbers
that fail checksums) sit in the same documents to measure false positives.

    python bench/generate.py --docs 2000 --seed 7 > corpus.jsonl

Each line: {"id", "kind", "text", "entities": [{"type", "start", "end"}]}
This file is standalone on purpose: it does not import indimask, so the ground truth is
built independently of the code under test.
"""

from __future__ import annotations

import argparse
import json
import random
import string
import sys
from collections.abc import Callable

Part = str | tuple[str, str]

# ---------------------------------------------------------------- checksums (independent)

_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]
_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_digit(num: str) -> str:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(_INV[c])


def verhoeff_valid(num: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(num)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def luhn_digit(num: str) -> str:
    total = 0
    for i, ch in enumerate(reversed(num)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            d = d - 9 if d > 9 else d
        total += d
    return str((10 - total % 10) % 10)


_G = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def gstin_digit(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        v = _G.index(ch) * (1 if i % 2 == 0 else 2)
        total += v // 36 + v % 36
    return _G[(36 - total % 36) % 36]


# ---------------------------------------------------------------- value makers

FIRST = ["Eidaan", "Mansi"]
SURNAMES = [
    "Ansari",
    "Sharma",
    "Iyer",
    "Patel",
    "Reddy",
    "Khan",
    "Nair",
    "Gupta",
    "Das",
    "Singh",
    "Mehta",
    "Banerjee",
    "Kulkarni",
    "Fernandes",
    "Joshi",
    "Menon",
    "Chatterjee",
    "Shaikh",
    "Pillai",
    "Verma",
]
STATES = ["MH", "KA", "DL", "TN", "GJ", "WB", "UP", "RJ", "TS", "KL", "MP", "PB", "HR", "AP"]
GST_STATES = ["27", "29", "07", "33", "24", "19", "09", "08", "36", "32"]
BANKS = ["SBIN", "HDFC", "ICIC", "UTIB", "KKBK", "PUNB", "BARB", "CNRB", "IDIB", "YESB"]
PSP = ["okicici", "okhdfcbank", "oksbi", "okaxis", "ybl", "paytm", "ibl", "axl", "upi", "apl"]
CITIES = [
    ("Mumbai", "400"),
    ("Bengaluru", "560"),
    ("Chennai", "600"),
    ("Kolkata", "700"),
    ("Hyderabad", "500"),
    ("Pune", "411"),
    ("Ahmedabad", "380"),
    ("Jaipur", "302"),
    ("Lucknow", "226"),
    ("Kochi", "682"),
]
STREETS = [
    "MG Road",
    "Linking Road",
    "Park Street",
    "Anna Salai",
    "Residency Road",
    "FC Road",
    "SG Highway",
    "Banjara Hills Road No 3",
    "Hazratganj",
    "Marine Drive",
]
HOLDER = "PCHFATBLJG"


class Maker:
    def __init__(self, rng: random.Random) -> None:
        self.r = rng

    def digits(self, n: int, first: str = "0123456789") -> str:
        return self.r.choice(first) + "".join(self.r.choice(string.digits) for _ in range(n - 1))

    def letters(self, n: int) -> str:
        return "".join(self.r.choice(string.ascii_uppercase) for _ in range(n))

    def sep(self, s: str, size: int, seps: str = " -") -> str:
        sp = self.r.choice(["", *seps])
        return sp.join(s[i : i + size] for i in range(0, len(s), size))

    def name(self) -> str:
        return f"{self.r.choice(FIRST)} {self.r.choice(SURNAMES)}"

    def aadhaar(self) -> str:
        base = self.digits(11, "23456789")
        while len(set(base)) == 1:
            base = self.digits(11, "23456789")
        full = base + verhoeff_digit(base)
        return self.r.choice([full, f"{full[:4]} {full[4:8]} {full[8:]}", f"{full[:4]}-{full[4:8]}-{full[8:]}"])

    def vid(self) -> str:
        base = self.digits(15, "123456789")
        full = base + verhoeff_digit(base)
        return self.r.choice([full, " ".join(full[i : i + 4] for i in range(0, 16, 4))])

    def pan(self) -> str:
        return self.letters(3) + self.r.choice(HOLDER) + self.letters(1) + self.digits(4) + self.letters(1)

    def tan(self) -> str:
        return self.letters(4) + self.digits(5) + self.letters(1)

    def gstin(self) -> str:
        first = self.r.choice(GST_STATES) + self.pan()[:10] + self.r.choice("123456789") + "Z"
        return first + gstin_digit(first)

    def ifsc(self) -> str:
        return self.r.choice(BANKS) + "0" + self.digits(6)

    def account(self) -> str:
        return self.digits(self.r.choice([11, 12, 14, 15, 16]), "123456789")

    def upi(self) -> str:
        handle = self.r.choice([self.name().split()[0].lower() + str(self.r.randint(1, 99)), self.digits(10, "6789")])
        return f"{handle}@{self.r.choice(PSP)}"

    def phone(self) -> str:
        n = self.digits(10, "6789")
        while len(set(n)) <= 2:
            n = self.digits(10, "6789")
        return self.r.choice([n, f"+91 {n[:5]} {n[5:]}", f"+91-{n}", f"0{n}", f"{n[:5]} {n[5:]}", f"91{n}"])

    def email(self) -> str:
        first, last = self.name().lower().split()
        return f"{first}.{last}{self.r.randint(1, 999)}@{self.r.choice(['gmail.com', 'yahoo.co.in', 'outlook.com', 'example.in'])}"

    def card(self) -> str:
        prefix, length = self.r.choice([("4", 16), ("51", 16), ("55", 16), ("6521", 16), ("6011", 16), ("37", 15)])
        body = prefix + self.digits(length - len(prefix) - 1)
        full = body + luhn_digit(body)
        if length == 16 and self.r.random() < 0.6:
            return self.r.choice([" ", "-"]).join(full[i : i + 4] for i in range(0, 16, 4))
        return full

    def voter(self) -> str:
        return self.letters(3) + self.digits(7)

    def passport(self) -> str:
        return (
            self.r.choice("ABCDEFGHJKLMNPRSTUVWY")
            + self.digits(1, "123456789")
            + self.digits(5)
            + self.digits(1, "123456789")
        )

    def dl(self) -> str:
        st = self.r.choice(STATES)
        rto = f"{self.r.randint(1, 50):02d}"
        year = str(self.r.randint(1985, 2025))
        num = self.digits(7)
        return self.r.choice([f"{st}{rto}{year}{num}", f"{st}-{rto}-{year}-{num}", f"{st}{rto} {year}{num}"])

    def vehicle(self) -> str:
        if self.r.random() < 0.15:
            return f"{self.r.randint(21, 25)} BH {self.digits(4, '123456789')} {self.letters(self.r.choice([1, 2]))}"
        st = self.r.choice(STATES)
        parts = [st, f"{self.r.randint(1, 50):02d}", self.letters(self.r.choice([1, 2])), self.digits(4, "123456789")]
        return self.r.choice([" ", "", "-"]).join(parts)

    def uan(self) -> str:
        return self.digits(12, "1")

    def abha(self) -> str:
        if self.r.random() < 0.3:
            return f"{self.name().split()[0].lower()}.{self.r.choice(SURNAMES).lower()}{self.r.randint(1, 99)}@abdm"
        n = self.digits(14, "123456789")
        return self.r.choice([n, f"{n[:2]}-{n[2:6]}-{n[6:10]}-{n[10:]}"])

    def address(self) -> tuple[str, str]:
        city, pin_prefix = self.r.choice(CITIES)
        pin = pin_prefix + self.digits(3)
        addr = f"Flat {self.r.randint(1, 1200)}, {self.r.choice(STREETS)}, {city} {pin}"
        return addr, pin


# ---------------------------------------------------------------- negatives (must not be flagged)


def negatives(m: Maker) -> list[str]:
    r = m.r
    bad_aadhaar = m.digits(11, "23456789")
    bad_aadhaar += str((int(verhoeff_digit(bad_aadhaar)) + r.randint(1, 9)) % 10)
    return [
        f"Order #OD{m.digits(12)} placed on 2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d} {r.randint(0, 23):02d}:{r.randint(0, 59):02d}.",
        f"Invoice INV-2026-{m.digits(6)} for Rs. {r.randint(1, 99)},{r.randint(10, 99)},{r.randint(100, 999)}.00 is due.",
        f"Reference {bad_aadhaar} could not be matched.",
        f"Build v{r.randint(1, 9)}.{r.randint(0, 20)}.{r.randint(0, 9)} shipped to server 10.{r.randint(0, 255)}.{r.randint(0, 255)}.{r.randint(1, 254)}.",
        f"SKU {m.letters(2)}-{m.digits(4)}-{m.letters(3)} restocked, qty {r.randint(1, 500)}.",
        f"The meeting is in room {r.randint(100, 999)} at {r.randint(1, 12)}:{r.choice(['00', '15', '30', '45'])} PM.",
        f"Batch {m.digits(8)} passed QC with yield {r.randint(80, 99)}.{r.randint(0, 9)}%.",
        f"Ticket JIRA-{r.randint(100, 9999)} moved to Done by the team.",
        f"Total weight {r.randint(1, 99)}.{m.digits(3)} ct, certificate {m.digits(10, '12345')} attached.",
        f"Released in {r.randint(1990, 2026)}, model {m.letters(2)}{r.randint(100, 999)}.",
        # Deliberately ambiguous: a 10-digit shipment number that looks exactly like a mobile number.
        f"AWB {m.digits(10, '6789')} dispatched from the hub.",
    ]


# ---------------------------------------------------------------- templates


def kyc(m: Maker) -> list[Part]:
    name = m.name()
    addr, _ = m.address()
    return [
        "KYC FORM\nName: ",
        ("PERSON", name),
        "\n",
        "Aadhaar No: ",
        ("AADHAAR", m.aadhaar()),
        "\n",
        "PAN: ",
        ("PAN", m.pan()),
        "\n",
        "Mobile: ",
        ("PHONE", m.phone()),
        "\n",
        "Email: ",
        ("EMAIL", m.email()),
        "\n",
        "Address: ",
        ("ADDRESS", addr),
        "\n",
    ]


def bank(m: Maker) -> list[Part]:
    return [
        "Dear customer, your account number ",
        ("BANK_ACCOUNT", m.account()),
        " with IFSC ",
        ("IFSC", m.ifsc()),
        " is now linked. NEFT credit of Rs. 25,000 received. For help call ",
        ("PHONE", m.phone()),
        ".",
    ]


def payments(m: Maker) -> list[Part]:
    return [
        "Paid via UPI to ",
        ("UPI_ID", m.upi()),
        ". Card ending used earlier: credit card ",
        ("CREDIT_CARD", m.card()),
        " was declined.",
    ]


def hinglish(m: Maker) -> list[Part]:
    return [
        "Bhai mera PAN ",
        ("PAN", m.pan()),
        " hai aur UPI ",
        ("UPI_ID", m.upi()),
        " pe paisa bhej do, number ",
        ("PHONE", m.phone()),
        " pe call karna.",
    ]


def gst_invoice(m: Maker) -> list[Part]:
    return [
        "TAX INVOICE\nSupplier GSTIN: ",
        ("GSTIN", m.gstin()),
        "\nRecipient GSTIN: ",
        ("GSTIN", m.gstin()),
        "\nTAN of the Deductor: ",
        ("TAN", m.tan()),
        "\n",
    ]


def hr(m: Maker) -> list[Part]:
    return [
        "Employee onboarding: UAN ",
        ("UAN", m.uan()),
        ", PF no linked. Driving licence ",
        ("DRIVING_LICENCE", m.dl()),
        ", passport no ",
        ("PASSPORT", m.passport()),
        ", voter id ",
        ("VOTER_ID", m.voter()),
        ".",
    ]


def health(m: Maker) -> list[Part]:
    return [
        "Patient registered. ABHA number: ",
        ("ABHA", m.abha()),
        ". Attending: Dr. ",
        ("PERSON", m.name()),
        ". Aadhaar VID ",
        ("AADHAAR_VID", m.vid()),
        " used for eKYC.",
    ]


def vehicle(m: Maker) -> list[Part]:
    return [
        "Insurance renewal for vehicle reg no ",
        ("VEHICLE_REG", m.vehicle()),
        ", owner Mr. ",
        ("PERSON", m.name()),
        ", contact ",
        ("PHONE", m.phone()),
        ".",
    ]


def support_chat(m: Maker) -> list[Part]:
    return [
        "Customer: hi my aadhar is ",
        ("AADHAAR", m.aadhaar()),
        " and email ",
        ("EMAIL", m.email()),
        ", please update.\nAgent: Done, a mail will reach you soon.",
    ]


def shipping(m: Maker) -> list[Part]:
    addr, _ = m.address()
    return ["Ship To: ", ("ADDRESS", addr), "\nPhone: ", ("PHONE", m.phone()), "\n"]


def relation(m: Maker) -> list[Part]:
    return [
        "Applicant ",
        ("PERSON", m.name()),
        m.r.choice([" S/o ", " D/o ", " W/o "]),
        ("PERSON", m.name()),
        " has submitted the form.",
    ]


def pin_line(m: Maker) -> list[Part]:
    city, prefix = m.r.choice(CITIES)
    return [f"Delivery to {city}, pincode ", ("PIN_CODE", prefix + m.digits(3)), "."]


DEVANAGARI = str.maketrans("0123456789", "०१२३४५६७८९")


def json_log(m: Maker) -> list[Part]:
    return [
        '{"level":"info","msg":"kyc ok","user":{"pan":"',
        ("PAN", m.pan()),
        '","mobile":"',
        ("PHONE", m.phone()),
        '","email":"',
        ("EMAIL", m.email()),
        '"},"ts":"2026-12-10T10:00:00Z"}',
    ]


def no_context(m: Maker) -> list[Part]:
    return [
        "ref ",
        ("AADHAAR", m.aadhaar()),
        " / id ",
        ("PAN", m.pan()),
        " / ",
        ("GSTIN", m.gstin()),
        " / ",
        ("EMAIL", m.email()),
    ]


def devanagari(m: Maker) -> list[Part]:
    return [
        "मेरा आधार ",
        ("AADHAAR", m.aadhaar().translate(DEVANAGARI)),
        " है और मोबाइल ",
        ("PHONE", m.phone().translate(DEVANAGARI)),
        " है।",
    ]


def messy(m: Maker) -> list[Part]:
    a = m.aadhaar().replace(" ", "\u200b") if m.r.random() < 0.5 else m.aadhaar()
    return ["fwd: aadhaar\u00a0", ("AADHAAR", a), " pls verify, pan card ", ("PAN", m.pan().lower()), " thx"]


TEMPLATES: dict[str, Callable[[Maker], list[Part]]] = {
    "kyc": kyc,
    "bank": bank,
    "payments": payments,
    "hinglish": hinglish,
    "gst_invoice": gst_invoice,
    "hr": hr,
    "health": health,
    "vehicle": vehicle,
    "support_chat": support_chat,
    "shipping": shipping,
    "relation": relation,
    "pin_line": pin_line,
    "json_log": json_log,
    "no_context": no_context,
    "devanagari": devanagari,
    "messy": messy,
}


def build(parts: list[Part]) -> tuple[str, list[dict[str, object]]]:
    text = ""
    ents: list[dict[str, object]] = []
    for p in parts:
        if isinstance(p, str):
            text += p
        else:
            t, v = p
            ents.append({"type": t, "start": len(text), "end": len(text) + len(v)})
            text += v
    return text, ents


def generate(n: int, seed: int) -> list[dict[str, object]]:
    rng = random.Random(seed)  # noqa: S311 - reproducible test data, not secrets
    m = Maker(rng)
    out = []
    names = list(TEMPLATES)
    for i in range(n):
        kind = names[i % len(names)]
        parts: list[Part] = []
        if rng.random() < 0.7:
            parts.append(rng.choice(negatives(m)) + "\n")
        parts += TEMPLATES[kind](m)
        if rng.random() < 0.7:
            parts.append("\n" + rng.choice(negatives(m)))
        text, ents = build(parts)
        out.append({"id": f"{kind}-{i}", "kind": kind, "text": text, "entities": ents})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--docs", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    for d in generate(a.docs, a.seed):
        sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
