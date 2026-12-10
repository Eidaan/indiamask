import sys, json
sys.path.insert(0, 'src')
from indimask import Masker, Policy, Vault, unmask, StreamUnmasker
T = "Name: Eidaan Ansari, Aadhaar 2345 6789 0124 / 234567890124, PAN ABCPE1234F, UPI eidaan.k@okaxis, mail eidaan@example.com, call +91 98765 43210"
cases = []
def m(id, text, policy, hash_key=None, note=""):
    r = Masker(Policy.from_dict(policy), hash_key=hash_key).mask(text)
    cases.append({"id": id, "text": text, "policy": policy, **({"hash_key": hash_key} if hash_key else {}),
                  "expected_text": r.text, "expected_counts": r.counts(), **({"note": note} if note else {})})
m("token_default", T, {})
m("redact", T, {"preset": "strict"})
m("partial", T, {"preset": "display"})
m("hash", T, {"preset": "logs"}, hash_key="test-key-not-secret")
m("hash_unicode_key", "PAN ABCPE1234F", {"default_action": "hash"}, hash_key="कुंजी-key")
m("per_entity_actions", T, {"entities": {"PAN": "allow", "PHONE": "partial", "EMAIL": {"action": "redact"}, "PERSON": {"enabled": False}}})
m("allow_values", "Our GSTIN 27AAPFU0939F1ZV, vendor 29AAGCB7383J1Z4", {"allow_values": ["27aapfu0939f1zv"]})
m("token_collision", "literal [AADHAAR_1] and 2345 6789 0124", {}, note="token must skip text already in the input")
m("same_value_same_token", "9876543210, +91 98765 43210 and 09876543210", {})
m("custom_recognizer", "Employee EMP-004521 and PAN ABCPE1234F", {"custom": [{"type": "EMPLOYEE_ID", "pattern": "EMP-[0-9]{6}", "score": 0.9}], "entities": {"EMPLOYEE_ID": "redact"}})
m("min_score_high", "ref 9876543210 and PAN ABCPE1234F", {"min_score": 0.9}, note="bare phone scores 0.6")
m("zero_width_masked", "Aadhaar 2345​6789​0124 end", {})
m("emoji", "🙂 PAN ABCPE1234F 🙂 eidaan@ybl", {})
with open('../spec/fixtures/masking.jsonl', 'w', encoding='utf-8') as f:
    for c in cases: f.write(json.dumps(c, ensure_ascii=False) + "\n")
# unmask cases (vault built from masking T with default policy)
r = Masker().mask(T)
U = []
def u(id, text, lenient=True):
    U.append({"id": id, "text": text, "lenient": lenient, "expected": unmask(text, r.vault, lenient=lenient)})
u("exact", "Sure [PERSON_1], your PAN [PAN_1] and Aadhaar [AADHAAR_1] are noted.")
u("lenient_case_space", "[ pan_1 ] and [Aadhaar_1]")
u("lenient_bare", "PAN_1 linked to UPI_ID_1; PAN_10 unknown; XPAN_1 not a token")
u("strict_ignores_bare", "PAN_1 and [PAN_1]", lenient=False)
u("unknown_token", "[PAN_7] stays")
S = []
def s(id, chunks):
    su = StreamUnmasker(r.vault); out = "".join(su.feed(ch) for ch in chunks) + su.flush()
    S.append({"id": id, "chunks": chunks, "expected": out})
s("split_bracket", ["PAN is [PA", "N_1", "]. Aadhaar [AADHAAR_", "1]"])
s("split_bare", ["linked to UPI_", "ID_1 ok"])
s("char_by_char", list("Hi [PERSON_1], mail [EMAIL_1]."))
json.dump({"source_text": T, "unmask": U, "stream": S}, open('../spec/fixtures/unmask.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(cases), len(U), len(S))
