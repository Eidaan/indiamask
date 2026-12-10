import { ENTITY_TYPES, Policy } from "indimask";

export interface Settings {
  enabled: boolean;
  maskOnPaste: boolean;
  checkOnSend: boolean;
  restoreReplies: boolean;
  disabledSites: string[];
  disabledEntities: string[];
}

export const DEFAULTS: Settings = Object.freeze({
  enabled: true,
  maskOnPaste: true,
  checkOnSend: true,
  restoreReplies: true,
  disabledSites: [],
  disabledEntities: [],
}) as Settings;

export function normalizeSettings(raw: unknown): Settings {
  const r = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  const bool = (k: keyof Settings): boolean =>
    typeof r[k] === "boolean" ? (r[k] as boolean) : (DEFAULTS[k] as boolean);
  const list = (k: keyof Settings, allowed?: readonly string[]): string[] =>
    Array.isArray(r[k])
      ? (r[k] as unknown[]).filter((x): x is string => typeof x === "string" && (!allowed || allowed.includes(x)))
      : [];
  return {
    enabled: bool("enabled"),
    maskOnPaste: bool("maskOnPaste"),
    checkOnSend: bool("checkOnSend"),
    restoreReplies: bool("restoreReplies"),
    disabledSites: list("disabledSites"),
    disabledEntities: list("disabledEntities", ENTITY_TYPES),
  };
}

export function policyFor(s: Settings): Policy {
  const entities: Record<string, { enabled: false }> = {};
  for (const t of s.disabledEntities) entities[t] = { enabled: false };
  return Policy.fromObject({ name: "extension", entities });
}

export function siteActive(s: Settings, host: string): boolean {
  return s.enabled && !s.disabledSites.includes(host);
}
