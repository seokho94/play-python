"""에러 해설(AC-04, AC-11)."""

import pytest
from typer.testing import CliRunner

from play.cli import app
from play.config import REPO_ROOT
from play.content.errors import REQUIRED_KEYS, find_guide, load_error_guides
from play.content.loader import ContentError
from play.executor.base import ExecError

GUIDES = load_error_guides(REPO_ROOT / "content" / "errors.yaml")


def test_저장소_errors_yaml에_필수_키가_모두_있다():
    assert set(REQUIRED_KEYS) <= set(GUIDES)


def test_필수_키가_빠지면_실패(tmp_path):
    path = tmp_path / "errors.yaml"
    path.write_text("NameError:\n  title: a\n  explain: b\n  hint: c\n", encoding="utf-8")
    with pytest.raises(ContentError, match="필수 해설이 없다: SyntaxError"):
        load_error_guides(path)


def test_필드가_빠지면_키와_필드를_알린다(tmp_path):
    path = tmp_path / "errors.yaml"
    path.write_text("NameError:\n  title: a\n  explain: b\n", encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_error_guides(path)
    assert info.value.messages == [f"{path}: NameError.hint: 필수 필드"]


@pytest.mark.parametrize(
    ("passed", "status", "error", "key"),
    [
        (True, "ok", None, None),
        (False, "ok", None, None),
        (False, "timeout", None, "Timeout"),
        (False, "memory", None, "MemoryLimit"),
        (False, "error", ExecError(type="NameError", message="m"), "NameError"),
        (False, "error", ExecError(type="RecursionError", message="m"), "_default"),
        (False, "error", ExecError(type="CodeTooLarge", message="m"), "CodeTooLarge"),
    ],
)
def test_찾는_순서(passed, status, error, key):
    guide = find_guide(GUIDES, passed, status, error)
    assert (guide["key"] if guide else None) == key


def test_content_check가_errors_yaml을_검사한다(tmp_path):  # AC-04
    content = tmp_path / "content"
    (content / "chapters").mkdir(parents=True)
    (content / "errors.yaml").write_text("{}\n", encoding="utf-8")
    result = CliRunner().invoke(app, ["content", "check", "--content-dir", str(content)])
    assert result.exit_code == 1
    assert "필수 해설이 없다" in result.output
