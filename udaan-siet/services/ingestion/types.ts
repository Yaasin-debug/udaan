export interface RawOpportunity { externalId: string; title: string; description: string; type: string; mode: string; stateName?: string; district?: string; cost?: number; stipend?: number; sourceUrl: string; }
export interface SourceAdapter { name: string; url: string; license: string; fetch(): Promise<RawOpportunity[]>; }
