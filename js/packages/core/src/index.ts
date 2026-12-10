/**
 * indimask: find and mask Indian PII before text reaches an LLM, a log or a dataset.
 *
 * ```ts
 * import { mask, unmask } from "indimask";
 * const r = mask("Pay 9876543210@ybl, PAN ABCPE1234F");
 * r.text; // "Pay [UPI_ID_1], PAN [PAN_1]"
 * unmask("Sent to [UPI_ID_1]", r.vault); // "Sent to 9876543210@ybl"
 * ```
 */
import { Analyzer, type Entity } from "./analyzer.js";
import { loadSpec } from "./spec.js";

export { Analyzer, DEFAULT_MAX_CHARS, hasContext } from "./analyzer.js";
export type { AnalyzerOptions, CustomRecognizer, Entity } from "./analyzer.js";
export {
  JsonMaskResult,
  MaskResult,
  Masker,
  MaskingError,
  StreamUnmasker,
  canonical,
  mask,
  maskJson,
  unmask,
} from "./masking.js";
export type { AuditRecord, MaskOptions, MaskedEntity, MaskerOptions, UnmaskOptions } from "./masking.js";
export { ACTIONS, Policy, PolicyError } from "./policy.js";
export type { Action, EntityPolicy, PolicyDocument } from "./policy.js";
export { Vault, VaultError, formatToken } from "./vault.js";
export type { VaultData, VaultEntry } from "./vault.js";
export { normalize } from "./normalize.js";
export { gstinCheckChar, luhnOk, verhoeffCheckDigit, verhoeffOk } from "./validators.js";
export { loadSpec } from "./spec.js";
export type { EntitySpec, Spec } from "./spec.js";

export const VERSION = "1.0.0";

/** All built-in entity types, in spec order. */
export const ENTITY_TYPES: readonly string[] = Object.freeze(loadSpec().entities.map((e) => e.type));

/** Describe each built-in type (for UIs such as the extension's settings page). */
export function entityInfo(): Array<{ type: string; label: string; description: string }> {
  return loadSpec().entities.map((e) => ({ type: e.type, label: e.label, description: e.description }));
}

let defaultAnalyzer: Analyzer | undefined;

/** Find PII without changing the text. */
export function detect(text: string, opts: { entities?: string[]; minScore?: number } = {}): Entity[] {
  if (!opts.entities && opts.minScore === undefined) {
    defaultAnalyzer ??= new Analyzer();
    return defaultAnalyzer.analyze(text);
  }
  const o: { entities?: string[]; minScore?: number } = {};
  if (opts.entities) o.entities = opts.entities;
  if (opts.minScore !== undefined) o.minScore = opts.minScore;
  return new Analyzer(o).analyze(text);
}
