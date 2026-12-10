# Entity types

Generated from `spec/entities.json` by `spec/_docs.py`. Do not edit by hand.

Scores are points out of 100: a match starts at the base score, gains the context boost when one of
the context words appears nearby, and is kept when it reaches `min_score`
(default 50). Types marked *needs context* are only reported when a context word is present.

| Type | What it is | Checked by | Base | Context boost | `display` preset |
|---|---|---|---|---|---|
| `AADHAAR` | Aadhaar number: 12-digit UIDAI number, first digit 2-9, Verhoeff checksum. | aadhaar | 75 | +25 | last 4 visible |
| `AADHAAR_VID` | Aadhaar Virtual ID: 16-digit Aadhaar VID with Verhoeff checksum; needs VID context. *(needs context)* | aadhaar_vid | 40 | +55 | last 4 visible |
| `PAN` | PAN: Income-tax PAN: 5 letters, 4 digits, 1 letter; 4th letter is the holder type. | upper_or_context | 85 | +15 | last 4 visible |
| `TAN` | TAN: Tax deduction account number: 4 letters, 5 digits, 1 letter; needs context. *(needs context)* | upper_or_context | 40 | +50 | last 4 visible |
| `GSTIN` | GSTIN: 15-character GST number: state code, PAN, entity, Z, mod-36 check character. | gstin | 95 | +5 | last 4 visible |
| `IFSC` | IFSC code: Bank branch code: 4 letters, 0, 6 alphanumerics. Known bank prefixes score higher. | ifsc | 45 | +35 | fully hidden |
| `BANK_ACCOUNT` | Bank account number: 9 to 18 digits; only with account context nearby. *(needs context)* | bank_account | 40 | +55 | last 4 visible |
| `UPI_ID` | UPI ID (VPA): handle@psp. Known PSP handles are detected alone; others need UPI context. | upi | 40 | +30 | first letter + domain |
| `PHONE` | Indian mobile number: 10-digit mobile starting 6-9, optional +91, 0091, 91 or 0 prefix. | phone | 60 | +30 | last 4 visible |
| `EMAIL` | Email address: RFC-style email address. | pattern only | 95 | +5 | first letter + domain |
| `CREDIT_CARD` | Payment card number: 13 to 19 digits with a known card prefix and a Luhn checksum. | card | 80 | +20 | last 4 visible |
| `VOTER_ID` | Voter ID (EPIC): 3 letters + 7 digits; needs voter or EPIC context. *(needs context)* | upper_or_context | 40 | +50 | last 4 visible |
| `PASSPORT` | Indian passport number: 1 letter + 7 digits; needs passport context. *(needs context)* | upper_or_context | 40 | +50 | last 3 visible |
| `DRIVING_LICENCE` | Driving licence number: State code, RTO code, year of issue and 7-digit serial. | driving_licence | 60 | +35 | last 4 visible |
| `VEHICLE_REG` | Vehicle registration number: State code, RTO code, series and number, or the BH series. | vehicle | 55 | +35 | last 4 visible |
| `PIN_CODE` | PIN code: 6-digit postal code; only with address context. *(needs context)* | pattern only | 35 | +55 | fully hidden |
| `UAN` | EPFO UAN: 12-digit Universal Account Number; needs UAN or PF context. *(needs context)* | pattern only | 40 | +55 | last 4 visible |
| `ABHA` | ABHA health ID: 14-digit ABHA number (needs context) or an @abdm ABHA address. *(needs context)* | pattern only | 40 | +55 | last 4 visible |
| `PERSON` | Person name: Names anchored by an Indian form label, honorific or relation marker (S/O, D/O, W/O). Rule-based; plug in an NER backend for free-text names. | person | 85 | +0 | initials |
| `ADDRESS` | Postal address: Address text after an address label, to the end of the line. | pattern only | 80 | +0 | fully hidden |

## Context words

- **AADHAAR**: `aadhaar`, `aadhaar no`, `aadhar`, `adhaar`, `adhar`, `e-aadhaar`, `kyc`, `uid`, `uidai`, `आधार`
- **AADHAAR_VID**: `aadhaar vid`, `vid`, `virtual id`, `virtual-id`
- **PAN**: `income tax`, `pan`, `pan card`, `pan no`, `permanent account number`, `पैन`
- **TAN**: `deductor`, `tan`, `tan no`, `tan of the deductor`, `tds`
- **GSTIN**: `gst`, `gst no`, `gstin`, `gstn`, `जीएसटी`
- **IFSC**: `branch code`, `ifsc`, `ifsc code`, `imps`, `neft`, `rtgs`
- **BANK_ACCOUNT**: `a/c`, `a/c no`, `ac no`, `acc no`, `account`, `account no`, `account number`, `acct`, `bank`, `beneficiary`, `credit to`, `current account` and 5 more
- **UPI_ID**: `bhim`, `google pay`, `gpay`, `pay to`, `paytm`, `phonepe`, `upi`, `upi id`, `vpa`, `यूपीआई`
- **PHONE**: `call`, `cell`, `contact`, `contact no`, `mob`, `mobile`, `mobile no`, `ph`, `phone`, `tel`, `whatsapp`, `फोन` and 1 more
- **EMAIL**: `e-mail`, `email`, `mail`, `ईमेल`
- **CREDIT_CARD**: `amex`, `card`, `card no`, `cc`, `credit card`, `debit card`, `mastercard`, `rupay`, `visa`
- **VOTER_ID**: `election`, `electoral`, `epic`, `epic no`, `voter`, `voter id`, `मतदाता`, `वोटर`
- **PASSPORT**: `passport`, `passport no`, `travel document`, `पासपोर्ट`
- **DRIVING_LICENCE**: `dl`, `dl no`, `driving licence`, `driving license`, `licence`, `license`, `ड्राइविंग`
- **VEHICLE_REG**: `bike`, `car`, `number plate`, `rc`, `reg no`, `registration`, `scooter`, `vehicle`, `vehicle no`, `गाड़ी`
- **PIN_CODE**: `address`, `ahmedabad`, `bangalore`, `bengaluru`, `chennai`, `colony`, `delhi`, `dist`, `district`, `flat`, `floor`, `hyderabad` and 20 more
- **UAN**: `epf`, `epfo`, `pf no`, `provident fund`, `uan`, `universal account number`
- **ABHA**: `abdm`, `abha`, `abha number`, `health account`, `health id`, `ndhm`, `आभा`
