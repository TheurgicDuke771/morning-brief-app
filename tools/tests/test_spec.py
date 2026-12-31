from pathlib import Path

from mbtools import spec


def test_repo_spec_is_valid() -> None:
    assert spec.check() == []


def test_status_must_match_platforms(tmp_path: Path) -> None:
    (tmp_path / "fixtures").mkdir()
    (tmp_path / "features.yaml").write_text(
        "- id: F-999\n  name: x\n  fixtures: []\n  platforms: [apple, android]\n"
        "  status: {apple: done}\n"
    )
    assert any("exactly" in e for e in spec.check_features(tmp_path))
