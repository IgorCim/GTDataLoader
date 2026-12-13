"""Public contracts and architectural boundaries introduced in Stage 1."""

import ast
import inspect
from pathlib import Path
import pytest
import gtdataloader
from gtdataloader import api


@pytest.mark.parametrize(
    "name, expected",
    [
        (
            "download_tsyganenko_inputs",
            "(start, end, output_dir, *, model='96', timeout=30, attempts=3)",
        ),
        (
            "download_ta15_inputs",
            "(start, end, output_dir, *, allow_interpolated=False, timeout=30, attempts=3)",
        ),
        (
            "download_atmosphere_inputs",
            "(start, end, output_dir, *, timeout=30, attempts=3, dataset='auto', cache_dir=None)",
        ),
        ("load_inputs", "(path, model)"),
        ("load_ta15_inputs", "(path)"),
        ("load_atmosphere_inputs", "(path)"),
    ],
)
def test_original_public_signatures(name, expected):
    assert str(inspect.signature(getattr(api, name))) == expected


@pytest.mark.parametrize(
    "layer, forbidden",
    [
        ("sources", {"parsers", "converters", "exporters", "services", "compat"}),
        ("parsers", {"sources", "storage", "converters", "exporters", "services", "compat"}),
        ("converters", {"sources", "storage", "exporters", "services", "compat"}),
        ("storage", {"sources", "parsers", "converters", "exporters", "services", "compat"}),
        (
            "validation",
            {"sources", "storage", "parsers", "converters", "exporters", "services", "compat"},
        ),
    ],
)
def test_layer_dependencies_do_not_recreate_the_monolith(layer, forbidden):
    root = Path(gtdataloader.__file__).resolve().parent
    for path in (root / layer).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            imports = (
                [node.module]
                if isinstance(node, ast.ImportFrom)
                else [x.name for x in node.names] if isinstance(node, ast.Import) else []
            )
            for name in imports:
                if name and name.startswith("gtdataloader."):
                    assert (
                        name.split(".")[1] not in forbidden
                    ), f"{path}: forbidden dependency {name}"
                assert not name or not name.startswith("gtsimulation"), f"{path}: GT dependency"
