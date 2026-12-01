import json,itertools
from pathlib import Path
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import streamlit as st
from tickets import ticket
def show_ticket(gs,title,key,single=False):
 data=ticket(gs,title,single)
 st.image(data,width=380)
 st.download_button("PNG speichern",data,file_name=key+".png",mime="image/png",key=key)
st.set_page_config(page_title='Fußball-KI V7',page_icon='⚽',layout='wide')
st.title('⚽ Fußball-KI V7')
st.caption('Statistische Prognosen • keine Ergebnisgarantie • Pokalergebnisse je nach Datenquelle')
p=Path(__file__).with_name('predictions.json')
if not p.exists(): st.info('Bitte zuerst GitHub Actions starten.'); st.stop()
d=json.loads(p.read_text(encoding='utf-8')); tz=ZoneInfo('Europe/Berlin'); now=datetime.now(timezone.utc)
def date(g): return datetime.fromisoformat(g['date']).astimezone(tz)
st.caption('Letzter Abruf: '+d['updated'])
warnings = d.get('warnings', [])
if warnings:
 with st.expander(f'Datenstatus – {len(warnings)} Hinweise', expanded=False):
  for w in warnings: st.warning(w)
leagues=['Bundesliga','Premier League','La Liga','Serie A','Ligue 1','Champions League','Süper Lig','DFB-Pokal','Europa League','Conference League']
selected=st.multiselect('Wettbewerbe',leagues,default=leagues); period=st.selectbox('Zeitraum',['14 Tage','Heute','Morgen']); today=now.astimezone(tz).date()
games=[g for g in d['games'] if g['league'] in selected and date(g)>now and (period=='14 Tage' or date(g).date()==today+timedelta(days=int(period=='Morgen')))]
def header(g):
 st.caption(g['league']+' · '+date(g).strftime('%d.%m.%Y %H:%M')+' · '+g.get('source','football-data.org')); st.markdown('**'+g['home']+' – '+g['away']+'**')
o,a,b,c,e=st.tabs(['Übersicht','Einzelspiele','2er-Kombis','Tipp-Archiv','Analyse'])
with o:
 st.metric('Kommende Spiele',len(games))
 st.subheader('Automatischer Modellvergleich')
 for league,info in d.get('comparison',{}).items():
  if league not in selected: continue
  with st.expander(league+' · '+info['selected']):
   st.dataframe([{'Modell':m,'Spiele':v[3],'Erster Tipp %':round(100*v[0]/max(1,v[3]),1),'Log-Loss':round(v[2]/max(1,v[3]),3),'Unter fünf %':round(100*v[1]/max(1,v[3]),1)} for m,v in info['stats'].items()],hide_index=True)
 st.caption('Modellwahl nach bisherigem Log-Loss (kleiner ist besser); historische Prognosen wählen nur anhand früherer Tage. Keine Garantie für bessere zukünftige Ergebnisse.')
with a:
 if not games: st.info('Keine kommenden Spiele im gewählten Zeitraum.')
 for g in games:
  with st.container(border=True):
   show_ticket([g],'Einzelspiel','single_'+g['id'],True)
   if 'outcome' in g:
    st.caption('Heimsieg {:.1%} · Remis {:.1%} · Auswärtssieg {:.1%}'.format(*g['outcome']))
    st.caption('Datengrundlage: '+('gering' if g.get('team_samples',0)<10 else 'ausreichend')+' (historische Spiele je Team, Minimum: '+str(g.get('team_samples',0))+')')
   st.caption(f"Modell: {g.get('model','V5.1')} · {g['samples']} historische Spiele")
with b:
 def team(s): return ''.join(x for x in s.casefold() if x.isalnum())
 candidates=[(x,y) for x,y in itertools.combinations(games,2) if len({team(x['home']),team(x['away']),team(y['home']),team(y['away'])})==4]
 candidates.sort(key=lambda t:t[0]['scores'][0]['p']*t[1]['scores'][0]['p'],reverse=True)
 st.caption('Gemeinsame Modellwahrscheinlichkeit unter Unabhängigkeitsannahme; keine Wettquote. Teams können zwischen Kombinationen wiederkehren.')
 if not candidates: st.info('Nicht genügend unterschiedliche Spiele.')
 for i,(x,y) in enumerate(candidates[:5],1):
  with st.container(border=True):
   show_ticket([x,y],f'2er-Kombination {i}',f'combo_{i}')
with c:
 archived=[g for g in d.get('archive',{}).values() if date(g)<=now and g['league'] in selected]; done=[g for g in archived if 'actual' in g]; hits=sum(g['actual']==g['scores'][0]['score'] for g in done)
 st.metric('Top-1-Trefferquote',f'{hits/len(done):.1%}' if done else 'Noch keine Ergebnisse'); st.caption(f'{hits} von {len(done)} ausgewerteten Einzelprognosen; letzte Prognose vor Anpfiff. Archiv beginnt mit V5.')
 for g in sorted(archived,key=date,reverse=True):
  with st.container(border=True):
   header(g); actual=g.get('actual'); tip=g['scores'][0]['score']; st.write(f'Tipp: {tip} · Ergebnis: {actual or "Ausstehend"}');
   if actual: (st.success if actual==tip else st.error)('Richtig' if actual==tip else 'Falsch')
with e:
 st.subheader('Historischer Rückwärtstest')
 st.caption('Nachträglich simulierte Prognosen, keine damals gespeicherten Tipps. Nur Ergebnisse früherer Kalendertage fließen in das Modell ein. Pokal-CSV kann Verlängerung enthalten.')
 days=st.radio('Testzeitraum (Tage)',[7,30,90],index=1,horizontal=True)
 all_tests=[g for league,items in d.get('backtest',{}).items() if league in selected for g in items]
 cutoff=(now.date()-timedelta(days=days)).isoformat()
 tests=[g for g in all_tests if g['day']>=cutoff]
 def hit(g): return g['actual']==g['scores'][0]['score']
 def top5(g): return g['actual'] in [s['score'] for s in g['scores']]
 def rate(n,total): return f'{n/total:.1%} ({n}/{total})' if total else 'Keine Daten'
 # Reconstruct five distinct pairs per day using predictions only, never actual scores.
 combos=[]
 for day in sorted({g['day'] for g in tests}):
  daily=[g for g in tests if g['day']==day]
  pairs=[(x,y) for x,y in itertools.combinations(daily,2) if len({team(x['home']),team(x['away']),team(y['home']),team(y['away'])})==4]
  pairs.sort(key=lambda t:(-t[0]['scores'][0]['p']*t[1]['scores'][0]['p'],t[0]['id'],t[1]['id']))
  combos.extend(pairs[:5])
 m1,m2,m3,m4=st.columns(4)
 m1.metric('Spiele',len(tests)); m2.metric('Erster Tipp',rate(sum(map(hit,tests)),len(tests))); m3.metric('Unter fünf Tipps',rate(sum(map(top5,tests)),len(tests))); m4.metric('2er-Kombis',rate(sum(hit(x) and hit(y) for x,y in combos),len(combos)))
 st.caption('Kombitest: bis zu fünf Paare pro Spieltag aus den verfügbaren abgeschlossenen Spielen, nach Modellwahrscheinlichkeit sortiert. Kein exakter Nachbau der damaligen 14-Tage-Vorschau; fehlende oder verschobene Spiele können die Auswahl beeinflussen.')
 if not tests: st.info('Keine historischen Testdaten. Starte GitHub Actions und prüfe die Datenquellen.')
 else:
  st.subheader('Trefferquote nach Wettbewerb')
  st.dataframe([{'Wettbewerb':l,'Spiele':len(gs),'Erster Tipp':rate(sum(map(hit,gs)),len(gs)),'Unter fünf Tipps':rate(sum(map(top5,gs)),len(gs))} for l in selected if (gs:=[g for g in tests if g['league']==l])],hide_index=True)
  st.subheader('Einzelspiele')
  search=st.text_input('Mannschaft suchen')
  filtered=[g for g in tests if search.casefold() in (g['home']+' '+g['away']).casefold()]
  st.dataframe([{'Datum':g['day'],'Liga':g['league'],'Heim':g['home'],'Auswärts':g['away'],'KI Top 5':' / '.join(f"{s['score']} ({s['p']:.2f} %)" for s in g['scores']),'Ergebnis':g['actual'],'Erster Tipp':'🟢 Richtig' if hit(g) else '🔴 Falsch','Unter fünf Tipps':'🟢 Richtig' if top5(g) else '🔴 Falsch'} for g in sorted(filtered,key=lambda g:g['day'],reverse=True)],hide_index=True)
  st.subheader('Historische 2er-Kombis')
  st.dataframe([{'Datum':x['day'],'Spiel 1':x['home']+' – '+x['away'],'Tipp 1':x['scores'][0]['score'],'Ergebnis 1':x['actual'],'Spiel 2':y['home']+' – '+y['away'],'Tipp 2':y['scores'][0]['score'],'Ergebnis 2':y['actual'],'Modell %':round(x['scores'][0]['p']*y['scores'][0]['p']/100,2),'Treffer':'🟢 Beide richtig' if hit(x) and hit(y) else '🔴 Falsch'} for x,y in reversed(combos)],hide_index=True)
st.markdown('Daten: [football-data.org](https://www.football-data.org/) und [open-matchday](https://github.com/oladeeayo/open-matchday) (nicht kommerziell, täglich aktualisiert).')
