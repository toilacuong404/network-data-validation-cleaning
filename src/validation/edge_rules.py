import pandas as pd;

def find_self_loop_rows(
    edges: pd.DataFrame,  
) -> pd.DataFrame:
    '''
    Find edges where source and target are the same node.
    Does not modify the input DataFrame.
    '''
    boolMask = edges["source"] == edges["target"];
    return edges.loc[boolMask].copy();

def find_duplicate_directed_edge_rows(
    edges: pd.DataFrame,
) -> pd.DataFrame:
    '''
    Find repeated directed edges (source, target).
    Does not treat (A, B) and (B, A) as duplicates
    '''
    
    boolMask = edges.duplicated(
        subset=["source", "target"],
        keep=False,
    )
    return edges.loc[boolMask].copy()

def find_missing_reverse_edge_rows(
    edges: pd.DataFrame,
) -> pd.DataFrame:
    """
    Find edges that do not have their corresponding reverse edge.
    Example:
        (A, B) must have (B, A).
    The input DataFrame is not modified.
    """
    
    # lấy 2 cột và loại bỏ các dòng trùng cùng chiều
    uniqueEdges = edges[["source", "target"]].drop_duplicates();
    
    #tạo DF mới chứa danh sách cạnh đảo chiều
    #Vd; (A, B) -> (B, A)
    reverseEdges = uniqueEdges.rename(
        columns= {  
            "source": "target",
            "target": "source"
    })
    
    # Bước 3: Đối chiếu hai danh sách cạnh.
    # Nếu một cạnh không tìm thấy cạnh đảo chiều,
    # cột _merge sẽ mang giá trị "left_only".
    merged = uniqueEdges.merge(
        reverseEdges,
        on = ["source", "target"],
        how = "left",
        indicator = True,
        validate="1:1"
    )
    
    #Chỉ lấy những cạnh không tìm thấy chiều đảo ngược.
    missingEdges = merged.loc[
        merged["_merge"] == "left_only", 
        ["source", "target"],
    ].copy()

    return missingEdges.reset_index(drop=True)

def find_invalid_node_id_rows(
    df: pd.DataFrame,
    min_id: int = 0,
    valid_nodes: set[int] | None = None,
) -> pd.DataFrame:
    """
    Trả về các dòng có source hoặc target không hợp lệ về định dạng,
    miền giá trị (>= min_id), hoặc không nằm trong tập valid_nodes (nếu có).
    """
    src_num = pd.to_numeric(df["source"], errors="coerce")
    tgt_num = pd.to_numeric(df["target"], errors="coerce")

    # 1. Lỗi thiếu dữ liệu hoặc không phải số (format)
    invalid_format = (
        src_num.isna()
        | tgt_num.isna()
        | (src_num % 1 != 0)
        | (tgt_num % 1 != 0)
    ).fillna(False)

    # 2. Lỗi miền giá trị (domain / range)
    invalid_range = ((src_num < min_id) | (tgt_num < min_id)).fillna(False)

    # 3. Lỗi tham chiếu (membership - chỉ chạy nếu truyền vào tập valid_nodes độc lập)
    if valid_nodes is not None:
        invalid_membership = (
            ~src_num.isin(valid_nodes) | ~tgt_num.isin(valid_nodes)
        ).fillna(False)
    else:
        invalid_membership = pd.Series(False, index=df.index)

    invalid_mask = (invalid_format | invalid_range | invalid_membership).fillna(False)
    result = df.loc[invalid_mask].copy()

    # (Tùy chọn) Gắn lý do lỗi cụ thể để dễ điều tra trong file CSV report
    reasons = []
    for idx in result.index:
        r = []
        if invalid_format.loc[idx]:
            r.append("invalid_format_or_null")
        if invalid_range.loc[idx]:
            r.append(f"id_below_{min_id}")
        if invalid_membership.loc[idx]:
            r.append("not_in_valid_nodes")
        reasons.append("|".join(r))
    result["invalid_reason"] = reasons

    return result

def remove_self_loops(
    edges: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Tách các cạnh self-loop (source == target) ra khỏi tập cạnh đầu vào.

    Trả về một tuple gồm 2 DataFrame độc lập:
        - non_loop_edges: Các cạnh hợp lệ (source != target) để đi tiếp pipeline.
        - self_loop_findings: Các bản ghi self-loop (source == target) dùng để lưu audit.
    """
    required_cols = {"source", "target"}
    
    if not required_cols.issubset(edges.columns):
        raise ValueError(f"Thiếu cột bắt buộc: {required_cols - set(edges.columns)}")
        
    self_loop_mask = edges["source"] == edges["target"];
    
    self_loop_findings = edges.loc[self_loop_mask].copy()
    non_loop_edges = edges.loc[~self_loop_mask].copy()
    
    if len(non_loop_edges) + len(self_loop_findings) != len(edges):
        raise RuntimeError(
            "Vi phạm contract: tổng số bản ghi sau khi tách không khớp đầu vào!"
        )
    return non_loop_edges, self_loop_findings  

def deduplicate_directed_edges(
    edges: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Loại bỏ các cạnh có hướng trùng lặp (source, target), giữ lại bản ghi đầu tiên.

    Trả về một tuple gồm 2 DataFrame độc lập:
        - unique_edges: Các cạnh có hướng duy nhất (giữ lần xuất hiện đầu tiên) để đi tiếp pipeline.
        - duplicate_findings: Các bản ghi trùng lặp dư thừa (từ lần xuất hiện thứ 2 trở đi) dùng để lưu audit.
    """
    if not isinstance(edges, pd.DataFrame):
        raise TypeError("edges phải là một pandas DataFrame")

    required_cols = {"source", "target"}
    if not required_cols.issubset(edges.columns):
        raise ValueError(f"Thiếu cột bắt buộc: {required_cols - set(edges.columns)}")
    
    duplicate_mask = edges.duplicated(
        subset = ["source", "target"],
        keep = "first"
    )
    
    unique_edges = edges.loc[~duplicate_mask].copy()
    duplicate_findings = edges.loc[duplicate_mask].copy()

    if unique_edges.duplicated(
        subset=["source", "target"]
    ).any():
        raise RuntimeError(
            "Vi phạm contract: unique_edges vẫn chứa duplicate directed edges!"
        )
    
    if len(unique_edges) + len(duplicate_findings) != len(edges):
        raise RuntimeError(
            "Vi phạm contract: tổng số bản ghi sau khi tách trùng lặp không khớp đầu vào!"
        )
    return unique_edges, duplicate_findings

def check_reverse_edge_consistency(
    edges: pd.DataFrame
) -> pd.DataFrame:
    """    
    Kiểm tra các directed edges không có reverse edge.
    Trả về findings để audit, không biến đổi input.
    """
    return find_missing_reverse_edge_rows(edges)

def canonicalize_undirected_edges(
    edges: pd.DataFrame
) -> pd.DataFrame:
    """
    Chuẩn hóa các cạnh có hướng thành canonical undirected edges.

    Với mỗi record (source, target), chuẩn hóa thành:
        source = min(source, target)
        target = max(source, target)

    Parameters
    ----------
    edges : pd.DataFrame
        DataFrame chứa ít nhất hai cột 'source' và 'target'.
        Các node IDs phải biểu diễn số nguyên hợp lệ.

    Returns
    -------
    pd.DataFrame
        DataFrame mới với các cạnh được chuẩn hóa.
        Giữ nguyên các cột khác và không thay đổi input.

    Notes
    -----
    - Không deduplicate các canonical pairs.
    - Không loại bỏ self-loops.
    - Không sửa đổi raw input.
    """
    if not isinstance(edges, pd.DataFrame):
        raise TypeError("edges phải là một pandas DataFrame")

    if not {"source", "target"}.issubset(edges.columns):
        raise ValueError("Thiếu cột bắt buộc: 'source' hoặc 'target'")

    # Ép kiểu số cho cả 2 cột cùng lúc để tránh so sánh chuỗi ("10" < "2")
    endpoints = edges[["source", "target"]].apply(pd.to_numeric, errors="raise")

    if endpoints.isna().any().any() or (endpoints % 1 != 0).any().any():
        raise ValueError("source và target phải là số nguyên và không chứa NaN")

    canonical_edges = edges.copy()
    canonical_edges["source"] = endpoints.min(axis=1)
    canonical_edges["target"] = endpoints.max(axis=1)

    return canonical_edges
def deduplicate_canonical_undirected_edges(
    edges: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    '''
    Deduplicate canonical undirected edges.

    Returns:
        unique_undirected_edges:
            DataFrame chứa một bản ghi cho mỗi cặp cạnh vô hướng.
        duplicate_undirected_findings:
            DataFrame chứa các bản ghi trùng được giữ lại để audit.
    '''
    if not isinstance(edges, pd.DataFrame):
        raise TypeError("edges phải là một pandas DataFrame")

    required_cols = {"source", "target"}
    if not required_cols.issubset(edges.columns):
        raise ValueError(f"Thiếu cột bắt buộc: {required_cols - set(edges.columns)}")

    canonical_edges = canonicalize_undirected_edges(edges.copy())
    duplicate_mask = canonical_edges.duplicated(
        subset=["source", "target"],
        keep= "first"
    )
    
    unique_undirected_edges = canonical_edges.loc[
        ~duplicate_mask].copy()
    duplicate_undirected_findings = canonical_edges.loc[
        duplicate_mask].copy()
    
    if len(unique_undirected_edges) + len(duplicate_undirected_findings) != len(edges):
            raise RuntimeError(
                "Vi phạm contract: tổng số bản ghi sau khi tách trùng lặp không khớp đầu vào!"
        )    
    
    if unique_undirected_edges.duplicated(
        subset=["source", "target"]
    ).any():
        raise RuntimeError(
        "Vi phạm contract: unique_undirected_edges vẫn chứa duplicate canonical edges!"
    )
    return unique_undirected_edges, duplicate_undirected_findings