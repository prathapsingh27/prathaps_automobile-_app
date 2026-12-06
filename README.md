# 🤖 RoboBuild Studio

Streamlit app for students to build robot and automobile prototypes.

**Features**
- Step-by-step build guides, parts list (BOM), tools, safety notes, progress tracker
- 3D model beside every guide (built-in three.js templates, exploded view, or upload your own `.glb`)
- Gemini AI mentor chat + "Explain this step deeper"
- **Auto-update:** every `UPDATE_INTERVAL_DAYS` (default 7) the app asks Gemini (with Google Search grounding) for newly introduced robots / vehicles and shows them in *What's New*
- One click turns any new model into a safe, small-scale student build guide (saved to the catalogue)

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then put your key in it
streamlit run app.py
```
Get a free key at https://aistudio.google.com/app/apikey

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repo (`secrets.toml` is git-ignored).
2. Go to https://share.streamlit.io → **New app** → pick the repo, branch, and `app.py`.
3. **Advanced settings → Secrets**, paste:
   ```toml
   GEMINI_API_KEY = "your-key"
   GEMINI_MODEL = "gemini-2.5-flash"
   UPDATE_INTERVAL_DAYS = 7
   ```
4. Deploy.

> Note: Community Cloud storage is ephemeral. Auto-updates and AI-generated guides are kept in the `*.json` files
> and reset when the app restarts/redeploys. For permanent storage, swap the JSON helpers in
> `catalog.py` and `updater.py` for Google Sheets, Supabase or Firestore.

## Project layout (all files live in the repo root - upload them ALL, including the hidden `.streamlit` folder is optional)
```
app.py                   main UI
gemini_client.py         Gemini calls (chat, deep-dive, guide generation, search grounding)
updater.py               scheduled "what's new" refresh
catalog.py               loads built-in + AI-generated guides
viewer3d.py + viewer_template.html   3D viewer
prototypes.json          built-in guides (edit build_catalog.py to change)
updates.json / generated_prototypes.json   auto-updated data
requirements.txt
```
Add your own guide: edit `build_catalog.py`, run `python build_catalog.py`.
