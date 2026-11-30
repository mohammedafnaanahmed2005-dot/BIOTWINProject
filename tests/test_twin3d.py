"""Tests for 3D Digital Twin organ registry, Plotly figure, and GLB fallback."""

from __future__ import annotations

from pathlib import Path

from src.twin3d.organ_registry import ORGAN_REGISTRY, get_organ_spec, list_organ_keys
from src.twin3d.plotly_twin import build_digital_twin_figure
from src.twin3d.threejs_viewer import find_glb_model


def test_organ_registry_completeness():
    keys = list_organ_keys()
    # Registry now has 10 organs: 7 anatomical + Intestines + Skeleton + Muscular + Skin
    assert len(keys) == 10
    # Core organs present
    for expected in ("Brain", "Heart", "Lungs", "Liver", "Kidneys", "Stomach", "Intestines"):
        assert expected in keys, f"{expected} missing from organ registry"
    # Structural systems present
    assert "Skeleton" in keys
    assert "Muscular" in keys
    assert "Skin" in keys
    # Validate new fields on Heart
    heart = get_organ_spec("Heart")
    assert heart.organ_id == "organ_heart"
    assert heart.system_group == "Cardiovascular"
    assert "ldl" in heart.biomarker_keys
    # Validate new fields on Brain
    brain = get_organ_spec("Brain")
    assert brain.organ_id == "organ_brain"
    assert brain.system_group == "Nervous"
    # Intestines are present
    intestines = get_organ_spec("Intestines")
    assert intestines.organ_id == "organ_intestines"
    assert len(ORGAN_REGISTRY) == 10


def test_plotly_3d_figure_builds_with_camera_presets():
    for preset in ("Front", "Back", "3/4 Isometric", "Reset"):
        fig = build_digital_twin_figure(selected_organ="Liver", camera_preset=preset)
        assert len(fig.data) > 10
        assert fig.layout.scene.camera is not None


def test_glb_fallback_when_missing():
    assert find_glb_model(Path("assets/nonexistent_model.glb")) is None
