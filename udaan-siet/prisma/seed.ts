import { PrismaClient } from "@prisma/client";
import { createHash } from "crypto";
const db = new PrismaClient();
// 28 states + 8 UTs (LGD codes). District master: import full LGD CSV via `npm run sync` / Admin > Import Data (700+ rows).
const STATES: [number, string, boolean][] = [[28,"Andhra Pradesh",false],[12,"Arunachal Pradesh",false],[18,"Assam",false],[10,"Bihar",false],[22,"Chhattisgarh",false],[30,"Goa",false],[24,"Gujarat",false],[6,"Haryana",false],[2,"Himachal Pradesh",false],[20,"Jharkhand",false],[29,"Karnataka",false],[32,"Kerala",false],[23,"Madhya Pradesh",false],[27,"Maharashtra",false],[14,"Manipur",false],[17,"Meghalaya",false],[15,"Mizoram",false],[13,"Nagaland",false],[21,"Odisha",false],[3,"Punjab",false],[8,"Rajasthan",false],[11,"Sikkim",false],[33,"Tamil Nadu",false],[36,"Telangana",false],[16,"Tripura",false],[9,"Uttar Pradesh",false],[5,"Uttarakhand",false],[19,"West Bengal",false],
 [35,"Andaman and Nicobar Islands",true],[4,"Chandigarh",true],[38,"Ladakh",true],[37,"Lakshadweep",true],[7,"Delhi",true],[34,"Puducherry",true],[1,"Jammu and Kashmir",true],[26,"Dadra and Nagar Haveli and Daman and Diu",true]];
const TYPES = ["INTERNSHIP","APPRENTICESHIP","TRAINING","COURSE"] as const;
const DOMAINS = ["Electrician","Web Development","Retail Sales","Tailoring","Data Entry","Agri-Tech","Healthcare Assistant","Solar Technician","Digital Marketing","Hospitality"];
async function main() {
  for (const [lgd, name, ut] of STATES) await db.state.upsert({ where: { lgdCode: lgd }, update: {}, create: { id: lgd, lgdCode: lgd, name, isUT: ut } });
  const src = await db.dataSource.upsert({ where: { name: "Seed (sample data)" }, update: {}, create: { name: "Seed (sample data)", url: "https://udaan.example", license: "Sample", status: "FALLBACK_SAMPLE" } });
  let n = 0;
  for (const [id, sName] of STATES.map(s => [s[0], s[1]] as const))
    for (let i = 0; i < 15; i++) { // 36 x 15 = 540 sample listings
      const d = DOMAINS[(i + id) % DOMAINS.length], t = TYPES[i % 4], title = `${d} ${t.toLowerCase()} - ${sName}`;
      const hash = createHash("sha256").update(title + i).digest("hex");
      await db.opportunity.upsert({ where: { dedupeHash: hash }, update: {}, create: { title, description: `Sample ${d} opportunity in ${sName}.`, type: t, mode: i % 3 === 0 ? "ONLINE" : "OFFLINE", stateId: id, cost: 0, stipend: t === "INTERNSHIP" ? 5000 + i * 500 : 0, womenFocus: i % 5 === 0, ruralFriendly: i % 2 === 0, verification: "VERIFIED", isSample: true, sourceId: src.id, sourceUrl: "https://www.india.gov.in", dedupeHash: hash, lastVerifiedAt: new Date() } });
      n++;
    }
  console.log("Seeded states:", STATES.length, "opportunities:", n);
}
main().finally(() => db.$disconnect());
