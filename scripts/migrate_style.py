"""One-off migration: add style columns to projects table and seed default presets."""
from sqlalchemy import create_engine, text

DEFAULT = (
    '[{"id": "live_action", "name": "\uc2e4\uc0ac", '
    '"prompt": "Photorealistic, raw photo, shot on 35mm lens, realistic skin texture, natural lighting, cinematic live-action footage"},'
    '{"id": "anime", "name": "\uba74\ud654", '
    '"prompt": "anime style, Japanese animation, cel shaded, vibrant colors, hand-drawn illustration, Studio Ghibli style"}]'
)

e = create_engine("sqlite:///storage/app.db")
conn = e.connect()
rows = [r[1] for r in conn.execute(text("PRAGMA table_info(projects)"))]
print("columns:", rows)

if "style" not in rows:
    conn.execute(text("ALTER TABLE projects ADD COLUMN style VARCHAR(64)"))
    print("added style column")
if "style_presets" not in rows:
    conn.execute(text("ALTER TABLE projects ADD COLUMN style_presets JSON"))
    print("added style_presets column")

conn.execute(text("UPDATE projects SET style_presets = :p WHERE style_presets IS NULL"),
             {"p": DEFAULT})
conn.execute(text("UPDATE projects SET style = 'live_action' WHERE style IS NULL"))
conn.commit()
print("seeded defaults")
conn.close()