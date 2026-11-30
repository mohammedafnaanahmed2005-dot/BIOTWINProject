"""Optional Three.js GLB viewer with automatic Plotly 3D fallback."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional


DEFAULT_GLB_RELATIVE_PATH = Path("assets") / "human_twin.glb"


def find_glb_model(glb_path: Optional[Path] = None) -> Optional[Path]:
    """Return Path to a GLB model if present on disk, otherwise None."""
    candidate = glb_path or DEFAULT_GLB_RELATIVE_PATH
    if candidate.exists() and candidate.is_file() and candidate.stat().st_size > 0:
        return candidate
    return None


def build_threejs_html(glb_path: Path, selected_organ: str = "Heart") -> str:
    """Return self-contained Three.js HTML embedding a local GLB model."""
    glb_b64 = base64.b64encode(glb_path.read_bytes()).decode("ascii")
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        body {{ margin: 0; background: #060B18; overflow: hidden; font-family: sans-serif; }}
        #badge {{
          position: absolute; top: 10px; left: 12px; z-index: 10;
          color: #00E5FF; background: rgba(13,23,42,0.85);
          padding: 6px 12px; border-radius: 8px; border: 1px solid rgba(0,229,255,0.35);
          font-size: 12px;
        }}
      </style>
    </head>
    <body>
      <div id="badge">Three.js GLB Mode • Focus: {selected_organ}</div>
      <div id="canvas-container" style="width:100%;height:580px;"></div>
      <script type="module">
        import * as THREE from 'https://unpkg.com/three@0.165.0/build/three.module.js';
        import {{ OrbitControls }} from 'https://unpkg.com/three@0.165.0/examples/jsm/controls/OrbitControls.js';
        import {{ GLTFLoader }} from 'https://unpkg.com/three@0.165.0/examples/jsm/loaders/GLTFLoader.js';

        const container = document.getElementById('canvas-container');
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(45, container.clientWidth / 580, 0.1, 100);
        camera.position.set(0, 1.2, 2.8);

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
        renderer.setSize(container.clientWidth, 580);
        container.appendChild(renderer.domElement);

        const controls = new OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;

        scene.add(new THREE.AmbientLight(0x88eeff, 1.2));
        const dirLight = new THREE.DirectionalLight(0x00e5ff, 1.6);
        dirLight.position.set(2, 4, 3);
        scene.add(dirLight);

        const binary = atob("{glb_b64}");
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);

        const loader = new GLTFLoader();
        loader.parse(bytes.buffer, '', (gltf) => {{
          scene.add(gltf.scene);
        }});

        function animate() {{
          requestAnimationFrame(animate);
          controls.update();
          renderer.render(scene, camera);
        }}
        animate();
      </script>
    </body>
    </html>
    """
