import pandas as pd
from src.validation.edge_rules import find_invalid_node_id_rows
from src.validation.report import count_unique_failed_records
from src.validation.edge_rules import remove_self_loops
from src.validation.edge_rules import deduplicate_directed_edges
from src.validation.edge_rules import canonicalize_undirected_edges
from src.validation.edge_rules import deduplicate_canonical_undirected_edges
# 1. Tạo DataFrame giả lập bao phủ các loại lỗi
mock_data = pd.DataFrame({
    "source": ["0", "10", "abc", "-5", "12.5", None, "99", "20"],
    "target": ["1", "20", "30", "40", "50", "60", "100", "-1"],
    "source_row": [0, 1, 2, 3, 4, 5, 6, 7]
}, dtype="string")

# edges = pd.DataFrame({
#     "source": [8, 3, 5],
#     "target": [2, 7, 5],
# })

# print(canonicalize_undirected_edges(edges))
import pandas as pd

edges = pd.DataFrame({
    "source": [2, 8, 3, 7, 4],
    "target": [8, 2, 7, 3, 9],
})

unique_edges, duplicate_findings = deduplicate_canonical_undirected_edges(edges)

edges = pd.DataFrame({
    "source": [1, 3, 5],
    "target": [2, 4, 6],
})

unique_edges, duplicate_findings = deduplicate_canonical_undirected_edges(edges)

edges = pd.DataFrame({
    "source": [1, 3, 5],
    "target": [2, 4, 6],
})

unique_edges, duplicate_findings = deduplicate_canonical_undirected_edges(edges)

assert len(unique_edges) == 3
assert len(duplicate_findings) == 0

assert not unique_edges.duplicated(
    subset=["source", "target"]
).any()

assert len(unique_edges) + len(duplicate_findings) == len(edges)