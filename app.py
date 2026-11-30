import json
from pathlib import Path
import streamlit as st
from datetime import datetime
from zoneinfo import ZoneInfo
st.set_page_config(page_title='Fußball-KI V4',page_icon='⚽',layout='wide')
st.title('⚽ Fußball-KI V4')
st.caption('Statistische Ergebnisprognosen • fünf europäische Top-Ligen • Daten: football-data.org')
p=Path(__file__).with_name('predictions.json')
if not p.exists():
 st.info('Noch keine Daten. Starte in GitHub Actions den Workflow „Prognosen aktualisieren“.'); st.stop()
d=json.loads(p.read_text(encoding='utf-8'))
st.caption('Letzte Aktualisierung: '+d['updated'])
for w in d['warnings']: st.warning(w)
leagues=sorted({g['league'] for g in d['games']})
selected=st.multiselect('Ligen',leagues,default=leagues)
for g in d['games']:
 if g['league'] not in selected: continue
 with st.container(border=True):
  st.caption(g['league']+' · '+datetime.fromisoformat(g['date']).astimezone(ZoneInfo('Europe/Berlin')).strftime('%d.%m.%Y %H:%M'))
  st.subheader(g['home']+' – '+g['away'])
  for s in g['scores']: st.progress(s['p']/100,text=f"{s['score']} — {s['p']:.2f} %")
  st.caption(f"Historische Ligaspiele: {g['samples']}")
if not d['games']: st.info('Keine kommenden Spiele im 14-Tage-Fenster gefunden.')
st.caption('Poisson-Modell mit zeitgewichteten Ergebnissen. Keine Ergebnisgarantie; keine Live-Prognosen.')
