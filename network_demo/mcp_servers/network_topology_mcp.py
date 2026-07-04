from __future__ import annotations

from collections import deque
from typing import Any

from mcp.server.fastmcp import FastMCP

try:
    from network_demo.mcp_servers.common import compact_json, load_json
except ModuleNotFoundError:
    from common import compact_json, load_json


mcp = FastMCP(
    "network_topology_mcp",
    instructions="Topology and service-chain tools for the Co-Sight communication-network demo.",
)


def _payload() -> dict[str, Any]:
    return load_json("topology.json")


def _nodes() -> list[dict[str, Any]]:
    return _payload()["nodes"]


def _links() -> list[dict[str, Any]]:
    return _payload()["links"]


def _node_map() -> dict[str, dict[str, Any]]:
    return {node["id"]: node for node in _nodes()}


def _adjacency() -> dict[str, list[dict[str, Any]]]:
    graph: dict[str, list[dict[str, Any]]] = {}
    for link in _links():
        graph.setdefault(link["source"], []).append(link)
        reverse = dict(link)
        reverse["source"], reverse["target"] = link["target"], link["source"]
        graph.setdefault(link["target"], []).append(reverse)
    return graph


def _link_matches_chain(link: dict[str, Any], chain: dict[str, Any]) -> bool:
    path = chain.get("path", [])
    if link["source"] not in path or link["target"] not in path:
        return False
    chain_vlan = chain.get("service_vlan")
    link_vlan = link.get("service_vlan")
    return link_vlan is None or chain_vlan is None or link_vlan == chain_vlan


@mcp.tool()
def query_cell_topology(cell_id: str) -> str:
    """Query a cell's directly related topology nodes and links."""
    nodes = _node_map()
    graph = _adjacency()
    if cell_id not in nodes:
        return compact_json({"cell_id": cell_id, "error": "Cell not found."})

    neighbor_links = graph.get(cell_id, [])
    related_node_ids = {cell_id}
    related_node_ids.update(link["target"] for link in neighbor_links)
    return compact_json(
        {
            "cell": nodes[cell_id],
            "related_nodes": [nodes[node_id] for node_id in sorted(related_node_ids) if node_id in nodes],
            "links": neighbor_links,
        }
    )


@mcp.tool()
def query_service_chain(cell_id: str, service: str | None = None) -> str:
    """Query the service chain path of a cell."""
    chains = _payload().get("service_chains", [])
    matched = [
        chain
        for chain in chains
        if chain.get("cell_id") == cell_id and (service is None or chain.get("service") == service)
    ]
    nodes = _node_map()
    enriched = []
    for chain in matched:
        enriched.append(
            {
                **chain,
                "path_nodes": [nodes[node_id] for node_id in chain["path"] if node_id in nodes],
                "path_links": [link for link in _links() if _link_matches_chain(link, chain)],
            }
        )
    return compact_json({"count": len(enriched), "service_chains": enriched})


@mcp.tool()
def query_ne_dependency(ne_id: str, max_depth: int = 3) -> str:
    """Query upstream and downstream topology dependencies from a network element."""
    nodes = _node_map()
    if ne_id not in nodes:
        return compact_json({"ne_id": ne_id, "error": "Network element not found."})

    graph = _adjacency()
    visited = {ne_id}
    queue = deque([(ne_id, 0)])
    dependencies = []
    while queue:
        current, depth = queue.popleft()
        if depth >= max_depth:
            continue
        for link in graph.get(current, []):
            target = link["target"]
            dependencies.append(
                {
                    "from": current,
                    "to": target,
                    "depth": depth + 1,
                    "link_type": link.get("type"),
                    "link_status": link.get("status"),
                    "target_type": nodes.get(target, {}).get("type"),
                    "target_name": nodes.get(target, {}).get("name"),
                }
            )
            if target not in visited:
                visited.add(target)
                queue.append((target, depth + 1))

    return compact_json(
        {
            "ne_id": ne_id,
            "root_node": nodes[ne_id],
            "visited_nodes": [nodes[node_id] for node_id in sorted(visited) if node_id in nodes],
            "dependencies": dependencies,
        }
    )


@mcp.tool()
def find_impacted_services(ne_id: str) -> str:
    """Find cells and services whose service chain passes through a network element."""
    chains = _payload().get("service_chains", [])
    impacted = []
    for chain in chains:
        if ne_id in chain.get("path", []):
            impacted.append(
                {
                    "cell_id": chain["cell_id"],
                    "service": chain["service"],
                    "path": chain["path"],
                    "impact_reason": f"{ne_id} is in the service chain.",
                }
            )
    return compact_json({"ne_id": ne_id, "impacted_count": len(impacted), "impacted_services": impacted})


@mcp.tool()
def find_degraded_paths(cell_id: str) -> str:
    """Find degraded or congested links in a cell service chain."""
    chains = _payload().get("service_chains", [])
    links = _links()
    degraded_status = {"degraded", "congested", "down"}
    findings = []
    for chain in chains:
        if chain.get("cell_id") != cell_id:
            continue
        for link in links:
            if _link_matches_chain(link, chain) and link.get("status") in degraded_status:
                findings.append(link)
    return compact_json({"cell_id": cell_id, "degraded_link_count": len(findings), "degraded_links": findings})


if __name__ == "__main__":
    mcp.run(transport="stdio")
