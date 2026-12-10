import { RAW_SPEC } from "./spec.generated.js";
import type { RawSpec } from "./types.js";

export interface PatternSpec {
  id: string;
  regex: RegExp;
  group: number;
  baseScore: number;
  requiresContext: boolean;
}

export interface EntitySpec {
  type: string;
  label: string;
  description: string;
  patterns: PatternSpec[];
  validator: string | null;
  baseScore: number;
  contextBoost: number;
  requiresContext: boolean;
  canonical: string;
  partialStyle: string;
  partialKeep: number;
  context: string[];
  windowBefore: number;
  windowAfter: number;
  priority: number;
}

export interface Spec {
  version: number;
  minScore: number;
  defaultAction: string;
  entities: EntitySpec[];
  lists: Record<string, ReadonlySet<string>>;
}

/** Compile a spec regex. Always global; adds the `d` flag when a capture group marks the span. */
export function compileRegex(source: string, flags = "", group = 0): RegExp {
  let f = "g";
  if (flags.includes("i")) f += "i";
  if (flags.includes("m")) f += "m";
  if (group > 0) f += "d";
  return new RegExp(source, f);
}

export function parseSpec(raw: RawSpec): Spec {
  const d = raw.defaults;
  const entities: EntitySpec[] = raw.entities.map((e) => ({
    type: e.type,
    label: e.label,
    description: e.description,
    patterns: e.patterns.map((p) => {
      const group = p.group ?? 0;
      return {
        id: p.id,
        regex: compileRegex(p.regex, p.flags ?? "", group),
        group,
        baseScore: p.base_score ?? e.base_score,
        requiresContext: p.requires_context ?? e.requires_context,
      };
    }),
    validator: e.validator,
    baseScore: e.base_score,
    contextBoost: e.context_boost,
    requiresContext: e.requires_context,
    canonical: e.canonical,
    partialStyle: e.partial?.style ?? "none",
    partialKeep: e.partial?.keep ?? 4,
    context: e.context.map((w) => w.toLowerCase()),
    windowBefore: e.window_before || d.window_before,
    windowAfter: e.window_after || d.window_after,
    priority: e.priority,
  }));
  const lists: Record<string, ReadonlySet<string>> = {};
  for (const [k, v] of Object.entries(raw.lists)) lists[k] = new Set(v);
  return { version: raw.spec_version, minScore: d.min_score, defaultAction: d.action, entities, lists };
}

let cached: Spec | undefined;

/** The bundled spec (parsed once). */
export function loadSpec(): Spec {
  cached ??= parseSpec(RAW_SPEC);
  return cached;
}

export function entitySpec(type: string): EntitySpec | undefined {
  return loadSpec().entities.find((e) => e.type === type);
}
