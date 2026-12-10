import { type CustomRecognizer, validateCustom } from "./analyzer.js";
import { loadSpec } from "./spec.js";

export const ACTIONS = ["token", "redact", "partial", "hash", "allow"] as const;
export type Action = (typeof ACTIONS)[number];

export class PolicyError extends Error {
  override name = "PolicyError";
}

export interface EntityPolicy {
  action?: Action;
  enabled?: boolean;
  minScore?: number;
}

/** The JSON document shared with the Python package, the server and the extension. */
export interface PolicyDocument {
  version?: 1;
  name?: string;
  preset?: string;
  min_score?: number;
  default_action?: Action;
  entities?: Record<string, Action | { action?: Action; enabled?: boolean; min_score?: number }>;
  allow_values?: string[];
  custom?: Array<{
    type: string;
    pattern: string;
    flags?: string;
    score?: number;
    context?: string[];
    requires_context?: boolean;
    group?: number;
  }>;
}

const PRESETS: Record<string, Action> = { llm: "token", logs: "hash", display: "partial", strict: "redact" };

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

function score(v: unknown, where: string): number {
  if (typeof v !== "number" || !(v >= 0 && v <= 1)) throw new PolicyError(`${where}: must be a number between 0 and 1`);
  return v;
}

function action(v: unknown, where: string): Action {
  if (!ACTIONS.includes(v as Action))
    throw new PolicyError(`${where}: action must be one of ${ACTIONS.join(", ")}, got ${JSON.stringify(v)}`);
  return v as Action;
}

function onlyKeys(o: Record<string, unknown>, allowed: string[], where: string): void {
  const extra = Object.keys(o)
    .filter((k) => !allowed.includes(k))
    .sort();
  if (extra.length) throw new PolicyError(`${where}unknown keys ${extra.join(", ")}`);
}

/** What to detect and how to replace it. */
export class Policy {
  readonly name: string;
  readonly minScore: number;
  readonly defaultAction: Action;
  readonly entities: Readonly<Record<string, EntityPolicy>>;
  readonly allowValues: readonly string[];
  readonly custom: readonly CustomRecognizer[];

  constructor(
    init: {
      name?: string;
      minScore?: number;
      defaultAction?: Action;
      entities?: Record<string, EntityPolicy>;
      allowValues?: string[];
      custom?: CustomRecognizer[];
    } = {},
  ) {
    this.name = init.name ?? "default";
    this.minScore = init.minScore ?? 0.5;
    this.defaultAction = init.defaultAction ?? "token";
    this.entities = Object.freeze({ ...(init.entities ?? {}) });
    this.allowValues = Object.freeze([...(init.allowValues ?? [])]);
    this.custom = Object.freeze([...(init.custom ?? [])]);
  }

  /** `llm` (tokens, default), `logs` (hashes), `display` (last 4 visible), `strict` (redact). */
  static preset(name: string): Policy {
    const a = PRESETS[name];
    if (!a)
      throw new PolicyError(
        `unknown preset ${JSON.stringify(name)}; choose from ${Object.keys(PRESETS).sort().join(", ")}`,
      );
    return new Policy({ name, defaultAction: a });
  }

  static fromObject(data: unknown): Policy {
    if (!isObj(data)) throw new PolicyError("policy must be an object");
    onlyKeys(
      data,
      ["version", "name", "min_score", "default_action", "entities", "allow_values", "custom", "preset"],
      "policy: ",
    );
    const version = data.version ?? 1;
    if (version !== 1) throw new PolicyError(`unsupported policy version ${JSON.stringify(version)}`);
    const base = data.preset !== undefined ? Policy.preset(String(data.preset)) : new Policy();
    const minScore = score(data.min_score ?? base.minScore, "min_score");
    const defaultAction = action(data.default_action ?? base.defaultAction, "default_action");
    const rawCustom = data.custom ?? [];
    if (!Array.isArray(rawCustom)) throw new PolicyError("custom must be a list");
    const custom: CustomRecognizer[] = rawCustom.map((c, i) => {
      if (!isObj(c)) throw new PolicyError(`custom[${i}]: must be an object`);
      onlyKeys(c, ["type", "pattern", "flags", "score", "context", "requires_context", "group"], `custom[${i}]: `);
      if (c.type === undefined) throw new PolicyError(`custom[${i}]: missing 'type'`);
      if (c.pattern === undefined) throw new PolicyError(`custom[${i}]: missing 'pattern'`);
      const rec: CustomRecognizer = {
        type: String(c.type),
        pattern: String(c.pattern),
        flags: String(c.flags ?? ""),
        score: Number(c.score ?? 0.9),
        context: Array.isArray(c.context) ? c.context.map(String) : [],
        requiresContext: Boolean(c.requires_context ?? false),
        group: Number(c.group ?? 0),
      };
      try {
        validateCustom(rec);
      } catch (err) {
        throw new PolicyError(`custom[${i}]: ${(err as Error).message}`);
      }
      return rec;
    });
    const known = new Set([...loadSpec().entities.map((e) => e.type), ...custom.map((c) => c.type)]);
    const entities: Record<string, EntityPolicy> = {};
    const rawEntities = data.entities ?? {};
    if (!isObj(rawEntities)) throw new PolicyError("entities must be an object");
    for (const [type, raw] of Object.entries(rawEntities)) {
      if (!known.has(type)) throw new PolicyError(`entities.${type}: unknown entity type`);
      if (typeof raw === "string") {
        entities[type] = { action: action(raw, `entities.${type}`) };
        continue;
      }
      if (!isObj(raw)) throw new PolicyError(`entities.${type}: must be an action string or an object`);
      onlyKeys(raw, ["action", "enabled", "min_score"], `entities.${type}: `);
      const ep: EntityPolicy = { enabled: raw.enabled === undefined ? true : Boolean(raw.enabled) };
      if (raw.action !== undefined) ep.action = action(raw.action, `entities.${type}.action`);
      if (raw.min_score !== undefined) ep.minScore = score(raw.min_score, `entities.${type}.min_score`);
      entities[type] = ep;
    }
    const allow = data.allow_values ?? [];
    if (!Array.isArray(allow) || !allow.every((v) => typeof v === "string"))
      throw new PolicyError("allow_values must be a list of strings");
    return new Policy({
      name: String(data.name ?? base.name),
      minScore,
      defaultAction,
      entities,
      allowValues: allow,
      custom,
    });
  }

  static fromJSON(text: string): Policy {
    let data: unknown;
    try {
      data = JSON.parse(text);
    } catch {
      throw new PolicyError("policy is not valid JSON");
    }
    return Policy.fromObject(data);
  }

  actionFor(type: string): Action {
    return this.entities[type]?.action ?? this.defaultAction;
  }

  enabledTypes(): string[] {
    const types = [...loadSpec().entities.map((e) => e.type), ...this.custom.map((c) => c.type)];
    return types.filter((t) => this.entities[t]?.enabled !== false);
  }

  entityMinScores(): Record<string, number> {
    const out: Record<string, number> = {};
    for (const [t, ep] of Object.entries(this.entities)) if (ep.minScore !== undefined) out[t] = ep.minScore;
    return out;
  }

  toObject(): PolicyDocument {
    const doc: PolicyDocument = {
      version: 1,
      name: this.name,
      min_score: this.minScore,
      default_action: this.defaultAction,
    };
    const ents = Object.entries(this.entities);
    if (ents.length) {
      doc.entities = {};
      for (const [t, ep] of ents) {
        const o: { action?: Action; enabled?: boolean; min_score?: number } = { enabled: ep.enabled !== false };
        if (ep.action) o.action = ep.action;
        if (ep.minScore !== undefined) o.min_score = ep.minScore;
        doc.entities[t] = o;
      }
    }
    if (this.allowValues.length) doc.allow_values = [...this.allowValues];
    if (this.custom.length)
      doc.custom = this.custom.map((c) => ({
        type: c.type,
        pattern: c.pattern,
        flags: c.flags ?? "",
        score: c.score ?? 0.9,
        context: [...(c.context ?? [])],
        requires_context: c.requiresContext ?? false,
        group: c.group ?? 0,
      }));
    return doc;
  }
}
