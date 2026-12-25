"""Typed case graph. Nodes and relations are closed sets so an agent cannot invent a kind."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.evidence_engine.models import GraphEdge, GraphNode

NODE_TYPES = {"party", "claim", "counterclaim", "fact", "allegation", "document", "fragment", "obligation",
              "issue", "provision", "precedent", "argument", "rebuttal", "finding", "remedy"}
RELATIONS = {"supports", "contradicts", "refutes", "establishes", "disputes", "requires", "interprets",
             "distinguishes", "supersedes", "cites", "depends_on", "unresolved"}


class GraphError(ValueError):
    pass


def node(session: Session, case_id: str, type_: str, ref: str, label: str, **data) -> GraphNode:
    """Get or create. `ref` is the node's identity within the case."""
    if type_ not in NODE_TYPES:
        raise GraphError(f"unknown node type {type_!r}")
    existing = session.scalar(select(GraphNode).where(
        GraphNode.case_id == case_id, GraphNode.type == type_, GraphNode.ref == ref))
    if existing:
        return existing
    n = GraphNode(case_id=case_id, type=type_, ref=ref, label=label[:500], data=data)
    session.add(n)
    session.flush()
    return n


def edge(session: Session, src: GraphNode, relation: str, dst: GraphNode) -> GraphEdge:
    if relation not in RELATIONS:
        raise GraphError(f"unknown relation {relation!r}")
    if src.case_id != dst.case_id:
        raise GraphError("an edge cannot join two cases")
    if src.id == dst.id:
        raise GraphError("a node cannot relate to itself")
    existing = session.scalar(select(GraphEdge).where(
        GraphEdge.case_id == src.case_id, GraphEdge.src == src.id, GraphEdge.dst == dst.id,
        GraphEdge.relation == relation))
    if existing:
        return existing
    e = GraphEdge(case_id=src.case_id, src=src.id, dst=dst.id, relation=relation)
    session.add(e)
    session.flush()
    return e


def snapshot(session: Session, case_id: str, hidden_refs: set[str] = frozenset()) -> dict:
    nodes = [n for n in session.scalars(select(GraphNode).where(GraphNode.case_id == case_id))
             if n.ref not in hidden_refs]
    ids = {n.id for n in nodes}
    edges = [e for e in session.scalars(select(GraphEdge).where(GraphEdge.case_id == case_id))
             if e.src in ids and e.dst in ids]
    return {"nodes": [{"id": n.id, "type": n.type, "ref": n.ref, "label": n.label, "data": n.data} for n in nodes],
            "edges": [{"src": e.src, "dst": e.dst, "relation": e.relation} for e in edges]}
