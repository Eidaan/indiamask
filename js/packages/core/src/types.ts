export interface RawPattern {
  id: string;
  regex: string;
  flags?: string;
  group?: number;
  base_score?: number;
  requires_context?: boolean;
}

export interface RawEntity {
  type: string;
  label: string;
  description: string;
  patterns: RawPattern[];
  validator: string | null;
  base_score: number;
  context_boost: number;
  requires_context: boolean;
  canonical: string;
  partial: { style: string; keep?: number };
  context: string[];
  window_before: number | null;
  window_after: number | null;
  priority: number;
  examples?: string[];
}

export interface RawSpec {
  $schema?: string;
  spec_version: number;
  defaults: { min_score: number; window_before: number; window_after: number; action: string };
  lists: Record<string, string[]>;
  entities: RawEntity[];
}
