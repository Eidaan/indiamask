import json
SEP = r"[ \u00A0-]"
NB = r"(?<![A-Za-z0-9])"   # no alnum before
NA = r"(?![A-Za-z0-9])"    # no alnum after
NDB = r"(?<![0-9][ \u00A0-])"  # not glued to a digit group before
NDA = r"(?![ \u00A0-][0-9])"   # not glued to a digit group after

STATES = ["AN","AP","AR","AS","BR","CG","CH","DD","DL","DN","GA","GJ","HP","HR","JH","JK","KA","KL","LA","LD","MH","ML","MN","MP","MZ","NL","OD","OR","PB","PY","RJ","SK","TG","TN","TR","TS","UA","UK","UP","WB"]
GST_STATES = [f"{i:02d}" for i in range(1, 39)] + ["97", "99"]
PSP = sorted(set("""ybl ibl axl okaxis okhdfcbank okicici oksbi okbizaxis paytm ptyes ptaxis pthdfc ptsbi upi apl yapl rapl
axisbank axisb hdfcbank icici sbi kotak kmbl yesbank yesbankltd yesg idfcbank idfcfirst indus federal fbl rbl aubank pnb
barodampay boi cnrb unionbank uboi ubi centralbank cbin iob indianbank idbi kvb kbl sib dbs hsbc sc citi citigold
jupiteraxis freecharge waicici wahdfcbank wasbi waaxis jio airtel airtelpaymentsbank postbank slice superyes abfspay
timecosmos naviaxis mbk ikwik pingpay dlb equitas jsb tjsb kaypay mahb cmsidfc fifederal niyoicici""".split()))
BANKS = sorted(set("""SBIN HDFC ICIC UTIB KKBK PUNB BARB CNRB UBIN IDIB IOBA BKID MAHB CBIN UCBA PSIB YESB INDB IDFB FDRL
KARB KVBL SIBL CIUB DCBL RATN BDBL AUBL ESFB UJVN JAKA TMBL DLXB NTBL CSBK SCBL CITI HSBC DBSS DEUT BOFA AIRP PYTM FINO
IPOS JIOP NSPB UTKS SURY JSFB SVCB COSB SRCB TJSB ABHY NKGS BACB APGB KSCB MSCI IBKL ORBC ALLA ANDB CORP SYNB VIJB DNSB
GSCB HPSC KAIJ PJSB SBMY KCCB ICBK ANZB BNPA BARC CRES MSNU NOSC QNBA RABO SOGE UOVB HVBK FSFB NESF SMCB""".split()))

def ctx(*words):
    return sorted(set(w.lower() for w in words))

E = []
def ent(**kw):
    E.append(kw)

ent(type="AADHAAR", label="Aadhaar number", description="12-digit UIDAI number, first digit 2-9, Verhoeff checksum.",
    patterns=[{"id": "aadhaar", "regex": NB + NDB + r"[2-9][0-9]{3}(" + SEP + r"?)[0-9]{4}\1[0-9]{4}" + NA + NDA}],
    validator="aadhaar", base_score=75, context_boost=25, requires_context=False, canonical="digits",
    partial={"style": "last_n", "keep": 4},
    context=ctx("aadhaar", "aadhar", "adhaar", "adhar", "aadhaar no", "uid", "uidai", "आधार", "e-aadhaar", "kyc"),
    examples=["2345 6789 0124"])
ent(type="AADHAAR_VID", label="Aadhaar Virtual ID", description="16-digit Aadhaar VID with Verhoeff checksum; needs VID context.",
    patterns=[{"id": "aadhaar_vid", "regex": NB + NDB + r"[0-9]{4}(" + SEP + r"?)[0-9]{4}\1[0-9]{4}\1[0-9]{4}" + NA + NDA}],
    validator="aadhaar_vid", base_score=40, context_boost=55, requires_context=True, canonical="digits",
    partial={"style": "last_n", "keep": 4}, context=ctx("vid", "virtual id", "virtual-id", "aadhaar vid"))
ent(type="PAN", label="PAN", description="Income-tax PAN: 5 letters, 4 digits, 1 letter; 4th letter is the holder type.",
    patterns=[{"id": "pan", "regex": NB + r"[A-Za-z]{3}[ABCFGHJLPTabcfghjlpt][A-Za-z][0-9]{4}[A-Za-z]" + NA}],
    validator="upper_or_context", base_score=85, context_boost=15, requires_context=False, canonical="upper",
    partial={"style": "last_n", "keep": 4}, context=ctx("pan", "pan no", "pan card", "permanent account number", "पैन", "income tax"))
ent(type="TAN", label="TAN", description="Tax deduction account number: 4 letters, 5 digits, 1 letter; needs context.",
    patterns=[{"id": "tan", "regex": NB + r"[A-Za-z]{4}[0-9]{5}[A-Za-z]" + NA}],
    validator="upper_or_context", base_score=40, context_boost=50, requires_context=True, canonical="upper",
    partial={"style": "last_n", "keep": 4}, context=ctx("tan", "tan no", "tan of the deductor", "deductor", "tds"))
ent(type="GSTIN", label="GSTIN", description="15-character GST number: state code, PAN, entity, Z, mod-36 check character.",
    patterns=[{"id": "gstin", "regex": NB + r"[0-9]{2}[A-Za-z]{5}[0-9]{4}[A-Za-z][1-9A-Za-z][Zz][0-9A-Za-z]" + NA}],
    validator="gstin", base_score=95, context_boost=5, requires_context=False, canonical="upper",
    partial={"style": "last_n", "keep": 4}, context=ctx("gstin", "gst", "gst no", "gstn", "जीएसटी"))
ent(type="IFSC", label="IFSC code", description="Bank branch code: 4 letters, 0, 6 alphanumerics. Known bank prefixes score higher.",
    patterns=[{"id": "ifsc", "regex": NB + r"[A-Za-z]{4}0[A-Za-z0-9]{6}" + NA}],
    validator="ifsc", base_score=45, context_boost=35, requires_context=False, canonical="upper",
    partial={"style": "none"}, context=ctx("ifsc", "ifsc code", "branch code", "rtgs", "neft", "imps"))
ent(type="BANK_ACCOUNT", label="Bank account number", description="9 to 18 digits; only with account context nearby.",
    patterns=[
        {"id": "bank_account", "regex": NB + NDB + r"[0-9]{9,18}" + NA + NDA},
        {"id": "bank_account_grouped", "regex": NB + NDB + r"[0-9]{4}(?:[ \u00A0-][0-9]{4}){1,3}(?:[ \u00A0-][0-9]{1,4})?" + NA + NDA},
    ],
    validator="bank_account", base_score=40, context_boost=55, requires_context=True, canonical="digits", window_before=60,
    partial={"style": "last_n", "keep": 4},
    context=ctx("a/c", "a/c no", "ac no", "acct", "account", "account no", "account number", "acc no", "khata", "खाता",
                "bank", "savings", "current account", "beneficiary", "ifsc", "credit to", "debit from"))
ent(type="UPI_ID", label="UPI ID (VPA)", description="handle@psp. Known PSP handles are detected alone; others need UPI context.",
    patterns=[{"id": "upi", "regex": r"(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._-]{1,255}@[A-Za-z][A-Za-z0-9]{1,63}(?![A-Za-z0-9_-])(?!\.[A-Za-z0-9])"}],
    validator="upi", base_score=40, context_boost=30, requires_context=False, canonical="lower",
    partial={"style": "email"}, context=ctx("upi", "vpa", "upi id", "gpay", "google pay", "phonepe", "paytm", "bhim", "pay to", "यूपीआई"))
ent(type="PHONE", label="Indian mobile number", description="10-digit mobile starting 6-9, optional +91, 0091, 91 or 0 prefix.",
    patterns=[{"id": "phone_in", "regex": r"(?<![A-Za-z0-9+])" + NDB + r"(?:(?:\+91|0091|91)[ \u00A0-]?|0)?[6-9](?:[0-9]{4}[ \u00A0-]?[0-9]{5}|[0-9]{2}[ \u00A0-][0-9]{3}[ \u00A0-][0-9]{4})" + NA + NDA}],
    validator="phone", base_score=60, context_boost=30, requires_context=False, canonical="phone",
    partial={"style": "last_n", "keep": 4},
    context=ctx("mobile", "mob", "phone", "ph", "contact", "call", "whatsapp", "cell", "tel", "मोबाइल", "फोन", "contact no", "mobile no"))
ent(type="EMAIL", label="Email address", description="RFC-style email address.",
    patterns=[{"id": "email", "regex": r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\.[A-Za-z]{2,24}(?![A-Za-z0-9_-])(?!\.[A-Za-z0-9])"}],
    validator=None, base_score=95, context_boost=5, requires_context=False, canonical="lower",
    partial={"style": "email"}, context=ctx("email", "e-mail", "mail", "ईमेल"))
ent(type="CREDIT_CARD", label="Payment card number", description="13 to 19 digits with a known card prefix and a Luhn checksum.",
    patterns=[{"id": "card", "regex": NB + NDB + r"[0-9](?:[ \u00A0-]?[0-9]){12,18}" + NA + NDA}],
    validator="card", base_score=80, context_boost=20, requires_context=False, canonical="digits",
    partial={"style": "last_n", "keep": 4},
    context=ctx("card", "credit card", "debit card", "rupay", "visa", "mastercard", "amex", "card no", "cc"))
ent(type="VOTER_ID", label="Voter ID (EPIC)", description="3 letters + 7 digits; needs voter or EPIC context.",
    patterns=[{"id": "epic", "regex": NB + r"[A-Za-z]{3}[0-9]{7}" + NA}],
    validator="upper_or_context", base_score=40, context_boost=50, requires_context=True, canonical="upper",
    partial={"style": "last_n", "keep": 4},
    context=ctx("voter", "voter id", "epic", "epic no", "election", "electoral", "मतदाता", "वोटर"))
ent(type="PASSPORT", label="Indian passport number", description="1 letter + 7 digits; needs passport context.",
    patterns=[{"id": "passport_in", "regex": NB + r"[A-PR-WYa-pr-wy][1-9][0-9][ \u00A0]?[0-9]{4}[1-9]" + NA}],
    validator="upper_or_context", base_score=40, context_boost=50, requires_context=True, canonical="upper_alnum",
    partial={"style": "last_n", "keep": 3}, context=ctx("passport", "passport no", "पासपोर्ट", "travel document"))
ent(type="DRIVING_LICENCE", label="Driving licence number", description="State code, RTO code, year of issue and 7-digit serial.",
    patterns=[{"id": "dl", "regex": NB + r"([A-Za-z]{2})[ \u00A0-]?([0-9]{2})[ \u00A0-]?((?:19|20)[0-9]{2})[ \u00A0-]?([0-9]{7})" + NA}],
    validator="driving_licence", base_score=60, context_boost=35, requires_context=False, canonical="upper_alnum",
    partial={"style": "last_n", "keep": 4}, context=ctx("dl", "dl no", "driving licence", "driving license", "licence", "license", "ड्राइविंग"))
ent(type="VEHICLE_REG", label="Vehicle registration number", description="State code, RTO code, series and number, or the BH series.",
    patterns=[
        {"id": "vehicle", "regex": NB + r"([A-Za-z]{2})[ \u00A0-]?([0-9]{1,2})[ \u00A0-]?([A-Za-z]{1,3})[ \u00A0-]?([0-9]{4})" + NA},
        {"id": "vehicle_bh", "regex": NB + r"[0-9]{2}[ \u00A0-]?[Bb][Hh][ \u00A0-]?[0-9]{4}[ \u00A0-]?[A-Za-z]{1,2}" + NA, "base_score": 80},
    ],
    validator="vehicle", base_score=55, context_boost=35, requires_context=False, canonical="upper_alnum",
    partial={"style": "last_n", "keep": 4},
    context=ctx("vehicle", "vehicle no", "registration", "reg no", "rc", "car", "bike", "scooter", "गाड़ी", "number plate"))
ent(type="PIN_CODE", label="PIN code", description="6-digit postal code; only with address context.",
    patterns=[{"id": "pincode", "regex": NB + NDB + r"[1-9][0-9]{2}[ \u00A0]?[0-9]{3}" + NA + NDA}],
    validator=None, base_score=35, context_boost=55, requires_context=True, canonical="digits",
    partial={"style": "none"},
    context=ctx("pin", "pincode", "pin code", "postal", "zip", "पिन", "address", "nagar", "road", "marg", "dist", "district",
                "taluka", "tehsil", "village", "post", "mumbai", "delhi", "bengaluru", "bangalore", "chennai", "kolkata",
                "hyderabad", "pune", "ahmedabad", "jaipur", "lucknow", "state", "colony", "sector", "flat", "floor"))
ent(type="UAN", label="EPFO UAN", description="12-digit Universal Account Number; needs UAN or PF context.",
    patterns=[{"id": "uan", "regex": NB + NDB + r"[0-9]{12}" + NA + NDA}],
    validator=None, base_score=40, context_boost=55, requires_context=True, canonical="digits",
    partial={"style": "last_n", "keep": 4}, context=ctx("uan", "universal account number", "epf", "pf no", "epfo", "provident fund"))
ent(type="ABHA", label="ABHA health ID", description="14-digit ABHA number (needs context) or an @abdm ABHA address.",
    patterns=[
        {"id": "abha_number", "regex": NB + NDB + r"[0-9]{2}[ \u00A0-]?[0-9]{4}[ \u00A0-]?[0-9]{4}[ \u00A0-]?[0-9]{4}" + NA + NDA},
        {"id": "abha_address", "regex": r"(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._]{2,31}@(?:abdm|sbx)(?![A-Za-z0-9_-])(?!\.[A-Za-z0-9])", "base_score": 90, "requires_context": False},
    ],
    validator=None, base_score=40, context_boost=55, requires_context=True, canonical="lower",
    partial={"style": "last_n", "keep": 4}, context=ctx("abha", "health id", "abha number", "health account", "आभा", "ndhm", "abdm"))

TOK = r"[A-Z](?:\.(?:[A-Z]\.)*|[A-Za-z']*)"
NAME_CORE = r"(" + TOK + r"(?:[ \u00A0]" + TOK + r"){0,4})"
NAME = NAME_CORE + r"(?![A-Za-z'/-])(?!\.[A-Za-z])"
_ROLES = ("Applicant Deponent Borrower Co-Borrower Guarantor Nominee Patient Customer Employee Tenant Landlord Owner "
          "Holder Insured Proposer Member Student Candidate Witness Accused Plaintiff Defendant Petitioner Respondent "
          "Mr Mrs Ms Shri Smt Kumari Dr Sri I We Name").split()
ROLE = "|".join(_ROLES + [r.upper() for r in _ROLES])
LABELS = ["Name", "Full Name", "Customer Name", "Account Holder", "Account Holder Name", "Holder Name", "Employee Name",
          "Applicant", "Applicant Name", "Beneficiary", "Beneficiary Name", "Father's Name", "Fathers Name", "Father Name",
          "Mother's Name", "Mother Name", "Spouse Name", "Husband's Name", "Nominee", "Nominee Name", "Payee", "Payee Name",
          "Patient Name", "Candidate Name", "Guardian Name", "Borrower Name", "Insured Name", "Client Name"]
def caseless_label(l):
    words = []
    for w in l.split(" "):
        words.append(f"(?:{w}|{w.upper()}|{w.lower()})")
    return "[ \\u00A0]".join(words)
label_alt = "|".join(caseless_label(l) for l in sorted(LABELS, key=len, reverse=True))
HON = "Mr|Mrs|Ms|Miss|Mx|Dr|Shri|Shree|Smt|Sri|Kumari|Kum|Late|Prof|Adv|MR|MRS|MS|DR|SHRI|SMT"
REL = "S/O|D/O|W/O|C/O|H/O|S/o|D/o|W/o|C/o|H/o|s/o|d/o|w/o|c/o|h/o|Son of|Daughter of|Wife of|Husband of|SON OF|DAUGHTER OF|WIFE OF"
ent(type="PERSON", label="Person name", description="Names anchored by an Indian form label, honorific or relation marker (S/O, D/O, W/O). Rule-based; plug in an NER backend for free-text names.",
    patterns=[
        {"id": "person_label", "regex": r"(?<![A-Za-z])(?:" + label_alt + r")[ \u00A0]*[:\-][ \u00A0]*" + NAME, "group": 1},
        {"id": "person_honorific", "regex": r"(?<![A-Za-z])(?:" + HON + r")\.?[ \u00A0]+" + NAME, "group": 1, "base_score": 75},
        {"id": "person_before_relation", "regex": r"(?<![A-Za-z0-9])(?!(?:" + ROLE + r")(?![A-Za-z]))" + NAME_CORE + r"(?=[ \u00A0]+(?:" + REL + r")(?![A-Za-z]))", "group": 1},
        {"id": "person_relation", "regex": r"(?<![A-Za-z])(?:" + REL + r")[ \u00A0]*[:.\-]?[ \u00A0]*" + NAME, "group": 1},
        {"id": "person_label_hi", "regex": r"(?:नाम|पिता का नाम|माता का नाम)[ \u00A0]*[:\-][ \u00A0]*([ऀ-ॿ]+(?:[ \u00A0][ऀ-ॿ]+){0,3})", "group": 1},
    ],
    validator="person", base_score=85, context_boost=0, requires_context=False, canonical="name",
    partial={"style": "name"}, context=[])
ADDR = "Address|Addr|Residential Address|Permanent Address|Present Address|Current Address|Correspondence Address|Communication Address|Billing Address|Shipping Address|Delivery Address|Ship To|Bill To|पता"
ent(type="ADDRESS", label="Postal address", description="Address text after an address label, to the end of the line.",
    patterns=[{"id": "address_label", "flags": "i", "regex": r"(?<![A-Za-z])(?<!e-mail )(?<!email )(?<!mail )(?<!ip )(?<!mac )(?<!web )(?<!wallet )(?<!server )(?<!contract )(?:" + ADDR + r")[ \u00A0]*[:\-][ \u00A0]*([^\n\r]{8,240}?)(?=[ \u00A0]*(?:\r?\n|$))", "group": 1}],
    validator=None, base_score=80, context_boost=0, requires_context=False, canonical="trim",
    partial={"style": "none"}, context=[])

spec = {
    "$schema": "./entities.schema.json",
    "spec_version": 1,
    "defaults": {"min_score": 50, "window_before": 40, "window_after": 20, "action": "token"},
    "lists": {"state_codes": STATES, "gst_state_codes": GST_STATES, "upi_psp_handles": PSP, "ifsc_bank_codes": BANKS,
              "pan_holder_types": list("ABCFGHJLPT"),
              "person_stopwords": sorted(set("road marg nagar street lane chowk hospital bank ltd limited pvt private nagar colony sector school college university office branch station highway society apartment apartments building tower complex market bazaar na nil none not applicable".split()))},
    "entities": E,
}
for i, e in enumerate(E):
    e["priority"] = i
    e.setdefault("window_before", None)
    e.setdefault("window_after", None)
    e["context"] = list(e["context"])
print(json.dumps(spec, indent=2, ensure_ascii=False))
