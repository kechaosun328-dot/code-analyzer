"""Tests for Tarjan SCC cycle detection and PageRank."""

import unittest

from codegraph.graph import find_cycles, pagerank, strongly_connected_components


class TestStronglyConnectedComponents(unittest.TestCase):
    def test_acyclic_graph_has_singleton_components(self):
        graph = {"a": ["b"], "b": ["c"], "c": []}
        components = strongly_connected_components(graph)
        self.assertEqual(sorted(map(sorted, components)), [["a"], ["b"], ["c"]])
        self.assertEqual(find_cycles(graph), [])

    def test_two_node_cycle(self):
        graph = {"a": ["b"], "b": ["a"], "c": ["a"]}
        self.assertEqual(find_cycles(graph), [["a", "b"]])

    def test_three_node_cycle_with_tail(self):
        graph = {"a": ["b"], "b": ["c"], "c": ["a"], "d": ["a"], "e": []}
        self.assertEqual(find_cycles(graph), [["a", "b", "c"]])

    def test_self_loop_is_a_cycle(self):
        graph = {"a": ["a"], "b": []}
        self.assertEqual(find_cycles(graph), [["a"]])

    def test_two_independent_cycles(self):
        graph = {"a": ["b"], "b": ["a"], "x": ["y"], "y": ["x"]}
        self.assertEqual(find_cycles(graph), [["a", "b"], ["x", "y"]])

    def test_empty_graph(self):
        self.assertEqual(find_cycles({}), [])
        self.assertEqual(strongly_connected_components({}), [])

    def test_deep_chain_does_not_hit_recursion_limit(self):
        size = 5000
        graph = {f"m{i}": [f"m{i + 1}"] for i in range(size)}
        graph[f"m{size}"] = []
        self.assertEqual(find_cycles(graph), [])


class TestPageRank(unittest.TestCase):
    def test_empty_graph(self):
        self.assertEqual(pagerank({}), {})

    def test_most_imported_module_ranks_highest(self):
        graph = {"app": ["core"], "cli": ["core"], "core": [], "util": ["core"]}
        ranks = pagerank(graph)
        self.assertEqual(max(ranks, key=ranks.get), "core")
        self.assertEqual(ranks["core"], 1.0)  # normalised maximum

    def test_all_scores_between_zero_and_one(self):
        graph = {"a": ["b"], "b": ["a"], "c": ["a"]}
        for score in pagerank(graph).values():
            self.assertGreater(score, 0)
            self.assertLessEqual(score, 1.0)


if __name__ == "__main__":
    unittest.main()
