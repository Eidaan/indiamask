export class VaultError extends Error {
  override name = "VaultError";
}

export const TOKEN_RE = /^\[([A-Z][A-Z0-9_]*?)_([0-9]+)\]$/;

export const formatToken = (type: string, n: number): string => `[${type}_${n}]`;

export interface VaultEntry {
  token: string;
  type: string;
  key: string;
  value: string;
}

export interface VaultData {
  version: 1;
  entries: VaultEntry[];
  counters: Record<string, number>;
}

/**
 * The reversible mapping between tokens like `[AADHAAR_1]` and real values. Lives in memory;
 * the serialised form is compatible with the Python package.
 */
export class Vault {
  static readonly VERSION = 1;
  private byKey = new Map<string, string>();
  private values = new Map<string, string>();
  private typesByToken = new Map<string, string>();
  private keys = new Map<string, string>();
  private counters = new Map<string, number>();

  get size(): number {
    return this.values.size;
  }

  has(token: string): boolean {
    return this.values.has(token);
  }

  tokens(): string[] {
    return [...this.values.keys()];
  }

  /** Get or allocate the token for a value. The token never equals text already in `avoid`. */
  tokenFor(type: string, canonical: string, original: string, avoid = ""): string {
    const k = `${type}\u0000${canonical}`;
    const existing = this.byKey.get(k);
    if (existing !== undefined) return existing;
    let n = this.counters.get(type) ?? 0;
    let tok: string;
    for (;;) {
      n++;
      tok = formatToken(type, n);
      if (!this.values.has(tok) && !avoid.includes(tok)) break;
    }
    this.counters.set(type, n);
    this.byKey.set(k, tok);
    this.values.set(tok, original);
    this.typesByToken.set(tok, type);
    this.keys.set(tok, canonical);
    return tok;
  }

  get(token: string): string | undefined {
    return this.values.get(token);
  }

  typeOf(token: string): string | undefined {
    return this.typesByToken.get(token);
  }

  types(): Set<string> {
    return new Set(this.typesByToken.values());
  }

  clear(): void {
    this.byKey.clear();
    this.values.clear();
    this.typesByToken.clear();
    this.keys.clear();
    this.counters.clear();
  }

  /** Includes the real values. Treat it as sensitive data. */
  toObject(): VaultData {
    return {
      version: 1,
      entries: [...this.values.entries()].map(([token, value]) => ({
        token,
        type: this.typesByToken.get(token) as string,
        key: this.keys.get(token) as string,
        value,
      })),
      counters: Object.fromEntries(this.counters),
    };
  }

  toJSON(): VaultData {
    return this.toObject();
  }

  static fromObject(data: unknown): Vault {
    const d = data as Partial<VaultData> | null;
    if (!d || typeof d !== "object" || d.version !== 1) throw new VaultError("unsupported vault format");
    if (!Array.isArray(d.entries)) throw new VaultError("corrupt vault");
    const v = new Vault();
    for (const e of d.entries) {
      if (
        !e ||
        typeof e.token !== "string" ||
        typeof e.type !== "string" ||
        typeof e.key !== "string" ||
        typeof e.value !== "string"
      )
        throw new VaultError("corrupt vault");
      if (!TOKEN_RE.test(e.token)) throw new VaultError(`bad token ${JSON.stringify(e.token)}`);
      v.byKey.set(`${e.type}\u0000${e.key}`, e.token);
      v.values.set(e.token, e.value);
      v.typesByToken.set(e.token, e.type);
      v.keys.set(e.token, e.key);
    }
    for (const [k, n] of Object.entries(d.counters ?? {})) v.counters.set(k, Number(n));
    return v;
  }

  static fromJSON(text: string): Vault {
    let data: unknown;
    try {
      data = JSON.parse(text);
    } catch {
      throw new VaultError("vault is not valid JSON");
    }
    return Vault.fromObject(data);
  }
}
