"""Interactive Plotly 3D Digital Twin anatomical visualization."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from src.twin3d.organ_registry import ORGAN_REGISTRY, OrganSpec


CAMERA_PRESETS: dict[str, dict] = {
    "Front": dict(eye=dict(x=0.0, y=2.25, z=0.35), center=dict(x=0.0, y=0.0, z=0.05)),
    "Back": dict(eye=dict(x=0.0, y=-2.25, z=0.35), center=dict(x=0.0, y=0.0, z=0.05)),
    "3/4 Isometric": dict(eye=dict(x=1.55, y=1.65, z=0.55), center=dict(x=0.0, y=0.0, z=0.05)),
    "Reset": dict(eye=dict(x=1.35, y=1.85, z=0.45), center=dict(x=0.0, y=0.0, z=0.05)),
}


def _ellipsoid_mesh(
    cx: float,
    cy: float,
    cz: float,
    rx: float,
    ry: float,
    rz: float,
    n_u: int = 18,
    n_v: int = 14,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate vertices and triangle indices for a smooth 3D ellipsoid."""
    u = np.linspace(0, 2 * np.pi, n_u, endpoint=False)
    v = np.linspace(0, np.pi, n_v)
    uu, vv = np.meshgrid(u, v)

    x = cx + rx * np.cos(uu) * np.sin(vv)
    y = cy + ry * np.sin(uu) * np.sin(vv)
    z = cz + rz * np.cos(vv)

    xf, yf, zf = x.flatten(), y.flatten(), z.flatten()
    i_idx, j_idx, k_idx = [], [], []
    for row in range(n_v - 1):
        for col in range(n_u):
            next_col = (col + 1) % n_u
            p0 = row * n_u + col
            p1 = row * n_u + next_col
            p2 = (row + 1) * n_u + col
            p3 = (row + 1) * n_u + next_col
            i_idx.extend([p0, p1])
            j_idx.extend([p2, p2])
            k_idx.extend([p1, p3])
    return xf, yf, zf, np.array(i_idx), np.array(j_idx), np.array(k_idx)


def _body_silhouette_traces() -> list[go.Mesh3d | go.Scatter3d]:
    """Create a futuristic translucent cyan human silhouette shell + skeletal spine."""
    segments = [
        # Head
        (0.0, 0.0, 1.65, 0.14, 0.16, 0.17),
        # Neck
        (0.0, 0.0, 1.46, 0.065, 0.065, 0.09),
        # Upper Torso / Chest
        (0.0, 0.0, 1.22, 0.27, 0.16, 0.24),
        # Abdomen / Pelvis
        (0.0, 0.0, 0.85, 0.23, 0.14, 0.22),
        # Left & Right Arms
        (-0.34, 0.0, 1.12, 0.065, 0.065, 0.30),
        (0.34, 0.0, 1.12, 0.065, 0.065, 0.30),
        # Left & Right Legs
        (-0.13, 0.0, 0.35, 0.09, 0.09, 0.38),
        (0.13, 0.0, 0.35, 0.09, 0.09, 0.38),
    ]
    traces: list[go.Mesh3d | go.Scatter3d] = []
    for cx, cy, cz, rx, ry, rz in segments:
        x, y, z, ii, jj, kk = _ellipsoid_mesh(cx, cy, cz, rx, ry, rz, n_u=16, n_v=12)
        traces.append(
            go.Mesh3d(
                x=x,
                y=y,
                z=z,
                i=ii,
                j=jj,
                k=kk,
                color="#0EA5E9",
                opacity=0.09,
                hoverinfo="skip",
                showscale=False,
                name="Body Shell",
            )
        )

    # Subtle holographic spine line
    spine_z = np.linspace(0.68, 1.48, 16)
    spine_y = -0.07 + 0.015 * np.sin((spine_z - 0.7) * 5.0)
    spine_x = np.zeros_like(spine_z)
    traces.append(
        go.Scatter3d(
            x=spine_x,
            y=spine_y,
            z=spine_z,
            mode="lines+markers",
            line=dict(color="rgba(0, 229, 255, 0.35)", width=3),
            marker=dict(size=3, color="#00E5FF", opacity=0.5),
            hoverinfo="skip",
            showlegend=False,
            name="Spine",
        )
    )
    return traces


def build_digital_twin_figure(
    selected_organ: str = "Heart",
    camera_preset: str = "Reset",
    organ_status_notes: dict[str, str] | None = None,
) -> go.Figure:
    """Build an interactive 3D Plotly anatomical digital twin figure."""
    fig = go.Figure()

    for trace in _body_silhouette_traces():
        fig.add_trace(trace)

    notes = organ_status_notes or {}

    for organ_key, spec in ORGAN_REGISTRY.items():
        is_selected = organ_key == selected_organ
        opacity = 0.92 if is_selected else 0.48
        centers = (
            [
                (spec.center[0] - spec.pair_offset_x, spec.center[1], spec.center[2]),
                (spec.center[0] + spec.pair_offset_x, spec.center[1], spec.center[2]),
            ]
            if spec.paired
            else [spec.center]
        )

        for idx, (cx, cy, cz) in enumerate(centers):
            x, y, z, ii, jj, kk = _ellipsoid_mesh(
                cx, cy, cz, spec.radii[0], spec.radii[1], spec.radii[2], n_u=20, n_v=14
            )
            fig.add_trace(
                go.Mesh3d(
                    x=x,
                    y=y,
                    z=z,
                    i=ii,
                    j=jj,
                    k=kk,
                    color=spec.color,
                    opacity=opacity,
                    name=organ_key,
                    customdata=[organ_key] * len(x),
                    hovertemplate=(
                        f"<b>{spec.display_name}</b><br>"
                        f"{notes.get(organ_key, 'Click or select to inspect wellness metrics')}"
                        "<extra></extra>"
                    ),
                    showscale=False,
                    lighting=dict(ambient=0.65, diffuse=0.8, specular=0.4),
                )
            )

        # Interactive anchor marker for crisp click/selection feedback
        anchor_x = [c[0] for c in centers]
        anchor_y = [c[1] for c in centers]
        anchor_z = [c[2] for c in centers]
        fig.add_trace(
            go.Scatter3d(
                x=anchor_x,
                y=anchor_y,
                z=anchor_z,
                mode="markers+text" if is_selected else "markers",
                marker=dict(
                    size=10 if is_selected else 6,
                    color="#00E5FF" if is_selected else spec.color,
                    line=dict(color="#FFFFFF", width=2 if is_selected else 0.5),
                    opacity=0.95,
                ),
                text=[organ_key] * len(centers) if is_selected else None,
                textposition="top center",
                textfont=dict(color="#E6F1FF", size=12),
                name=organ_key,
                customdata=[organ_key] * len(centers),
                hovertemplate=(
                    f"<b>{spec.display_name}</b><br>"
                    f"{notes.get(organ_key, 'Wellness region')}"
                    "<extra></extra>"
                ),
                showlegend=False,
            )
        )

    cam = CAMERA_PRESETS.get(camera_preset, CAMERA_PRESETS["Reset"])
    fig.update_layout(
        paper_bgcolor="rgba(6, 11, 24, 0.0)",
        plot_bgcolor="rgba(6, 11, 24, 0.0)",
        margin=dict(l=0, r=0, t=10, b=0),
        height=600,
        showlegend=False,
        scene=dict(
            bgcolor="rgba(6, 11, 24, 0.0)",
            xaxis=dict(visible=False, range=[-0.65, 0.65]),
            yaxis=dict(visible=False, range=[-0.65, 0.65]),
            zaxis=dict(visible=False, range=[-0.05, 1.90]),
            aspectmode="data",
            camera=cam,
        ),
    )
    return fig
