from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Sequence, Set


IdGraph = Dict[int, List[int]]


def _unique_sorted(values: Iterable[int]) -> List[int]:
    return sorted(set(values))


def convert_edger_to_id_graph(raw_edger: Mapping[str, Sequence[str]], id_lookup: Mapping[str, int]) -> IdGraph:
    graph: IdGraph = {}
    for raw_head, raw_neighbors in raw_edger.items():
        if raw_head not in id_lookup:
            continue

        head = id_lookup[raw_head]
        neighbors = []
        seen = set()
        for raw_neighbor in raw_neighbors:
            if raw_neighbor not in id_lookup:
                continue
            neighbor = id_lookup[raw_neighbor]
            if neighbor in seen:
                continue
            seen.add(neighbor)
            neighbors.append(neighbor)
        graph[head] = neighbors
    return graph


@dataclass(frozen=True)
class HypergraphBuildResult:
    nodes: List[int]
    hyperedges: List[List[int]]
    hyperedge_index: List[List[int]]
    knowledge_graph: IdGraph
    similar_entities: List[int]
    hidden_entities: List[int]


class EntitySimilaritySearchTool:
    def __init__(self, max_entities: int = 8):
        self.max_entities = max(0, max_entities)

    def search(self, seeds: Sequence[int], graph: Mapping[int, Sequence[int]]) -> List[int]:
        if self.max_entities == 0:
            return []

        seed_set = set(seeds)
        scores = {}
        for seed in seeds:
            for candidate in graph.get(seed, []):
                if candidate in seed_set:
                    continue
                scores[candidate] = scores.get(candidate, 0) + 1

        ranked = sorted(scores, key=lambda node: (-scores[node], node))
        return ranked[: self.max_entities]


class HyperedgeRetrievalTool:
    def __init__(self, max_neighbors: int = 32):
        self.max_neighbors = max(0, max_neighbors)

    def retrieve(self, entities: Sequence[int], graph: Mapping[int, Sequence[int]]) -> List[List[int]]:
        hyperedges = []
        for entity in _unique_sorted(entities):
            neighbors = list(graph.get(entity, []))[: self.max_neighbors]
            hyperedge = [entity]
            for neighbor in neighbors:
                if neighbor not in hyperedge:
                    hyperedge.append(neighbor)
            hyperedges.append(hyperedge)
        return hyperedges


class HiddenEntityDiscoveryTool:
    def __init__(self, max_entities: int = 8):
        self.max_entities = max(0, max_entities)

    def discover(self, seeds: Sequence[int], graph: Mapping[int, Sequence[int]]) -> List[int]:
        if self.max_entities == 0:
            return []

        seed_set = set(seeds)
        connector_counts = {}
        for seed in seeds:
            for candidate in graph.get(seed, []):
                if candidate in seed_set:
                    continue
                connector_counts.setdefault(candidate, set()).add(seed)

        ranked = sorted(
            (
                (candidate, connected_seeds)
                for candidate, connected_seeds in connector_counts.items()
                if len(connected_seeds) >= 2
            ),
            key=lambda item: (-len(item[1]), item[0]),
        )
        return [candidate for candidate, _ in ranked[: self.max_entities]]


class AgenticHypergraphBuilder:
    def __init__(
        self,
        max_similar_entities: int = 8,
        max_neighbors_per_hyperedge: int = 32,
        max_hidden_entities: int = 8,
    ):
        self.entity_similarity_search = EntitySimilaritySearchTool(max_similar_entities)
        self.hyperedge_retrieval = HyperedgeRetrievalTool(max_neighbors_per_hyperedge)
        self.hidden_entity_discovery = HiddenEntityDiscoveryTool(max_hidden_entities)

    def build(self, extracted_entities: Sequence[int], graph: Mapping[int, Sequence[int]]) -> HypergraphBuildResult:
        seeds = _unique_sorted(extracted_entities)
        if not seeds:
            return HypergraphBuildResult([], [], [[], []], {}, [], [])

        similar_entities = self.entity_similarity_search.search(seeds, graph)
        hidden_entities = self.hidden_entity_discovery.discover(seeds, graph)
        query_entities = _unique_sorted([*seeds, *similar_entities, *hidden_entities])
        hyperedges = self._dedupe_hyperedges(self.hyperedge_retrieval.retrieve(query_entities, graph))

        nodes = _unique_sorted(node for hyperedge in hyperedges for node in hyperedge)
        knowledge_graph = {
            node: [neighbor for neighbor in graph.get(node, []) if neighbor in nodes]
            for node in nodes
        }
        hyperedge_index = self._to_hyperedge_index(hyperedges)

        return HypergraphBuildResult(
            nodes=nodes,
            hyperedges=hyperedges,
            hyperedge_index=hyperedge_index,
            knowledge_graph=knowledge_graph,
            similar_entities=similar_entities,
            hidden_entities=hidden_entities,
        )

    @staticmethod
    def _dedupe_hyperedges(hyperedges: Sequence[Sequence[int]]) -> List[List[int]]:
        seen: Set[tuple] = set()
        deduped = []
        for hyperedge in hyperedges:
            key = tuple(hyperedge)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(list(hyperedge))
        return deduped

    @staticmethod
    def _to_hyperedge_index(hyperedges: Sequence[Sequence[int]]) -> List[List[int]]:
        node_ids = []
        hyperedge_ids = []
        for hyperedge_id, hyperedge in enumerate(hyperedges):
            for node in hyperedge:
                node_ids.append(node)
                hyperedge_ids.append(hyperedge_id)
        return [node_ids, hyperedge_ids]
