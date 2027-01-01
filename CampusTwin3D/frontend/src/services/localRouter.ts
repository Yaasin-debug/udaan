import { PathEdge, PathNode, RouteResult, RouteStep } from "../types/campus";

export function findCampusRouteLocal(
  nodes: PathNode[],
  edges: PathEdge[],
  startNodeId: string,
  endNodeId: string,
  accessibleOnly: boolean,
  closedEdgeIdsOverride?: string[]
): RouteResult {
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));
  if (!nodeMap.has(startNodeId) || !nodeMap.has(endNodeId)) {
    return {
      found: false,
      accessible_only: accessibleOnly,
      total_distance_m: 0,
      estimated_walk_min: 0,
      node_ids: [],
      edge_ids: [],
      coordinates: [],
      steps: [],
      warnings: ["Invalid start or destination node selected."],
      message: "Start or destination location does not exist.",
    };
  }

  if (startNodeId === endNodeId) {
    const n = nodeMap.get(startNodeId)!;
    return {
      found: true,
      accessible_only: accessibleOnly,
      total_distance_m: 0,
      estimated_walk_min: 0,
      node_ids: [n.id],
      edge_ids: [],
      coordinates: [{ x: n.pos_x, z: n.pos_z }],
      steps: [],
      warnings: [],
      message: "You are already at the selected destination.",
    };
  }

  const closedSet = closedEdgeIdsOverride ? new Set(closedEdgeIdsOverride) : null;
  const adj = new Map<string, { to: string; edge: PathEdge }[]>();
  nodes.forEach((n) => adj.set(n.id, []));

  const skippedClosures: string[] = [];
  for (const edge of edges) {
    const closed = edge.is_closed || (closedSet ? closedSet.has(edge.id) : false);
    if (closed) {
      skippedClosures.push(edge.name);
      continue;
    }
    if (accessibleOnly && !edge.is_accessible) continue;
    adj.get(edge.from_node_id)?.push({ to: edge.to_node_id, edge });
    adj.get(edge.to_node_id)?.push({ to: edge.from_node_id, edge });
  }

  const dist = new Map<string, number>([[startNodeId, 0]]);
  const prevNode = new Map<string, string>();
  const prevEdge = new Map<string, PathEdge>();
  const visited = new Set<string>();
  const queue: { id: string; d: number }[] = [{ id: startNodeId, d: 0 }];

  while (queue.length > 0) {
    queue.sort((a, b) => a.d - b.d);
    const current = queue.shift()!;
    if (visited.has(current.id)) continue;
    visited.add(current.id);
    if (current.id === endNodeId) break;

    for (const neighbor of adj.get(current.id) || []) {
      const weight =
        neighbor.edge.distance_m + (accessibleOnly ? neighbor.edge.slope_pct * 1.5 : 0);
      const cand = current.d + weight;
      if (cand < (dist.get(neighbor.to) ?? Infinity)) {
        dist.set(neighbor.to, cand);
        prevNode.set(neighbor.to, current.id);
        prevEdge.set(neighbor.to, neighbor.edge);
        queue.push({ id: neighbor.to, d: cand });
      }
    }
  }

  if (!dist.has(endNodeId)) {
    return {
      found: false,
      accessible_only: accessibleOnly,
      total_distance_m: 0,
      estimated_walk_min: 0,
      node_ids: [],
      edge_ids: [],
      coordinates: [],
      steps: [],
      warnings: skippedClosures.slice(0, 4),
      message: accessibleOnly
        ? "No accessible route is available with the active path closures."
        : "No open route connects these locations due to temporary path closures.",
    };
  }

  const revNodes: string[] = [];
  const revEdges: PathEdge[] = [];
  let curr = endNodeId;
  while (curr !== startNodeId) {
    revNodes.push(curr);
    revEdges.push(prevEdge.get(curr)!);
    curr = prevNode.get(curr)!;
  }
  revNodes.push(startNodeId);

  const nodeIds = revNodes.reverse();
  const orderedEdges = revEdges.reverse();
  const totalDist = Number(orderedEdges.reduce((s, e) => s + e.distance_m, 0).toFixed(1));
  const walkMin = Number(Math.max(0.5, totalDist / (accessibleOnly ? 63 : 81)).toFixed(1));

  const steps: RouteStep[] = orderedEdges.map((edge, idx) => {
    const fromId = nodeIds[idx];
    const toId = nodeIds[idx + 1];
    const fromName = nodeMap.get(fromId)?.name || fromId;
    const toName = nodeMap.get(toId)?.name || toId;
    const accessNote = edge.is_accessible
      ? "Step-free accessible"
      : `Includes ${edge.surface_type.toLowerCase()} (non-accessible)`;
    return {
      edge_id: edge.id,
      edge_name: edge.name,
      from_node_id: fromId,
      from_name: fromName,
      to_node_id: toId,
      to_name: toName,
      distance_m: edge.distance_m,
      surface_type: edge.surface_type,
      is_accessible: edge.is_accessible,
      slope_pct: edge.slope_pct,
      instruction: `Proceed ${edge.distance_m.toFixed(0)}m via ${edge.name} (${edge.surface_type}, ${edge.slope_pct.toFixed(1)}% grade) from ${fromName} toward ${toName}. [${accessNote}]`,
    };
  });

  const warnings: string[] = [];
  if (skippedClosures.length > 0) {
    warnings.push(
      `Detoured around ${skippedClosures.length} closed path segment(s): ${skippedClosures.slice(0, 3).join(", ")}.`
    );
  }

  return {
    found: true,
    accessible_only: accessibleOnly,
    total_distance_m: totalDist,
    estimated_walk_min: walkMin,
    node_ids: nodeIds,
    edge_ids: orderedEdges.map((e) => e.id),
    coordinates: nodeIds.map((nid) => {
      const n = nodeMap.get(nid)!;
      return { x: n.pos_x, z: n.pos_z };
    }),
    steps,
    warnings,
    message: `Optimal ${accessibleOnly ? "accessible " : ""}route found (${totalDist.toFixed(0)}m, ~${walkMin} min).`,
  };
}
