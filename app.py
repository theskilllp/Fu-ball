import json,itertools
from pathlib import Path
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import streamlit as st
st.set_page_config(page_title='Fußball-KI V5',page_icon='⚽',layout='wide')
st.title('⚽ Fußball-KI V5')
st.caption('Statistische Prognosen • keine Ergebnisgarantie • Pokalergebnisse je nach Datenquelle')
p=Path(__file__).with_name('predictions.json')
if not p.exists(): st.info('Bitte zuerst GitHub Actions starten.'); st.stop()
d=json.loads(p.read_text(encoding='utf-8')); tz=ZoneInfo('Europe/Berlin'); now=datetime.now(timezone.utc)
def date(g): return datetime.fromisoformat(g['date']).astimezone(tz)
st.caption('Letzter Abruf: '+d['updated'])
for w in d.get('warnings',[]): st.warning(w)
leagues=['Bundesliga','Premier League','La Liga','Serie A','Ligue 1','Champions League','Süper Lig','DFB-Pokal','Europa League','Conference League']
selected=st.multiselect('Wettbewerbe',leagues,default=leagues); period=st.selectbox('Zeitraum',['14 Tage','Heute','Morgen']); today=now.astimezone(tz).date()
games=[g for g in d['games'] if g['league'] in selected and date(g)>now and (period=='14 Tage' or date(g).date()==today+timedelta(days=int(period=='Morgen')))]
def header(g):
 st.caption(g['league']+' · '+date(g).strftime('%d.%m.%Y %H:%M')+' · '+g.get('source','football-data.org')); st.markdown('**'+g['home']+' – '+g['away']+'**')
a,b,c=st.tabs(['Einzelspiele','2er-Kombis','Tipp-Archiv'])
with a:
 if not games: st.info('Keine kommenden Spiele im gewählten Zeitraum.')
 for g in games:
  with st.container(border=True):
   header(g)
   for s in g['scores'][:5]: st.progress(s['p']/100,text=f"{s['score']} · {s['p']:.2f} %")
   st.caption(f"Heim : Auswärts · {g['samples']} historische Spiele im Wettbewerb")
with b:
 def team(s): return ''.join(x for x in s.casefold() if x.isalnum())
 candidates=[(x,y) for x,y in itertools.combinations(games,2) if len({team(x['home']),team(x['away']),team(y['home']),team(y['away'])})==4]
 candidates.sort(key=lambda t:t[0]['scores'][0]['p']*t[1]['scores'][0]['p'],reverse=True)
 st.caption('Gemeinsame Modellwahrscheinlichkeit unter Unabhängigkeitsannahme; keine Wettquote. Teams können zwischen Kombinationen wiederkehren.')
 if not candidates: st.info('Nicht genügend unterschiedliche Spiele.')
 for i,(x,y) in enumerate(candidates[:5],1):
  with st.container(border=True):
   st.subheader(f'Kombination {i}')
   for g in (x,y):
    header(g); s=g['scores'][0]; st.write(f"{s['score']} · {s['p']:.2f} %")
   st.metric('Gemeinsame Wahrscheinlichkeit',f"{x['scores'][0]['p']*y['scores'][0]['p']/100:.2f} %")
with c:
 archived=[g for g in d.get('archive',{}).values() if date(g)<=now and g['league'] in selected]; done=[g for g in archived if 'actual' in g]; hits=sum(g['actual']==g['scores'][0]['score'] for g in done)
 st.metric('Top-1-Trefferquote',f'{hits/len(done):.1%}' if done else 'Noch keine Ergebnisse'); st.caption(f'{hits} von {len(done)} ausgewerteten Einzelprognosen; letzte Prognose vor Anpfiff. Archiv beginnt mit V5.')
 for g in sorted(archived,key=date,reverse=True):
  with st.container(border=True):
   header(g); actual=g.get('actual'); tip=g['scores'][0]['score']; st.write(f'Tipp: {tip} · Ergebnis: {actual or "Ausstehend"}');
   if actual: (st.success if actual==tip else st.error)('Richtig' if actual==tip else 'Falsch')
st.markdown('Daten: [football-data.org](https://www.football-data.org/) und [open-matchday](https://github.com/oladeeayo/open-matchday) (nicht kommerziell, täglich aktualisiert).')
