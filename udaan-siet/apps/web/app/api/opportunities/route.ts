import { NextRequest, NextResponse } from "next/server";
import { PrismaClient } from "@prisma/client";
import { z } from "zod";
const db = new PrismaClient();
const Q = z.object({ q: z.string().max(80).optional(), state: z.coerce.number().optional(), type: z.string().optional(),
  free: z.enum(["1"]).optional(), page: z.coerce.number().min(1).default(1) });
export async function GET(req: NextRequest) {
  const p = Q.safeParse(Object.fromEntries(req.nextUrl.searchParams));
  if (!p.success) return NextResponse.json({ error: p.error.flatten() }, { status: 400 });
  const { q, state, type, free, page } = p.data;
  const where: any = { ...(state && { stateId: state }), ...(type && { type }), ...(free && { cost: 0 }),
    ...(q && { OR: [{ title: { contains: q, mode: "insensitive" } }, { description: { contains: q, mode: "insensitive" } }] }) };
  const [items, total] = await Promise.all([
    db.opportunity.findMany({ where, take: 20, skip: (page - 1) * 20, orderBy: { lastVerifiedAt: "desc" }, include: { state: true, district: true } }),
    db.opportunity.count({ where })]);
  return NextResponse.json({ total, page, items });
}
