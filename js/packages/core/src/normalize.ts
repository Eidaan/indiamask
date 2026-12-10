/** Start code point of each 0-9 block folded to ASCII (same list as the Python package). */
export const DIGIT_BLOCKS: readonly number[] = [
  0x0660, 0x06f0, 0x0966, 0x09e6, 0x0a66, 0x0ae6, 0x0b66, 0x0be6, 0x0c66, 0x0ce6, 0x0d66, 0xff10,
];
export const INVISIBLE: ReadonlySet<string> = new Set(["​", "‌", "‍", "⁠", "﻿", "­"]);

const DIGITS = new Map<string, string>();
for (const base of DIGIT_BLOCKS) for (let i = 0; i < 10; i++) DIGITS.set(String.fromCharCode(base + i), String(i));

/**
 * Fold Indic/full-width digits to ASCII and drop invisible characters.
 * Returns the normalised text and, when characters were dropped, a map from normalised
 * index to original index (with one trailing entry equal to `text.length`).
 */
export function normalize(text: string): [string, number[] | null] {
  let hasInvisible = false;
  let hasDigits = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i] as string;
    if (INVISIBLE.has(ch)) {
      hasInvisible = true;
      break;
    }
    if (!hasDigits && DIGITS.has(ch)) hasDigits = true;
  }
  if (!hasInvisible) {
    if (!hasDigits) return [text, null];
    let out = "";
    for (let i = 0; i < text.length; i++) {
      const ch = text[i] as string;
      out += DIGITS.get(ch) ?? ch;
    }
    return [out, null];
  }
  let out = "";
  const index: number[] = [];
  for (let i = 0; i < text.length; i++) {
    const ch = text[i] as string;
    if (INVISIBLE.has(ch)) continue;
    out += DIGITS.get(ch) ?? ch;
    index.push(i);
  }
  index.push(text.length);
  return [out, index];
}
