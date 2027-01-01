import type { SourceAdapter } from "../types";
// Uses the official data.gov.in OGD API (needs free API key). Falls back to sample data if unavailable.
export const dataGovIn: SourceAdapter = {
  name: "data.gov.in (OGD)", url: "https://data.gov.in", license: "Government Open Data License - India",
  async fetch() {
    const key = process.env.DATA_GOV_IN_API_KEY;
    if (!key) throw new Error("No API key; falling back to sample data");
    // TODO: set the resource id of the ITI / training-centre dataset you choose on data.gov.in
    const res = await fetch(`https://api.data.gov.in/resource/<RESOURCE_ID>?api-key=${key}&format=json&limit=100`);
    const json = await res.json();
    return (json.records ?? []).map((r: any, i: number) => ({ externalId: String(i), title: r.name ?? "ITI", description: "Training centre", type: "TRAINING", mode: "OFFLINE", stateName: r.state, district: r.district, sourceUrl: "https://data.gov.in" }));
  },
};
