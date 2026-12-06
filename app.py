"""RoboBuild Studio - Streamlit app for students building robot & automobile prototypes.
Features: step-by-step guides, side-by-side 3D viewer, Gemini AI mentor,
auto-updating feed of new robot / vehicle models, AI-generated build guides."""
import pandas as pd
import streamlit as st

import gemini_client as gc
import updater
from catalog import load_catalog, save_generated
from viewer3d import render_glb, render_procedural

st.set_page_config(page_title="RoboBuild Studio", page_icon="🤖", layout="wide")

st.markdown(
    """
<style>
.block-container{padding-top:1.6rem}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;background:#1b2a45;
      color:#9ddcff;font-size:.8rem;margin-right:6px}
.card{background:#131c2f;border:1px solid #22314f;border-radius:12px;padding:14px 16px;margin-bottom:10px}
</style>
""",
    unsafe_allow_html=True,
)

API_KEY = gc.get_api_key()
MODEL = gc.get_model_name()

try:
    INTERVAL = int(st.secrets.get("UPDATE_INTERVAL_DAYS", 7))
except Exception:
    INTERVAL = 7

# ---- automatic background update (runs at most once per INTERVAL days) ----
if API_KEY and updater.is_due(INTERVAL):
    updater.start_background_refresh(API_KEY, MODEL)

# ---------------------------- sidebar ----------------------------
with st.sidebar:
    st.title("🤖 RoboBuild Studio")
    st.caption("Build robots & vehicle prototypes, step by step.")

    if not API_KEY:
        st.warning("Add a Gemini API key to enable the AI mentor and auto-updates.")
        key = st.text_input("Gemini API key", type="password")
        if key:
            st.session_state["user_api_key"] = key
            st.rerun()
    else:
        st.success("Gemini connected ✅")

    st.divider()
    catalog = load_catalog()
    cat_filter = st.radio("Category", ["All", "Robot", "Automobile"], horizontal=True)
    lvl_filter = st.multiselect("Level", ["Beginner", "Intermediate", "Advanced"])
    st.divider()
    st.subheader("3D viewer")
    explode = st.slider("Exploded view", 0.0, 1.5, 0.0, 0.1)
    rotate = st.toggle("Auto-rotate", True)

    up = updater.load_updates()
    st.divider()
    st.caption(f"Last auto-update check: {up.get('last_checked') or 'never'}")
    if updater.status()["running"]:
        st.info("⏳ Checking for new models…")

filtered = [
    p for p in catalog
    if (cat_filter == "All" or p["category"] == cat_filter)
    and (not lvl_filter or p["level"] in lvl_filter)
]

tab_build, tab_mentor, tab_new, tab_gen = st.tabs(
    ["🛠️ Build Studio", "🧑‍🏫 AI Mentor", "🆕 What's New", "✨ Generate Guide"]
)

# ---------------------------- Build Studio ----------------------------
with tab_build:
    if not filtered:
        st.info("No prototypes match the filters.")
        st.stop()

    labels = {f"{p['name']}  ·  {p['level']}" + ("  ✨AI" if p.get("generated") else ""): p for p in filtered}
    choice = st.selectbox("Choose a prototype", list(labels))
    proj = labels[choice]
    st.session_state["current_project"] = proj

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        st.header(proj["name"])
        st.markdown(
            f"<span class='chip'>{proj['category']}</span><span class='chip'>{proj['level']}</span>"
            f"<span class='chip'>⏱ {proj['time']}</span><span class='chip'>💰 {proj['cost']}</span>",
            unsafe_allow_html=True,
        )
        st.write(proj["summary"])

        with st.expander("🎯 What you will learn", expanded=False):
            for l in proj.get("learn", []):
                st.markdown(f"- {l}")

        with st.expander("🧩 Parts list (Bill of Materials)", expanded=False):
            st.dataframe(pd.DataFrame(proj["parts"]), hide_index=True)
            st.markdown("**Tools:** " + ", ".join(proj.get("tools", [])))

        steps = proj["steps"]
        done = sum(st.session_state.get(f"{proj['id']}-s{i}", False) for i in range(len(steps)))
        st.subheader("📋 Step-by-step build guide")
        st.progress(done / len(steps), text=f"Progress: {done}/{len(steps)} steps complete")

        for i, s in enumerate(steps):
            with st.expander(f"Step {i + 1}: {s['title']}", expanded=(i == done and done < len(steps))):
                st.write(s["detail"])
                if s.get("tip"):
                    st.info(f"💡 {s['tip']}")
                c1, c2 = st.columns([1, 1])
                c1.checkbox("Mark as done", key=f"{proj['id']}-s{i}")
                if c2.button("🔎 Explain deeper (AI)", key=f"deep-{proj['id']}-{i}"):
                    if not API_KEY:
                        st.warning("Add a Gemini API key first.")
                    else:
                        with st.spinner("Asking Gemini…"):
                            try:
                                st.session_state[f"deep-{proj['id']}-{i}-txt"] = gc.explain_step(API_KEY, MODEL, proj, s)
                            except Exception as e:
                                st.error(f"Gemini error: {e}")
                if st.session_state.get(f"deep-{proj['id']}-{i}-txt"):
                    st.markdown(st.session_state[f"deep-{proj['id']}-{i}-txt"])

        if done == len(steps):
            st.balloons()
            st.success("🎉 Prototype complete! Test it, document it, and try an improvement.")

    with right:
        st.subheader("🧊 3D prototype")
        mode = st.radio("View", ["Built-in model", "Upload my own GLB"], horizontal=True, label_visibility="collapsed")
        if mode == "Built-in model":
            render_procedural(proj.get("shape", "rover"), proj.get("color", "#22d3ee"), explode, rotate)
            st.caption("Generic 3D template for this prototype type. Use the sidebar slider for an exploded view.")
        else:
            f = st.file_uploader("Upload a .glb file", type=["glb"])
            if f:
                render_glb(f.getvalue())
            else:
                st.info("Upload a GLB exported from Fusion 360 / Blender / Tinkercad to preview your own design.")
        with st.expander("⚠️ Safety notes", expanded=True):
            for s in proj.get("safety", []):
                st.markdown(f"- {s}")
        if proj.get("sources"):
            with st.expander("📚 Sources used for this AI guide"):
                for s in proj["sources"][:8]:
                    st.markdown(f"- [{s['title']}]({s['url']})")

# ---------------------------- AI Mentor ----------------------------
with tab_mentor:
    proj = st.session_state.get("current_project") or (filtered[0] if filtered else None)
    st.subheader("Ask RoboMentor")
    st.caption(f"Context: {proj['name'] if proj else 'general robotics'}")
    st.session_state.setdefault("chat", [])
    for m in st.session_state["chat"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    q = st.chat_input("e.g. Why does my robot drift to the left?")
    if q:
        if not API_KEY:
            st.warning("Add a Gemini API key in the sidebar first.")
        else:
            with st.chat_message("user"):
                st.markdown(q)
            ctx = ""
            if proj:
                ctx = f"{proj['name']} - {proj['summary']} Parts: " + ", ".join(p["name"] for p in proj["parts"])
            with st.chat_message("assistant"):
                with st.spinner("Thinking…"):
                    try:
                        ans = gc.chat(API_KEY, MODEL, st.session_state["chat"][-10:], q, ctx)
                    except Exception as e:
                        ans = f"⚠️ Gemini error: {e}"
                st.markdown(ans)
            st.session_state["chat"] += [{"role": "user", "content": q}, {"role": "assistant", "content": ans}]
    if st.session_state["chat"] and st.button("Clear chat"):
        st.session_state["chat"] = []
        st.rerun()

# ---------------------------- What's New ----------------------------
with tab_new:
    st.subheader("New robots & vehicles in the world")
    st.caption(f"The app checks the web via Gemini every {INTERVAL} days and lists newly introduced models here.")
    if st.button("🔄 Check for new models now"):
        if not API_KEY:
            st.warning("Add a Gemini API key first.")
        else:
            with st.spinner("Searching the web with Gemini…"):
                try:
                    n = updater.refresh_updates(API_KEY, MODEL)
                    st.success(f"Found {n} items.")
                except Exception as e:
                    st.error(f"Update failed: {e}")
    if updater.status().get("error"):
        st.warning(f"Last background update failed: {updater.status()['error']}")

    up = updater.load_updates()
    if not up["items"]:
        st.info("No updates yet. Add your API key and click the button above.")
    for idx, it in enumerate(up["items"]):
        st.markdown(
            f"<div class='card'><b>{it['name']}</b> <span class='chip'>{it.get('category','')}</span>"
            f"<span class='chip'>{it.get('maker','')}</span><span class='chip'>{it.get('year','')}</span>"
            f"<br>{it.get('why_it_matters','')}<br><i>🎓 Student idea: {it.get('student_project_idea','')}</i></div>",
            unsafe_allow_html=True,
        )
        if st.button("➕ Create a student build guide", key=f"mk-{idx}"):
            if not API_KEY:
                st.warning("Add a Gemini API key first.")
            else:
                with st.spinner("Researching and writing the guide… (30-60 s)"):
                    try:
                        g = gc.generate_guide(API_KEY, MODEL, it["name"], it.get("category", ""))
                        save_generated(g)
                        st.success("Guide created! Open it in the Build Studio tab (marked ✨AI).")
                    except Exception as e:
                        st.error(f"Could not generate guide: {e}")
    if up.get("sources"):
        with st.expander("Sources from the latest check"):
            for s in up["sources"][:10]:
                st.markdown(f"- [{s['title']}]({s['url']})")

# ---------------------------- Generate Guide ----------------------------
with tab_gen:
    st.subheader("Generate a build guide for any model")
    st.write("Type a robot or vehicle (e.g. *Tesla Cybercab*, *Boston Dynamics Atlas*, *quadruped robot dog*). "
             "Gemini researches it and designs a safe, small-scale student version with steps and parts.")
    topic = st.text_input("Model / idea")
    cat = st.selectbox("Type", ["Robot", "Automobile"])
    if st.button("✨ Generate guide", type="primary"):
        if not API_KEY:
            st.warning("Add a Gemini API key first.")
        elif not topic.strip():
            st.warning("Enter a model name.")
        else:
            with st.spinner("Researching and writing the guide… (30-60 s)"):
                try:
                    g = gc.generate_guide(API_KEY, MODEL, topic.strip(), cat)
                    save_generated(g)
                    st.success(f"Created: {g['name']} - find it in the Build Studio tab.")
                    st.json(g, expanded=False)
                except Exception as e:
                    st.error(f"Could not generate guide: {e}")
