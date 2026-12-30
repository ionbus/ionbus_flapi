"""Refresh the installed Flapi source map locally before tagging a release."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import tomllib
from graphify.analyze import god_nodes, surprising_connections
from graphify.build import build
from graphify.cluster import cluster, label_communities_by_hub, score_all
from graphify.export import to_html, to_json
from graphify.extract import extract
from graphify.manifest import save_manifest
from graphify.report import generate
from ionbus_build.release.files import selected

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "graphify-out"


def refresh(work: Path) -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    paths = [
        ROOT / name
        for name in sorted(selected(ROOT, config["tool"]["ionbus-build"]))
        if name.endswith((".py", ".js", ".md"))
        and not name.startswith("graphify-out/")
    ]
    result = extract(paths, root=ROOT, cache_root=work, parallel=False)
    graph = build([result], root=ROOT)
    groups = cluster(graph, cache_dir=work)
    labels = label_communities_by_hub(graph, groups)
    report = generate(
        graph,
        groups,
        score_all(graph, groups),
        labels,
        god_nodes(graph),
        surprising_connections(graph, groups),
        {
            "total_files": len(paths),
            "total_words": sum(
                len(p.read_text("utf-8").split()) for p in paths
            ),
        },
        {},
        "ionbus_flapi",
    )
    (work / "GRAPH_REPORT.md").write_text(report, encoding="utf-8")
    if not to_json(
        graph, groups, str(work / "graph.json"), community_labels=labels
    ):
        raise RuntimeError("Graph export failed")
    to_html(graph, groups, str(work / "graph.html"), community_labels=labels)
    (work / ".graphify_labels.json").write_text(
        json.dumps(labels, indent=2) + "\n", encoding="utf-8"
    )
    save_manifest(
        {"code": [str(path) for path in paths]},
        str(work / "manifest.json"),
        root=ROOT,
        kind="ast",
    )
    names = (
        "GRAPH_REPORT.md",
        "graph.json",
        "graph.html",
        ".graphify_labels.json",
        "manifest.json",
    )
    for name in names:
        text = (work / name).read_text("utf-8")
        if not text or str(ROOT) in text or str(work) in text:
            raise ValueError(
                f"Empty or machine-specific graph output in {name}"
            )
    OUTPUT.mkdir(exist_ok=True)
    for name in names:
        (OUTPUT / name).write_bytes((work / name).read_bytes())
    print(
        f"Indexed {len(paths)} files, {len(graph)} nodes, {graph.number_of_edges()} edges"
    )


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        refresh(Path(directory))
