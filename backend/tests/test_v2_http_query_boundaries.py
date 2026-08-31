import ast
from pathlib import Path


V2_HTTP_ROOT = Path(__file__).resolve().parents[1] / "interfaces" / "api" / "v2"


def test_v2_http_adapters_do_not_query_model_managers_directly() -> None:
    """ADR 0001: HTTP adapters read through application query seams."""

    violations: list[str] = []
    for source_path in sorted(V2_HTTP_ROOT.glob("*.py")):
        tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "objects":
                violations.append(f"{source_path.name}:{node.lineno}")

    assert violations == [], (
        "V2 HTTP adapters must not access Django model managers directly; "
        "move reads and visibility rules to application/queries: "
        + ", ".join(violations)
    )
