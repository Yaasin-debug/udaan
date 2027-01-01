import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import PathNode, PathEdge
from ..schemas import (
    PathNodeOut,
    PathEdgeOut,
    PathEdgeCreate,
    PathEdgeUpdate,
    RouteRequest,
    RouteResponse,
)
from ..services.routing import find_campus_route

router = APIRouter(prefix="/api/paths", tags=["Wayfinding & Paths"])


@router.get("/nodes", response_model=list[PathNodeOut])
def list_nodes(db: Session = Depends(get_db)):
    return db.query(PathNode).order_by(PathNode.name).all()


@router.get("/edges", response_model=list[PathEdgeOut])
def list_edges(db: Session = Depends(get_db)):
    return db.query(PathEdge).order_by(PathEdge.name).all()


@router.post("/edges", response_model=PathEdgeOut, status_code=201)
def create_edge(payload: PathEdgeCreate, db: Session = Depends(get_db)):
    if payload.from_node_id == payload.to_node_id:
        raise HTTPException(status_code=400, detail="Start and end nodes must be different.")
    if not db.query(PathNode).filter(PathNode.id == payload.from_node_id).first():
        raise HTTPException(status_code=404, detail="from_node_id not found")
    if not db.query(PathNode).filter(PathNode.id == payload.to_node_id).first():
        raise HTTPException(status_code=404, detail="to_node_id not found")

    edge = PathEdge(id=f"edge-{uuid.uuid4().hex[:6]}", **payload.model_dump())
    db.add(edge)
    db.commit()
    db.refresh(edge)
    return edge


@router.patch("/edges/{edge_id}", response_model=PathEdgeOut)
def update_edge(edge_id: str, payload: PathEdgeUpdate, db: Session = Depends(get_db)):
    edge = db.query(PathEdge).filter(PathEdge.id == edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="Path edge not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(edge, k, v)
    db.commit()
    db.refresh(edge)
    return edge


@router.delete("/edges/{edge_id}")
def delete_edge(edge_id: str, db: Session = Depends(get_db)):
    edge = db.query(PathEdge).filter(PathEdge.id == edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="Path edge not found")
    db.delete(edge)
    db.commit()
    return {"deleted": True, "edge_id": edge_id}


@router.post("/route", response_model=RouteResponse)
def compute_route(payload: RouteRequest, db: Session = Depends(get_db)):
    nodes = db.query(PathNode).all()
    edges = db.query(PathEdge).all()
    override = set(payload.closed_edge_ids) if payload.closed_edge_ids is not None else None
    return find_campus_route(
        nodes=nodes,
        edges=edges,
        start_node_id=payload.start_node_id,
        end_node_id=payload.end_node_id,
        accessible_only=payload.accessible_only,
        closed_edge_override=override,
    )
