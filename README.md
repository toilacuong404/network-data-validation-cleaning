# Network Data Validation and Cleaning

A Python pipeline for validating, auditing, and cleaning edge-list data before
network analysis. The current example uses the CA-AstroPh co-authorship network.

## Input

The pipeline accepts a whitespace-separated edge list with two columns:

```text
source target
0 1
1 0
```

The file may be plain text (`.txt`) or gzip-compressed (`.txt.gz`). Lines
starting with `#` are treated as comments. Node IDs are expected to be
non-negative integers.

### CA-AstroPh dataset

CA-AstroPh is a collaboration network of authors of papers submitted to the
Astrophysics category on arXiv. Dataset details and citation information are
available on the [Stanford SNAP dataset page](https://snap.stanford.edu/data/ca-AstroPh.html).
The downloadable edge list is hosted at
[`ca-AstroPh.txt.gz`](https://snap.stanford.edu/data/ca-AstroPh.txt.gz).

Raw data is intentionally excluded from this repository. From the project root,
download the dataset into the expected local path with PowerShell:

```powershell
New-Item -ItemType Directory -Force data/raw | Out-Null
Invoke-WebRequest `
  -Uri "https://snap.stanford.edu/data/ca-AstroPh.txt.gz" `
  -OutFile "data/raw/ca-AstroPh.txt.gz"
```

The `data/raw/` directory is ignored by Git. Do not commit the downloaded
dataset.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

Use the default CA-AstroPh input path:

```powershell
python main.py
```

Or provide a different edge-list file and, optionally, a different output path:

```powershell
python main.py --input data/samples/small_edges.txt
python main.py `
  --input "D:\datasets\my-network.txt.gz" `
  --output "D:\results\my-network-cleaned.csv"
```

`--input` defaults to `data/raw/ca-AstroPh.txt.gz`. `--output` defaults to
`data/processed/cleaned_undirected_edges.csv`.

## Pipeline

1. Read the input edge list without modifying the source file.
2. Audit invalid or missing node IDs, self-loops, duplicate directed edges, and
   directed edges that lack their reverse edge.
3. Write a validation summary and detailed findings to `reports/validation/`.
4. Exclude rows with invalid IDs and remove self-loops.
5. Deduplicate directed edges, then check reverse-edge consistency.
6. Represent each remaining relationship as `(min(source, target),
   max(source, target))` and deduplicate those undirected pairs.
7. Save the cleaned undirected edge list to the selected output path.

An edge missing its reverse is reported for review; it is not discarded solely
for being one-way.

## Outputs

Each run prints validation samples and cleaning counts to the terminal, and
produces:

- `reports/validation/summary.csv` — number of findings and status for each
  validation rule.
- `reports/validation/self_loop.csv`,
  `reports/validation/duplicate_directed_edge.csv`,
  `reports/validation/missing_reverse_edge.csv`, and
  `reports/validation/invalid_id_rows.csv` — rows flagged by each rule.
- `data/processed/cleaned_undirected_edges.csv` — final unique undirected
  `(source, target)` pairs.

Generated processed data is also excluded from Git.

## CA-AstroPh Results

Using the local CA-AstroPh input file, the pipeline processed **396,160 input
records** and reported:

| Check / result | Count |
| --- | ---: |
| Invalid node-ID rows | 0 |
| Self-loop rows | 60 |
| Duplicate directed-edge rows in validation | 0 |
| Edges missing a reverse edge | 0 |
| Duplicate canonical undirected rows removed during cleaning | 198,050 |
| Final unique undirected edges | 198,050 |

These are results from this pipeline run on the downloaded file; they are
included as a reproducible project result, not as a guarantee for modified
input data.

## Synthetic test input

The repository includes `data/samples/small_edges.txt`, a tiny synthetic
edge list with examples of a repeated edge, a self-loop, a missing reverse
edge, and an invalid ID. Run it with:

```powershell
python main.py --input data/samples/small_edges.txt
```

This fixture is synthetic test data; the real CA-AstroPh dataset is not stored
in the repository.
