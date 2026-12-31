from pathlib import Path
from typing import Any, cast

import pytest
from conftest import load_fixture
from jsonschema.protocols import Validator

from marklassian import markdown_to_adf

FIXTURE_NAMES = sorted(path.stem for path in (Path(__file__).parent / "fixtures").glob("*.json"))


@pytest.mark.parametrize("fixture_name", FIXTURE_NAMES)
def test_fixture_conforms_to_adf_schema(
    fixture_name: str,
    adf_validator: Validator,
) -> None:
    adf_validator.validate(load_fixture(fixture_name))


@pytest.mark.parametrize(
    ("markdown", "expected_top_level_type"),
    [
        ("- [ ] Parent\n  - [x] Child", "taskList"),
        ("- [ ] Parent\n  - Child", "bulletList"),
        ("- [ ] First paragraph\n\n  Second paragraph", "taskList"),
        ("- [ ] Task\n\n  ```python\n  pass\n  ```", "bulletList"),
        ("- [ ]", "taskList"),
        ("-", "bulletList"),
        ("```\n```", "codeBlock"),
        (">", "blockquote"),
    ],
)
def test_edge_case_conforms_to_adf_schema(
    markdown: str,
    expected_top_level_type: str,
    adf_validator: Validator,
) -> None:
    result = cast(dict[str, Any], markdown_to_adf(markdown))

    adf_validator.validate(result)
    assert result["content"][0]["type"] == expected_top_level_type


@pytest.mark.parametrize(
    ("markdown", "expected_text"),
    [
        ("> ## Summary", "## Summary"),
        ("> ---", "---"),
        ("> > Inner", "> Inner"),
        ("> > ### Details", "> ### Details"),
    ],
)
def test_unsupported_blocks_in_quotes_keep_visible_markers(
    markdown: str, expected_text: str, adf_validator: Validator
) -> None:
    result = markdown_to_adf(markdown)
    adf_validator.validate(result)
    quote = result["content"][0]
    assert quote["type"] == "blockquote"
    assert quote["content"] == [
        {"type": "paragraph", "content": [{"type": "text", "text": expected_text}]}
    ]


@pytest.mark.parametrize("prefix", ["> ", "> > "])
def test_quoted_tasks_keep_their_checkbox_states(prefix: str, adf_validator: Validator) -> None:
    result = markdown_to_adf(f"{prefix}- [x] Done\n{prefix}- [ ] Todo")
    adf_validator.validate(result)
    children = result["content"][0]["content"]
    if prefix == "> > ":
        assert children[0]["content"] == [{"type": "text", "text": ">"}]
    assert children[-1]["type"] == "bulletList"
    assert [item["content"][0]["content"][0]["text"] for item in children[-1]["content"]] == [
        "[x] Done",
        "[ ] Todo",
    ]


def test_empty_document_conforms_to_adf_schema(adf_validator: Validator) -> None:
    result = cast(dict[str, Any], markdown_to_adf(""))

    adf_validator.validate(result)
    assert result["content"] == []
