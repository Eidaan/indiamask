/**
 * Checksum and structure validators. Each returns `null` to reject a match or an integer
 * score adjustment (0-100 scale). Results match the Python package exactly.
 */
export type Lists = Record<string, ReadonlySet<string>>;
export type Validator = (value: string, lists: Lists) => number | null;

const D = [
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
] as const;
const P = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
  [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
  [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
  [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
  [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
  [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
  [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
  [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
] as const;
const INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9] as const;
const B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const EMPTY: ReadonlySet<string> = new Set();

const at = <T>(arr: readonly T[], i: number): T => arr[i] as T;

export const digitsOf = (v: string): string => v.replace(/[^0-9]/g, "");
export const alnumUpper = (v: string): string => v.toUpperCase().replace(/[^A-Z0-9]/g, "");
const distinct = (s: string): number => new Set(s).size;

export function verhoeffOk(digits: string): boolean {
  let c = 0;
  const n = digits.length;
  for (let i = 0; i < n; i++) {
    const d = digits.charCodeAt(n - 1 - i) - 48;
    c = at(at(D, c), at(at(P, i % 8), d));
  }
  return c === 0;
}

export function verhoeffCheckDigit(digits: string): string {
  let c = 0;
  const n = digits.length;
  for (let i = 0; i < n; i++) {
    const d = digits.charCodeAt(n - 1 - i) - 48;
    c = at(at(D, c), at(at(P, (i + 1) % 8), d));
  }
  return String(at(INV, c));
}

export function luhnOk(digits: string): boolean {
  let total = 0;
  const n = digits.length;
  for (let i = 0; i < n; i++) {
    let d = digits.charCodeAt(n - 1 - i) - 48;
    if (i % 2 === 1) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    total += d;
  }
  return total % 10 === 0;
}

export function gstinCheckChar(first14: string): string {
  let total = 0;
  const s = first14.toUpperCase();
  for (let i = 0; i < s.length; i++) {
    const product = B36.indexOf(s[i] as string) * (i % 2 === 0 ? 1 : 2);
    total += Math.floor(product / 36) + (product % 36);
  }
  return B36[(36 - (total % 36)) % 36] as string;
}

const casePenalty = (v: string): number => (v === v.toUpperCase() ? 0 : -40);
const list = (lists: Lists, name: string): ReadonlySet<string> => lists[name] ?? EMPTY;

function aadhaar(v: string): number | null {
  const d = digitsOf(v);
  if (d.length !== 12 || d[0] === "0" || d[0] === "1" || distinct(d) === 1 || !verhoeffOk(d)) return null;
  // also reads as +91 and a mobile number; let phone context decide
  if (d.startsWith("91") && "6789".includes(d[2] as string) && v.trim().length === 12) return -20;
  return 0;
}

function aadhaarVid(v: string): number | null {
  const d = digitsOf(v);
  if (d.length !== 16 || distinct(d) === 1 || !verhoeffOk(d)) return null;
  return 0;
}

function gstin(v: string, lists: Lists): number | null {
  const g = v.toUpperCase();
  if (g.length !== 15 || !list(lists, "gst_state_codes").has(g.slice(0, 2))) return null;
  if (!list(lists, "pan_holder_types").has(g[5] as string)) return null;
  for (const ch of g) if (!B36.includes(ch)) return null;
  if (gstinCheckChar(g.slice(0, 14)) !== g[14]) return null;
  return Math.floor(casePenalty(v) / 2);
}

function ifsc(v: string, lists: Lists): number | null {
  const bonus = list(lists, "ifsc_bank_codes").has(v.slice(0, 4).toUpperCase()) ? 40 : 0;
  return bonus + casePenalty(v);
}

function bankAccount(v: string): number | null {
  const d = digitsOf(v);
  if (d.length < 9 || d.length > 18 || distinct(d) === 1) return null;
  return 0;
}

function upi(v: string, lists: Lists): number | null {
  const at_ = v.lastIndexOf("@");
  const handle = v.slice(0, Math.max(0, at_));
  const psp = v.slice(at_ + 1).toLowerCase();
  if (psp === "abdm" || psp === "sbx" || !handle) return null;
  return list(lists, "upi_psp_handles").has(psp) ? 45 : 0;
}

function phone(v: string): number | null {
  let d = digitsOf(v);
  let prefixed = true;
  if (d.length === 14 && d.startsWith("0091")) d = d.slice(4);
  else if (d.length === 12 && d.startsWith("91")) d = d.slice(2);
  else if (d.length === 11 && d.startsWith("0")) d = d.slice(1);
  else prefixed = v.trimStart().startsWith("+");
  if (d.length !== 10 || !"6789".includes(d[0] as string) || distinct(d) <= 2) return null;
  const t = v.trim();
  // "91" glued to 10 digits looks like any 12-digit reference; needs context
  if (t.startsWith("91") && t.length > 2 && t.charCodeAt(2) >= 48 && t.charCodeAt(2) <= 57) return -15;
  return prefixed ? 20 : 0;
}

function iin(d: string): number | null {
  if (d[0] === "4") return 0;
  const two = Number(d.slice(0, 2));
  const three = Number(d.slice(0, 3));
  const four = Number(d.slice(0, 4));
  if ((two >= 51 && two <= 55) || (four >= 2221 && four <= 2720)) return 0;
  if ([34, 37, 36, 38, 30, 35].includes(two)) return 0;
  if ([60, 65, 81, 82].includes(two) || d.startsWith("508") || d.startsWith("6011") || (three >= 644 && three <= 649))
    return 0;
  if (two === 50 || (two >= 56 && two <= 69)) return -35;
  return null;
}

function card(v: string): number | null {
  const d = digitsOf(v);
  if (d.length < 13 || d.length > 19 || distinct(d) === 1 || !luhnOk(d)) return null;
  return iin(d);
}

function drivingLicence(v: string, lists: Lists): number | null {
  const a = alnumUpper(v);
  if (a.length !== 15 || !list(lists, "state_codes").has(a.slice(0, 2))) return null;
  const year = Number(a.slice(4, 8));
  if (!(year >= 1950 && year <= 2099)) return null;
  return casePenalty(v);
}

function vehicle(v: string, lists: Lists): number | null {
  const a = alnumUpper(v);
  if (a.slice(2, 4).includes("BH") && /^[0-9]{2}/.test(a)) return casePenalty(v);
  if (!list(lists, "state_codes").has(a.slice(0, 2))) return null;
  return casePenalty(v);
}

const stripEnds = (w: string): string => w.replace(/^['.]+|['.]+$/g, "");

function person(v: string, lists: Lists): number | null {
  const stop = list(lists, "person_stopwords");
  const words = v
    .replace(/ /g, " ")
    .split(" ")
    .filter((w) => w);
  if (words.length === 0) return null;
  if (words.some((w) => stop.has(stripEnds(w.toLowerCase())))) return null;
  if (words.length === 1 && [...stripEnds(words[0] as string)].length < 2) return null;
  return 0;
}

export const VALIDATORS: Readonly<Record<string, Validator>> = {
  aadhaar,
  aadhaar_vid: aadhaarVid,
  upper_or_context: (v) => casePenalty(v),
  gstin,
  ifsc,
  bank_account: bankAccount,
  upi,
  phone,
  card,
  driving_licence: drivingLicence,
  vehicle,
  person,
};
