import heapq
from typing import Optional
from ..models import PathNode, PathEdge
from ..schemas import RouteResponse, RouteStepOut


def find_campus_route(
    nodes: list[PathNode],
    edges: list[PathEdge],
    start_node_id: str,
    end_node_id: str,
    accessible_only: bool = False,
    closed_edge_override: Optional[set[str]] = None,
) -> RouteResponse:
    """
    Dijkstra shortest-path finder across the campus pedestrian network.
    Supports ADA accessible-only filtering (avoids stairs/steep grades) and
    temporary path closures.
    """
    node_map = {n.id: n for n in nodes}
    if start_node_id not in node_map or end_node_id not in node_map:
        return RouteResponse(
            found=False,
            accessible_only=accessible_only,
            total_distance_m=0.0,
            estimated_walk_min=0.0,
            node_ids=[],
            edge_ids=[],
            coordinates=[],
            steps=[],
            warnings=["Invalid start or destination node selected."],
            message="Start or destination location does not exist.",
        )

    if start_node_id == end_node_id:
        n = node_map[start_node_id]
        return RouteResponse(
            found=True,
            accessible_only=accessible_only,
            total_distance_m=0.0,
            estimated_walk_min=0.0,
            node_ids=[n.id],
            edge_ids=[],
            coordinates=[{"x": n.pos_x, "z": n.pos_z}],
            steps=[],
            warnings=[],
            message="You are already at the selected destination.",
        )

    adjacency: dict[str, list[tuple[str, PathEdge]]] = {nid: [] for nid in node_map}
    skipped_closures: list[str] = []

    for edge in edges:
        is_closed = edge.is_closed or (closed_edge_override is not None and edge.id in closed_edge_override)
        if is_closed:
            skipped_closures.append(edge.name)
            continue
        if accessible_only and not edge.is_accessible:
            continue
        adjacency[edge.from_node_id].append((edge.to_node_id, edge))
        adjacency[edge.to_node_id].append((edge.from_node_id, edge))

    # Dijkstra
    dist: dict[str, float] = {start_node_id: 0.0}
    prev_node: dict[str, str] = {}
    prev_edge: dict[str, PathEdge] = {}
    pq: list[tuple[float, str]] = [(0.0, start_node_id)]
    visited: set[str] = set()

    while pq:
        curr_d, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        if u == end_node_id:
            break
        for v, edge in adjacency.get(u, []):
            # Slight weight penalty on steeper slopes when accessible_only is active
            weight = edge.distance_m + (edge.slope_pct * 1.5 if accessible_only else 0.0)
            cand = curr_d + weight
            if cand < dist.get(v, float("inf")):
                dist[v] = cand
                prev_node[v] = u
                prev_edge[v] = edge
                heapq.heappush(pq, (cand, v))

    if end_node_id not in dist:
        reason = (
            "No accessible route is available with the active path closures."
            if accessible_only
            else "No open route connects these locations due to temporary path closures."
        )
        return RouteResponse(
            found=False,
            accessible_only=accessible_only,
            total_distance_m=0.0,
            estimated_walk_min=0.0,
            node_ids=[],
            edge_ids=[],
            coordinates=[],
            steps=[],
            warnings=skipped_closures[:4],
            message=reason,
        )

    # Reconstruct path
    rev_nodes: list[str] = []
    rev_edges: list[PathEdge] = []
    curr = end_node_id
    while curr != start_node_id:
        rev_nodes.append(curr)
        rev_edges.append(prev_edge[curr])
        curr = prev_node[curr]
    rev_nodes.append(start_node_id)

    node_ids = list(reversed(rev_nodes))
    ordered_edges = list(reversed(rev_edges))

    total_distance = round(sum(e.distance_m for e in ordered_edges), 1)
    # Standard walking speed ~1.35 m/s (~81 m/min); accessible ~1.05 m/s (~63 m/min)
    speed_m_per_min = 63.0 if accessible_only else 81.0
    walk_min = round(max(0.5, total_distance / speed_m_per_min), 1)

    coordinates = [{"x": node_map[nid].pos_x, "z": node_map[nid].pos_z} for nid in node_ids]
    steps: list[RouteStepOut] = []
    warnings: list[str] = []

    for idx, edge in enumerate(ordered_edges):
        from_id = node_ids[idx]
        to_id = node_ids[idx + 1]
        from_name = node_map[from_id].name
        to_name = node_map[to_id].name
        access_note = "Step-free accessible" if edge.is_accessible else f"Includes {edge.surface_type.lower()} (non-accessible)"
        instruction = (
            f"Proceed {edge.distance_m:.0f}m via {edge.name} ({edge.surface_type}, "
            f"{edge.slope_pct:.1f}% grade) from {from_name} toward {to_name}. [{access_note}]"
        )
        steps.append(
            RouteStepOut(
                edge_id=edge.id,
                edge_name=edge.name,
                from_node_id=from_id,
                from_name=from_name,
                to_node_id=to_id,
                to_name=to_name,
                distance_m=edge.distance_m,
                surface_type=edge.surface_type,
                is_accessible=edge.is_accessible,
                slope_pct=edge.slope_pct,
                instruction=instruction,
            )
        )

    if skipped_closures:
        warnings.append(f"Detoured around {len(skipped_closures)} closed path segment(s): {', '.join(skipped_closures[:3])}.")

    return RouteResponse(
        found=True,
        accessible_only=accessible_only,
        total_distance_m=total_distance,
        estimated_walk_min=walk_min,
        node_ids=node_ids,
        edge_ids=[e.id for e in ordered_edges],
        coordinates=coordinates,
        steps=steps,
        warnings=warnings,
        message=f"Optimal {'accessible ' if accessible_only else ''}route found ({total_distance:.0f}m, ~{walk_min} min).",
    )
