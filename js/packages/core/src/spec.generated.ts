// AUTO-GENERATED from spec/entities.json by scripts/gen-spec.mjs. Do not edit.
/* eslint-disable */
import type { RawSpec } from "./types.js";

export const RAW_SPEC: RawSpec = {
  "$schema": "./entities.schema.json",
  "spec_version": 1,
  "defaults": {
    "min_score": 50,
    "window_before": 40,
    "window_after": 20,
    "action": "token"
  },
  "lists": {
    "state_codes": [
      "AN",
      "AP",
      "AR",
      "AS",
      "BR",
      "CG",
      "CH",
      "DD",
      "DL",
      "DN",
      "GA",
      "GJ",
      "HP",
      "HR",
      "JH",
      "JK",
      "KA",
      "KL",
      "LA",
      "LD",
      "MH",
      "ML",
      "MN",
      "MP",
      "MZ",
      "NL",
      "OD",
      "OR",
      "PB",
      "PY",
      "RJ",
      "SK",
      "TG",
      "TN",
      "TR",
      "TS",
      "UA",
      "UK",
      "UP",
      "WB"
    ],
    "gst_state_codes": [
      "01",
      "02",
      "03",
      "04",
      "05",
      "06",
      "07",
      "08",
      "09",
      "10",
      "11",
      "12",
      "13",
      "14",
      "15",
      "16",
      "17",
      "18",
      "19",
      "20",
      "21",
      "22",
      "23",
      "24",
      "25",
      "26",
      "27",
      "28",
      "29",
      "30",
      "31",
      "32",
      "33",
      "34",
      "35",
      "36",
      "37",
      "38",
      "97",
      "99"
    ],
    "upi_psp_handles": [
      "abfspay",
      "airtel",
      "airtelpaymentsbank",
      "apl",
      "aubank",
      "axisb",
      "axisbank",
      "axl",
      "barodampay",
      "boi",
      "cbin",
      "centralbank",
      "citi",
      "citigold",
      "cmsidfc",
      "cnrb",
      "dbs",
      "dlb",
      "equitas",
      "fbl",
      "federal",
      "fifederal",
      "freecharge",
      "hdfcbank",
      "hsbc",
      "ibl",
      "icici",
      "idbi",
      "idfcbank",
      "idfcfirst",
      "ikwik",
      "indianbank",
      "indus",
      "iob",
      "jio",
      "jsb",
      "jupiteraxis",
      "kaypay",
      "kbl",
      "kmbl",
      "kotak",
      "kvb",
      "mahb",
      "mbk",
      "naviaxis",
      "niyoicici",
      "okaxis",
      "okbizaxis",
      "okhdfcbank",
      "okicici",
      "oksbi",
      "paytm",
      "pingpay",
      "pnb",
      "postbank",
      "ptaxis",
      "pthdfc",
      "ptsbi",
      "ptyes",
      "rapl",
      "rbl",
      "sbi",
      "sc",
      "sib",
      "slice",
      "superyes",
      "timecosmos",
      "tjsb",
      "ubi",
      "uboi",
      "unionbank",
      "upi",
      "waaxis",
      "wahdfcbank",
      "waicici",
      "wasbi",
      "yapl",
      "ybl",
      "yesbank",
      "yesbankltd",
      "yesg"
    ],
    "ifsc_bank_codes": [
      "ABHY",
      "AIRP",
      "ALLA",
      "ANDB",
      "ANZB",
      "APGB",
      "AUBL",
      "BACB",
      "BARB",
      "BARC",
      "BDBL",
      "BKID",
      "BNPA",
      "BOFA",
      "CBIN",
      "CITI",
      "CIUB",
      "CNRB",
      "CORP",
      "COSB",
      "CRES",
      "CSBK",
      "DBSS",
      "DCBL",
      "DEUT",
      "DLXB",
      "DNSB",
      "ESFB",
      "FDRL",
      "FINO",
      "FSFB",
      "GSCB",
      "HDFC",
      "HPSC",
      "HSBC",
      "HVBK",
      "IBKL",
      "ICBK",
      "ICIC",
      "IDFB",
      "IDIB",
      "INDB",
      "IOBA",
      "IPOS",
      "JAKA",
      "JIOP",
      "JSFB",
      "KAIJ",
      "KARB",
      "KCCB",
      "KKBK",
      "KSCB",
      "KVBL",
      "MAHB",
      "MSCI",
      "MSNU",
      "NESF",
      "NKGS",
      "NOSC",
      "NSPB",
      "NTBL",
      "ORBC",
      "PJSB",
      "PSIB",
      "PUNB",
      "PYTM",
      "QNBA",
      "RABO",
      "RATN",
      "SBIN",
      "SBMY",
      "SCBL",
      "SIBL",
      "SMCB",
      "SOGE",
      "SRCB",
      "SURY",
      "SVCB",
      "SYNB",
      "TJSB",
      "TMBL",
      "UBIN",
      "UCBA",
      "UJVN",
      "UOVB",
      "UTIB",
      "UTKS",
      "VIJB",
      "YESB"
    ],
    "pan_holder_types": [
      "A",
      "B",
      "C",
      "F",
      "G",
      "H",
      "J",
      "L",
      "P",
      "T"
    ],
    "person_stopwords": [
      "apartment",
      "apartments",
      "applicable",
      "bank",
      "bazaar",
      "branch",
      "building",
      "chowk",
      "college",
      "colony",
      "complex",
      "highway",
      "hospital",
      "lane",
      "limited",
      "ltd",
      "marg",
      "market",
      "na",
      "nagar",
      "nil",
      "none",
      "not",
      "office",
      "private",
      "pvt",
      "road",
      "school",
      "sector",
      "society",
      "station",
      "street",
      "tower",
      "university"
    ]
  },
  "entities": [
    {
      "type": "AADHAAR",
      "label": "Aadhaar number",
      "description": "12-digit UIDAI number, first digit 2-9, Verhoeff checksum.",
      "patterns": [
        {
          "id": "aadhaar",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[2-9][0-9]{3}([ \\u00A0-]?)[0-9]{4}\\1[0-9]{4}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": "aadhaar",
      "base_score": 75,
      "context_boost": 25,
      "requires_context": false,
      "canonical": "digits",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "aadhaar",
        "aadhaar no",
        "aadhar",
        "adhaar",
        "adhar",
        "e-aadhaar",
        "kyc",
        "uid",
        "uidai",
        "आधार"
      ],
      "examples": [
        "2345 6789 0124"
      ],
      "priority": 0,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "AADHAAR_VID",
      "label": "Aadhaar Virtual ID",
      "description": "16-digit Aadhaar VID with Verhoeff checksum; needs VID context.",
      "patterns": [
        {
          "id": "aadhaar_vid",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[0-9]{4}([ \\u00A0-]?)[0-9]{4}\\1[0-9]{4}\\1[0-9]{4}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": "aadhaar_vid",
      "base_score": 40,
      "context_boost": 55,
      "requires_context": true,
      "canonical": "digits",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "aadhaar vid",
        "vid",
        "virtual id",
        "virtual-id"
      ],
      "priority": 1,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "PAN",
      "label": "PAN",
      "description": "Income-tax PAN: 5 letters, 4 digits, 1 letter; 4th letter is the holder type.",
      "patterns": [
        {
          "id": "pan",
          "regex": "(?<![A-Za-z0-9])[A-Za-z]{3}[ABCFGHJLPTabcfghjlpt][A-Za-z][0-9]{4}[A-Za-z](?![A-Za-z0-9])"
        }
      ],
      "validator": "upper_or_context",
      "base_score": 85,
      "context_boost": 15,
      "requires_context": false,
      "canonical": "upper",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "income tax",
        "pan",
        "pan card",
        "pan no",
        "permanent account number",
        "पैन"
      ],
      "priority": 2,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "TAN",
      "label": "TAN",
      "description": "Tax deduction account number: 4 letters, 5 digits, 1 letter; needs context.",
      "patterns": [
        {
          "id": "tan",
          "regex": "(?<![A-Za-z0-9])[A-Za-z]{4}[0-9]{5}[A-Za-z](?![A-Za-z0-9])"
        }
      ],
      "validator": "upper_or_context",
      "base_score": 40,
      "context_boost": 50,
      "requires_context": true,
      "canonical": "upper",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "deductor",
        "tan",
        "tan no",
        "tan of the deductor",
        "tds"
      ],
      "priority": 3,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "GSTIN",
      "label": "GSTIN",
      "description": "15-character GST number: state code, PAN, entity, Z, mod-36 check character.",
      "patterns": [
        {
          "id": "gstin",
          "regex": "(?<![A-Za-z0-9])[0-9]{2}[A-Za-z]{5}[0-9]{4}[A-Za-z][1-9A-Za-z][Zz][0-9A-Za-z](?![A-Za-z0-9])"
        }
      ],
      "validator": "gstin",
      "base_score": 95,
      "context_boost": 5,
      "requires_context": false,
      "canonical": "upper",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "gst",
        "gst no",
        "gstin",
        "gstn",
        "जीएसटी"
      ],
      "priority": 4,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "IFSC",
      "label": "IFSC code",
      "description": "Bank branch code: 4 letters, 0, 6 alphanumerics. Known bank prefixes score higher.",
      "patterns": [
        {
          "id": "ifsc",
          "regex": "(?<![A-Za-z0-9])[A-Za-z]{4}0[A-Za-z0-9]{6}(?![A-Za-z0-9])"
        }
      ],
      "validator": "ifsc",
      "base_score": 45,
      "context_boost": 35,
      "requires_context": false,
      "canonical": "upper",
      "partial": {
        "style": "none"
      },
      "context": [
        "branch code",
        "ifsc",
        "ifsc code",
        "imps",
        "neft",
        "rtgs"
      ],
      "priority": 5,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "BANK_ACCOUNT",
      "label": "Bank account number",
      "description": "9 to 18 digits; only with account context nearby.",
      "patterns": [
        {
          "id": "bank_account",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[0-9]{9,18}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        },
        {
          "id": "bank_account_grouped",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[0-9]{4}(?:[ \\u00A0-][0-9]{4}){1,3}(?:[ \\u00A0-][0-9]{1,4})?(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": "bank_account",
      "base_score": 40,
      "context_boost": 55,
      "requires_context": true,
      "canonical": "digits",
      "window_before": 60,
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "a/c",
        "a/c no",
        "ac no",
        "acc no",
        "account",
        "account no",
        "account number",
        "acct",
        "bank",
        "beneficiary",
        "credit to",
        "current account",
        "debit from",
        "ifsc",
        "khata",
        "savings",
        "खाता"
      ],
      "priority": 6,
      "window_after": null
    },
    {
      "type": "UPI_ID",
      "label": "UPI ID (VPA)",
      "description": "handle@psp. Known PSP handles are detected alone; others need UPI context.",
      "patterns": [
        {
          "id": "upi",
          "regex": "(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._-]{1,255}@[A-Za-z][A-Za-z0-9]{1,63}(?![A-Za-z0-9_-])(?!\\.[A-Za-z0-9])"
        }
      ],
      "validator": "upi",
      "base_score": 40,
      "context_boost": 30,
      "requires_context": false,
      "canonical": "lower",
      "partial": {
        "style": "email"
      },
      "context": [
        "bhim",
        "google pay",
        "gpay",
        "pay to",
        "paytm",
        "phonepe",
        "upi",
        "upi id",
        "vpa",
        "यूपीआई"
      ],
      "priority": 7,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "PHONE",
      "label": "Indian mobile number",
      "description": "10-digit mobile starting 6-9, optional +91, 0091, 91 or 0 prefix.",
      "patterns": [
        {
          "id": "phone_in",
          "regex": "(?<![A-Za-z0-9+])(?<![0-9][ \\u00A0-])(?:(?:\\+91|0091|91)[ \\u00A0-]?|0)?[6-9](?:[0-9]{4}[ \\u00A0-]?[0-9]{5}|[0-9]{2}[ \\u00A0-][0-9]{3}[ \\u00A0-][0-9]{4})(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": "phone",
      "base_score": 60,
      "context_boost": 30,
      "requires_context": false,
      "canonical": "phone",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "call",
        "cell",
        "contact",
        "contact no",
        "mob",
        "mobile",
        "mobile no",
        "ph",
        "phone",
        "tel",
        "whatsapp",
        "फोन",
        "मोबाइल"
      ],
      "priority": 8,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "EMAIL",
      "label": "Email address",
      "description": "RFC-style email address.",
      "patterns": [
        {
          "id": "email",
          "regex": "(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\\.[A-Za-z]{2,24}(?![A-Za-z0-9_-])(?!\\.[A-Za-z0-9])"
        }
      ],
      "validator": null,
      "base_score": 95,
      "context_boost": 5,
      "requires_context": false,
      "canonical": "lower",
      "partial": {
        "style": "email"
      },
      "context": [
        "e-mail",
        "email",
        "mail",
        "ईमेल"
      ],
      "priority": 9,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "CREDIT_CARD",
      "label": "Payment card number",
      "description": "13 to 19 digits with a known card prefix and a Luhn checksum.",
      "patterns": [
        {
          "id": "card",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[0-9](?:[ \\u00A0-]?[0-9]){12,18}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": "card",
      "base_score": 80,
      "context_boost": 20,
      "requires_context": false,
      "canonical": "digits",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "amex",
        "card",
        "card no",
        "cc",
        "credit card",
        "debit card",
        "mastercard",
        "rupay",
        "visa"
      ],
      "priority": 10,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "VOTER_ID",
      "label": "Voter ID (EPIC)",
      "description": "3 letters + 7 digits; needs voter or EPIC context.",
      "patterns": [
        {
          "id": "epic",
          "regex": "(?<![A-Za-z0-9])[A-Za-z]{3}[0-9]{7}(?![A-Za-z0-9])"
        }
      ],
      "validator": "upper_or_context",
      "base_score": 40,
      "context_boost": 50,
      "requires_context": true,
      "canonical": "upper",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "election",
        "electoral",
        "epic",
        "epic no",
        "voter",
        "voter id",
        "मतदाता",
        "वोटर"
      ],
      "priority": 11,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "PASSPORT",
      "label": "Indian passport number",
      "description": "1 letter + 7 digits; needs passport context.",
      "patterns": [
        {
          "id": "passport_in",
          "regex": "(?<![A-Za-z0-9])[A-PR-WYa-pr-wy][1-9][0-9][ \\u00A0]?[0-9]{4}[1-9](?![A-Za-z0-9])"
        }
      ],
      "validator": "upper_or_context",
      "base_score": 40,
      "context_boost": 50,
      "requires_context": true,
      "canonical": "upper_alnum",
      "partial": {
        "style": "last_n",
        "keep": 3
      },
      "context": [
        "passport",
        "passport no",
        "travel document",
        "पासपोर्ट"
      ],
      "priority": 12,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "DRIVING_LICENCE",
      "label": "Driving licence number",
      "description": "State code, RTO code, year of issue and 7-digit serial.",
      "patterns": [
        {
          "id": "dl",
          "regex": "(?<![A-Za-z0-9])([A-Za-z]{2})[ \\u00A0-]?([0-9]{2})[ \\u00A0-]?((?:19|20)[0-9]{2})[ \\u00A0-]?([0-9]{7})(?![A-Za-z0-9])"
        }
      ],
      "validator": "driving_licence",
      "base_score": 60,
      "context_boost": 35,
      "requires_context": false,
      "canonical": "upper_alnum",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "dl",
        "dl no",
        "driving licence",
        "driving license",
        "licence",
        "license",
        "ड्राइविंग"
      ],
      "priority": 13,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "VEHICLE_REG",
      "label": "Vehicle registration number",
      "description": "State code, RTO code, series and number, or the BH series.",
      "patterns": [
        {
          "id": "vehicle",
          "regex": "(?<![A-Za-z0-9])([A-Za-z]{2})[ \\u00A0-]?([0-9]{1,2})[ \\u00A0-]?([A-Za-z]{1,3})[ \\u00A0-]?([0-9]{4})(?![A-Za-z0-9])"
        },
        {
          "id": "vehicle_bh",
          "regex": "(?<![A-Za-z0-9])[0-9]{2}[ \\u00A0-]?[Bb][Hh][ \\u00A0-]?[0-9]{4}[ \\u00A0-]?[A-Za-z]{1,2}(?![A-Za-z0-9])",
          "base_score": 80
        }
      ],
      "validator": "vehicle",
      "base_score": 55,
      "context_boost": 35,
      "requires_context": false,
      "canonical": "upper_alnum",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "bike",
        "car",
        "number plate",
        "rc",
        "reg no",
        "registration",
        "scooter",
        "vehicle",
        "vehicle no",
        "गाड़ी"
      ],
      "priority": 14,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "PIN_CODE",
      "label": "PIN code",
      "description": "6-digit postal code; only with address context.",
      "patterns": [
        {
          "id": "pincode",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[1-9][0-9]{2}[ \\u00A0]?[0-9]{3}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": null,
      "base_score": 35,
      "context_boost": 55,
      "requires_context": true,
      "canonical": "digits",
      "partial": {
        "style": "none"
      },
      "context": [
        "address",
        "ahmedabad",
        "bangalore",
        "bengaluru",
        "chennai",
        "colony",
        "delhi",
        "dist",
        "district",
        "flat",
        "floor",
        "hyderabad",
        "jaipur",
        "kolkata",
        "lucknow",
        "marg",
        "mumbai",
        "nagar",
        "pin",
        "pin code",
        "pincode",
        "post",
        "postal",
        "pune",
        "road",
        "sector",
        "state",
        "taluka",
        "tehsil",
        "village",
        "zip",
        "पिन"
      ],
      "priority": 15,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "UAN",
      "label": "EPFO UAN",
      "description": "12-digit Universal Account Number; needs UAN or PF context.",
      "patterns": [
        {
          "id": "uan",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[0-9]{12}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        }
      ],
      "validator": null,
      "base_score": 40,
      "context_boost": 55,
      "requires_context": true,
      "canonical": "digits",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "epf",
        "epfo",
        "pf no",
        "provident fund",
        "uan",
        "universal account number"
      ],
      "priority": 16,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "ABHA",
      "label": "ABHA health ID",
      "description": "14-digit ABHA number (needs context) or an @abdm ABHA address.",
      "patterns": [
        {
          "id": "abha_number",
          "regex": "(?<![A-Za-z0-9])(?<![0-9][ \\u00A0-])[0-9]{2}[ \\u00A0-]?[0-9]{4}[ \\u00A0-]?[0-9]{4}[ \\u00A0-]?[0-9]{4}(?![A-Za-z0-9])(?![ \\u00A0-][0-9])"
        },
        {
          "id": "abha_address",
          "regex": "(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._]{2,31}@(?:abdm|sbx)(?![A-Za-z0-9_-])(?!\\.[A-Za-z0-9])",
          "base_score": 90,
          "requires_context": false
        }
      ],
      "validator": null,
      "base_score": 40,
      "context_boost": 55,
      "requires_context": true,
      "canonical": "lower",
      "partial": {
        "style": "last_n",
        "keep": 4
      },
      "context": [
        "abdm",
        "abha",
        "abha number",
        "health account",
        "health id",
        "ndhm",
        "आभा"
      ],
      "priority": 17,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "PERSON",
      "label": "Person name",
      "description": "Names anchored by an Indian form label, honorific or relation marker (S/O, D/O, W/O). Rule-based; plug in an NER backend for free-text names.",
      "patterns": [
        {
          "id": "person_label",
          "regex": "(?<![A-Za-z])(?:(?:Account|ACCOUNT|account)[ \\u00A0](?:Holder|HOLDER|holder)[ \\u00A0](?:Name|NAME|name)|(?:Beneficiary|BENEFICIARY|beneficiary)[ \\u00A0](?:Name|NAME|name)|(?:Account|ACCOUNT|account)[ \\u00A0](?:Holder|HOLDER|holder)|(?:Applicant|APPLICANT|applicant)[ \\u00A0](?:Name|NAME|name)|(?:Husband's|HUSBAND'S|husband's)[ \\u00A0](?:Name|NAME|name)|(?:Candidate|CANDIDATE|candidate)[ \\u00A0](?:Name|NAME|name)|(?:Customer|CUSTOMER|customer)[ \\u00A0](?:Name|NAME|name)|(?:Employee|EMPLOYEE|employee)[ \\u00A0](?:Name|NAME|name)|(?:Father's|FATHER'S|father's)[ \\u00A0](?:Name|NAME|name)|(?:Mother's|MOTHER'S|mother's)[ \\u00A0](?:Name|NAME|name)|(?:Guardian|GUARDIAN|guardian)[ \\u00A0](?:Name|NAME|name)|(?:Borrower|BORROWER|borrower)[ \\u00A0](?:Name|NAME|name)|(?:Fathers|FATHERS|fathers)[ \\u00A0](?:Name|NAME|name)|(?:Nominee|NOMINEE|nominee)[ \\u00A0](?:Name|NAME|name)|(?:Patient|PATIENT|patient)[ \\u00A0](?:Name|NAME|name)|(?:Insured|INSURED|insured)[ \\u00A0](?:Name|NAME|name)|(?:Holder|HOLDER|holder)[ \\u00A0](?:Name|NAME|name)|(?:Beneficiary|BENEFICIARY|beneficiary)|(?:Father|FATHER|father)[ \\u00A0](?:Name|NAME|name)|(?:Mother|MOTHER|mother)[ \\u00A0](?:Name|NAME|name)|(?:Spouse|SPOUSE|spouse)[ \\u00A0](?:Name|NAME|name)|(?:Client|CLIENT|client)[ \\u00A0](?:Name|NAME|name)|(?:Payee|PAYEE|payee)[ \\u00A0](?:Name|NAME|name)|(?:Full|FULL|full)[ \\u00A0](?:Name|NAME|name)|(?:Applicant|APPLICANT|applicant)|(?:Nominee|NOMINEE|nominee)|(?:Payee|PAYEE|payee)|(?:Name|NAME|name))[ \\u00A0]*[:\\-][ \\u00A0]*([A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)(?:[ \\u00A0][A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)){0,4})(?![A-Za-z'/-])(?!\\.[A-Za-z])",
          "group": 1
        },
        {
          "id": "person_honorific",
          "regex": "(?<![A-Za-z])(?:Mr|Mrs|Ms|Miss|Mx|Dr|Shri|Shree|Smt|Sri|Kumari|Kum|Late|Prof|Adv|MR|MRS|MS|DR|SHRI|SMT)\\.?[ \\u00A0]+([A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)(?:[ \\u00A0][A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)){0,4})(?![A-Za-z'/-])(?!\\.[A-Za-z])",
          "group": 1,
          "base_score": 75
        },
        {
          "id": "person_before_relation",
          "regex": "(?<![A-Za-z0-9])(?!(?:Applicant|Deponent|Borrower|Co-Borrower|Guarantor|Nominee|Patient|Customer|Employee|Tenant|Landlord|Owner|Holder|Insured|Proposer|Member|Student|Candidate|Witness|Accused|Plaintiff|Defendant|Petitioner|Respondent|Mr|Mrs|Ms|Shri|Smt|Kumari|Dr|Sri|I|We|Name|APPLICANT|DEPONENT|BORROWER|CO-BORROWER|GUARANTOR|NOMINEE|PATIENT|CUSTOMER|EMPLOYEE|TENANT|LANDLORD|OWNER|HOLDER|INSURED|PROPOSER|MEMBER|STUDENT|CANDIDATE|WITNESS|ACCUSED|PLAINTIFF|DEFENDANT|PETITIONER|RESPONDENT|MR|MRS|MS|SHRI|SMT|KUMARI|DR|SRI|I|WE|NAME)(?![A-Za-z]))([A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)(?:[ \\u00A0][A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)){0,4})(?=[ \\u00A0]+(?:S/O|D/O|W/O|C/O|H/O|S/o|D/o|W/o|C/o|H/o|s/o|d/o|w/o|c/o|h/o|Son of|Daughter of|Wife of|Husband of|SON OF|DAUGHTER OF|WIFE OF)(?![A-Za-z]))",
          "group": 1
        },
        {
          "id": "person_relation",
          "regex": "(?<![A-Za-z])(?:S/O|D/O|W/O|C/O|H/O|S/o|D/o|W/o|C/o|H/o|s/o|d/o|w/o|c/o|h/o|Son of|Daughter of|Wife of|Husband of|SON OF|DAUGHTER OF|WIFE OF)[ \\u00A0]*[:.\\-]?[ \\u00A0]*([A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)(?:[ \\u00A0][A-Z](?:\\.(?:[A-Z]\\.)*|[A-Za-z']*)){0,4})(?![A-Za-z'/-])(?!\\.[A-Za-z])",
          "group": 1
        },
        {
          "id": "person_label_hi",
          "regex": "(?:नाम|पिता का नाम|माता का नाम)[ \\u00A0]*[:\\-][ \\u00A0]*([ऀ-ॿ]+(?:[ \\u00A0][ऀ-ॿ]+){0,3})",
          "group": 1
        }
      ],
      "validator": "person",
      "base_score": 85,
      "context_boost": 0,
      "requires_context": false,
      "canonical": "name",
      "partial": {
        "style": "name"
      },
      "context": [],
      "priority": 18,
      "window_before": null,
      "window_after": null
    },
    {
      "type": "ADDRESS",
      "label": "Postal address",
      "description": "Address text after an address label, to the end of the line.",
      "patterns": [
        {
          "id": "address_label",
          "flags": "i",
          "regex": "(?<![A-Za-z])(?<!e-mail )(?<!email )(?<!mail )(?<!ip )(?<!mac )(?<!web )(?<!wallet )(?<!server )(?<!contract )(?:Address|Addr|Residential Address|Permanent Address|Present Address|Current Address|Correspondence Address|Communication Address|Billing Address|Shipping Address|Delivery Address|Ship To|Bill To|पता)[ \\u00A0]*[:\\-][ \\u00A0]*([^\\n\\r]{8,240}?)(?=[ \\u00A0]*(?:\\r?\\n|$))",
          "group": 1
        }
      ],
      "validator": null,
      "base_score": 80,
      "context_boost": 0,
      "requires_context": false,
      "canonical": "trim",
      "partial": {
        "style": "none"
      },
      "context": [],
      "priority": 19,
      "window_before": null,
      "window_after": null
    }
  ]
};
