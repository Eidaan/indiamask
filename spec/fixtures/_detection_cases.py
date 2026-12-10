import json
C = []
def c(id, text, *exp, note=""):
    C.append({"id": id, "text": text, "expected": [{"type": t, "text": v} for t, v in exp], **({"note": note} if note else {})})
# Aadhaar
c("aadhaar_spaced", "My Aadhaar is 2345 6789 0124.", ("AADHAAR", "2345 6789 0124"))
c("aadhaar_plain_no_context", "ref 499118665246 done", ("AADHAAR", "499118665246"))
c("aadhaar_hyphen", "UID: 8765-4321-0988", ("AADHAAR", "8765-4321-0988"))
c("aadhaar_nbsp", "aadhar 6123 4567 8904", ("AADHAAR", "6123 4567 8904"))
c("aadhaar_devanagari_digits", "आधार २३४५ ६७८९ ०१२४ है", ("AADHAAR", "२३४५ ६७८९ ०१२४"))
c("aadhaar_zero_width", "Aadhaar 2345​6789​0124", ("AADHAAR", "2345​6789​0124"), note="zero-width chars must not hide a number")
c("aadhaar_bad_checksum", "Aadhaar 2345 6789 0123", note="fails Verhoeff")
c("aadhaar_starts_with_1", "Aadhaar 1234 1234 1234", note="valid Verhoeff but first digit 1")
c("aadhaar_mixed_separators", "2345 6789-0124", note="separators must match")
c("aadhaar_inside_longer_number", "txn 92345678901245 ok")
c("aadhaar_inside_card_group", "4111 2345 6789 0124 5")
# VID
c("vid_with_context", "Aadhaar VID: 9123 4567 8901 2346", ("AADHAAR_VID", "9123 4567 8901 2346"))
c("vid_without_context", "code 9123 4567 8901 2346", note="VID needs context")
# PAN
c("pan_upper", "PAN ABCPE1234F", ("PAN", "ABCPE1234F"))
c("pan_no_context", "ref ABCPE1234F.", ("PAN", "ABCPE1234F"))
c("pan_bad_holder_type", "code ABCXE1234F", note="4th letter X is not a holder type")
c("pan_lower_no_context", "code abcpe1234f", note="lowercase needs context")
c("pan_lower_with_context", "my pan card abcpe1234f", ("PAN", "abcpe1234f"))
c("pan_embedded_in_word", "XABCPE1234FX")
# TAN
c("tan_with_context", "TAN of the Deductor: MUMA12345B", ("TAN", "MUMA12345B"))
c("tan_without_context", "id MUMA12345B")
# GSTIN
c("gstin_valid", "GSTIN 27AAPFU0939F1ZV", ("GSTIN", "27AAPFU0939F1ZV"))
c("gstin_valid_no_context", "Supplier 29AAGCB7383J1Z4, Bengaluru", ("GSTIN", "29AAGCB7383J1Z4"))
c("gstin_bad_check", "GSTIN 27AAPFU0939F1ZX")
c("gstin_bad_state", "GSTIN 45AAPFU0939F1ZV")
c("gstin_two", "Buyer 07AAACR5055K1Z9 Seller 33AABCT1332L1ZL", ("GSTIN", "07AAACR5055K1Z9"), ("GSTIN", "33AABCT1332L1ZL"))
# IFSC
c("ifsc_known", "IFSC: SBIN0001234", ("IFSC", "SBIN0001234"))
c("ifsc_known_no_context", "branch HDFC0000240 Andheri", ("IFSC", "HDFC0000240"))
c("ifsc_unknown_with_context", "IFSC code ZZZZ0A1B2C3", ("IFSC", "ZZZZ0A1B2C3"))
c("ifsc_unknown_no_context", "sku ZZZZ0A1B2C3")
# Bank account
c("bank_account_context", "A/c No: 50100123456789", ("BANK_ACCOUNT", "50100123456789"))
c("bank_account_with_ifsc", "Account 1234567890123 IFSC ICIC0001234", ("BANK_ACCOUNT", "1234567890123"), ("IFSC", "ICIC0001234"))
c("bank_account_grouped", "account number 3021 4567 8901 23", ("BANK_ACCOUNT", "3021 4567 8901 23"))
c("bank_account_no_context", "Order 50100123456789 shipped")
c("bank_account_hinglish", "mera khata 001234567890 hai", ("BANK_ACCOUNT", "001234567890"))
# UPI
c("upi_known_psp", "pay to eidaan.k@okaxis", ("UPI_ID", "eidaan.k@okaxis"))
c("upi_phone_handle", "9876543210@ybl pe bhej do", ("UPI_ID", "9876543210@ybl"))
c("upi_trailing_period", "UPI: shop@paytm.", ("UPI_ID", "shop@paytm"))
c("upi_unknown_psp_context", "UPI id: mansi@newbank", ("UPI_ID", "mansi@newbank"))
c("upi_unknown_psp_no_context", "handle mansi@newbank")
c("upi_not_email", "mail eidaan@okaxis.com", ("EMAIL", "eidaan@okaxis.com"))
# Phone
c("phone_plain", "call 9876543210", ("PHONE", "9876543210"))
c("phone_plus91", "Mobile: +91 98765 43210", ("PHONE", "+91 98765 43210"))
c("phone_0091", "0091-9876543210", ("PHONE", "0091-9876543210"))
c("phone_zero_prefix", "ph 09876543210", ("PHONE", "09876543210"))
c("phone_3_3_4", "WhatsApp 987 654 3210", ("PHONE", "987 654 3210"))
c("phone_starts_5", "call 5876543210")
c("phone_repeated", "dial 9999999999")
c("phone_in_longer_number", "id 198765432101")
# Email
c("email", "write to eidaan.sharma@example.co.in.", ("EMAIL", "eidaan.sharma@example.co.in"))
c("email_plus", "a.b+tag@mail.example.org", ("EMAIL", "a.b+tag@mail.example.org"))
# Cards
c("card_visa", "Card 4111 1111 1111 1111", ("CREDIT_CARD", "4111 1111 1111 1111"))
c("card_rupay", "RuPay 6521 5000 0000 0006", ("CREDIT_CARD", "6521 5000 0000 0006"))
c("card_amex", "amex 378282246310005", ("CREDIT_CARD", "378282246310005"))
c("card_bad_luhn", "card 4111 1111 1111 1112")
c("card_bad_iin", "card 1111 1111 1111 1117")
# Voter, passport
c("voter_context", "Voter ID: ABC1234567", ("VOTER_ID", "ABC1234567"))
c("voter_no_context", "code ABC1234567")
c("passport_context", "Passport No. J8369854", ("PASSPORT", "J8369854"))
c("passport_no_context", "ref J8369854")
c("passport_bad_letter", "passport Q8369854")
# DL, vehicle
c("dl_spaced", "DL No: MH12 20110012345", ("DRIVING_LICENCE", "MH12 20110012345"))
c("dl_hyphen", "licence DL-0420110149646", ("DRIVING_LICENCE", "DL-0420110149646"))
c("dl_bad_state", "XX12 20110012345")
c("vehicle", "Car MH 02 AB 1234 parked", ("VEHICLE_REG", "MH 02 AB 1234"))
c("vehicle_compact", "vehicle KA05MN4321", ("VEHICLE_REG", "KA05MN4321"))
c("vehicle_bh", "new car 22 BH 1234 AB", ("VEHICLE_REG", "22 BH 1234 AB"))
c("vehicle_bad_state", "model ZZ 02 AB 1234")
# PIN
c("pin_with_context", "Andheri East, Mumbai 400069", ("PIN_CODE", "400069"))
c("pin_label", "PIN: 110 001", ("PIN_CODE", "110 001"))
c("pin_no_context", "qty 400069 units")
# UAN, ABHA
c("uan", "UAN: 100123456789", ("UAN", "100123456789"))
c("uan_no_context_not_aadhaar", "id 100123456789", note="starts with 1, not an Aadhaar")
c("abha_number", "ABHA number 91-1234-5678-9012", ("ABHA", "91-1234-5678-9012"))
c("abha_address", "ABHA address eidaan.k@abdm", ("ABHA", "eidaan.k@abdm"))
# Names and addresses
c("name_label", "Name: Mansi K Sharma D/o Eidaan Ansari", ("PERSON", "Mansi K Sharma"), ("PERSON", "Eidaan Ansari"))
c("name_caps", "NAME: MANSI SHARMA\nFather's Name: RAM PRASAD", ("PERSON", "MANSI SHARMA"), ("PERSON", "RAM PRASAD"))
c("name_honorific", "Please call Mr. R. K. Iyer today", ("PERSON", "R. K. Iyer"))
c("name_honorific_road", "Office on Dr. Ambedkar Road", note="road names are not people")
c("name_sentence_end", "Attending: Dr. Eidaan Gupta. Aadhaar VID was used.", ("PERSON", "Eidaan Gupta"), note="a full stop ends a name")
c("name_before_relation", "Applicant Mansi Sharma D/o Eidaan Ansari has signed.", ("PERSON", "Mansi Sharma"), ("PERSON", "Eidaan Ansari"))
c("name_initials_joined", "Contact Mr. R.K. Iyer for keys", ("PERSON", "R.K. Iyer"))
c("name_hindi", "नाम: रमेश कुमार", ("PERSON", "रमेश कुमार"))
c("name_na", "Nominee Name: NA")
c("address", "Address: Flat 12, Shanti Nagar, Andheri East, Mumbai 400069\nPhone: 9876543210",
  ("ADDRESS", "Flat 12, Shanti Nagar, Andheri East, Mumbai 400069"), ("PHONE", "9876543210"))
c("address_lowercase_label", 'address: 12 "Lake" Road, Mumbai 400001', ("ADDRESS", '12 "Lake" Road, Mumbai 400001'))
c("address_email_label", "Email Address: mansi.sharma@example.com", ("EMAIL", "mansi.sharma@example.com"), note="an email address is not a postal address")
c("address_ip_label", "IP address: 10.20.30.40 on eth0", note="network addresses are not postal addresses")
c("phone_glued_91_no_context", "Reference 918788524316 could not be matched", note="91 glued to 10 digits needs phone context")
c("phone_glued_91_context", "mobile 918788524316", ("PHONE", "918788524316"))
c("aadhaar_or_phone_with_phone_context", "mobile 918765432103", ("PHONE", "918765432103"), note="valid Aadhaar checksum, but 91 plus a mobile number and phone context")
c("aadhaar_or_phone_with_aadhaar_context", "Aadhaar 918765432103", ("AADHAAR", "918765432103"))
c("aadhaar_or_phone_no_context", "ref 918765432103", ("AADHAAR", "918765432103"), note="masked either way")
# Mixed
c("mixed_hinglish", "Bhai mera PAN ABCPE1234F hai aur UPI eidaan@ybl, number 98765 43210 pe call karo",
  ("PAN", "ABCPE1234F"), ("UPI_ID", "eidaan@ybl"), ("PHONE", "98765 43210"))
c("no_pii", "The meeting is on 12/10/2026 at 10:30 for 2 hours, budget 1500000 INR.")
c("invoice_numbers", "Invoice INV-2026-000123, PO 4500012345, amount 123456.78")
c("emoji_offsets", "🙂 PAN ABCPE1234F 🙂", ("PAN", "ABCPE1234F"))
with open("detection.jsonl", "w", encoding="utf-8") as f:
    for x in C:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(len(C))
