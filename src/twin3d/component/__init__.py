"""Custom bidirectional Streamlit component wrapping the Three.js WebGL Anatomy Viewer.

This module uses st.components.v1.declare_component to serve the entire
Three.js WebGL viewer as a custom component. The component HTML/JS is located at
src/twin3d/component/ and all GLB assets are in src/twin3d/component/assets/.

Bidirectional messaging:
  Python → JS:  props passed as the component's render args
  JS → Python:  the component's return value (setComponentValue messages)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import streamlit.components.v1 as components

_COMPONENT_DIR = Path(__file__).parent.resolve()
_ASSETS_DIR = _COMPONENT_DIR / "assets"

# Register the component: Streamlit will serve index.html from _COMPONENT_DIR
_biotwin_3d_component = components.declare_component(
    "biotwin_anatomy_viewer",
    path=str(_COMPONENT_DIR),
)


def has_anatomical_assets() -> bool:
    """Return True if the primary Z-Anatomy body.glb asset is packaged."""
    body_path = _ASSETS_DIR / "body.glb"
    return body_path.exists() and body_path.stat().st_size > 100_000


def render_anatomy_viewer(
    *,
    selected_organ: str = "Heart",
    view_mode: str = "realistic",
    camera_preset: str = "full_body",
    visibility: Optional[dict[str, bool]] = None,
    body_opacity: float = 0.88,
    animate_organs: bool = True,
    height: int = 660,
    key: str = "biotwin_3d_viewer",
) -> Optional[dict[str, Any]]:
    """Render the interactive Three.js anatomical viewer.

    Returns the last JS event dict sent from the viewer, or None.
    Shape: {'type': 'organ_selected', 'organ': '<key>' | None}
    """
    default_vis: dict[str, bool] = {
        "Brain": True, "Heart": True, "Lungs": True, "Liver": True,
        "Stomach": True, "Kidneys": True, "Intestines": True,
        "Skeleton": True, "Muscular": True, "Skin": True,
    }
    if visibility:
        default_vis.update(visibility)

    return _biotwin_3d_component(
        selected_organ=selected_organ,
        view_mode=view_mode,
        camera_preset=camera_preset,
        visibility=default_vis,
        body_opacity=float(body_opacity),
        animate_organs=bool(animate_organs),
        height=int(height),
        key=key,
        default=None,
    )
