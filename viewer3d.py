"""3D viewer: procedural three.js models (no external assets) + optional GLB upload."""
import base64
from pathlib import Path

import streamlit as st



def _show_html(html, height):
    """Use st.iframe on new Streamlit versions, fall back to components.html on older ones."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=height)


TEMPLATE = (Path(__file__).parent / "viewer_template.html").read_text(encoding="utf-8")


def render_procedural(shape="rover", color="#22d3ee", explode=0.0, rotate=True, height=460):
    html = (
        TEMPLATE.replace("__SHAPE__", shape)
        .replace("__COLOR__", color)
        .replace("__EXPLODE__", str(float(explode)))
        .replace("__ROTATE__", "true" if rotate else "false")
    )
    _show_html(html, height)


def render_glb(file_bytes, height=460):
    b64 = base64.b64encode(file_bytes).decode()
    html = f"""
    <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.5.0/model-viewer.min.js"></script>
    <model-viewer src="data:model/gltf-binary;base64,{b64}" camera-controls auto-rotate
      shadow-intensity="1" style="width:100%;height:{height-10}px;background:#0b1220;border-radius:8px"></model-viewer>
    """
    _show_html(html, height)
