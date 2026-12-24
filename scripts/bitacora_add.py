#!/usr/bin/env python3
"""Agrega una corrida a bitacora.json (pestaña Bitácora).

Uso:
  python3 scripts/bitacora_add.py --tarea vigia --titulo "Todo en orden" --estado ok \
     --reviso "2 cuentas, 3 campañas, 7 anuncios" --encontro "Aurum a $142 por conversación" \
     --hizo "Pausé el anuncio X (5× el costo objetivo, 0 conversaciones)" --propone "Subir Ameka 20%" \
     --mejora "Fuente: ... · qué aplica"
Cada bandera de lista se puede repetir. NUNCA poner nombres ni teléfonos de clientes: el repositorio es público.
"""
import json, argparse, datetime, zoneinfo, re, sys, pathlib
TAREAS={'vigia','lunes','leads','reactivacion','sistema'}
ESTADOS={'ok','accion','alerta'}
p=argparse.ArgumentParser()
p.add_argument('--tarea',required=True,choices=sorted(TAREAS))
p.add_argument('--titulo',required=True)
p.add_argument('--estado',default='ok',choices=sorted(ESTADOS))
for k in ('reviso','encontro','hizo','propone','mejora'): p.add_argument('--'+k,action='append',default=[])
p.add_argument('--file',default=str(pathlib.Path(__file__).resolve().parent.parent/'bitacora.json'))
a=p.parse_args()
txt=' '.join([a.titulo]+a.reviso+a.encontro+a.hizo+a.propone+a.mejora)
if re.search(r'(?<!\d)(\+?52)?[\s-]?\d{2,3}[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)',txt):
    sys.exit('Parece haber un teléfono en el texto. La bitácora es pública: quítalo y vuelve a intentar.')
if len(a.titulo)>90: sys.exit('Título demasiado largo (máx. 90).')
now=datetime.datetime.now(zoneinfo.ZoneInfo('America/Merida')).replace(microsecond=0)
f=pathlib.Path(a.file); j=json.loads(f.read_text(encoding='utf-8'))
e={'fecha':now.isoformat(),'tarea':a.tarea,'titulo':a.titulo,'estado':a.estado}
for k in ('reviso','encontro','hizo','propone','mejora'):
    v=[s.strip() for s in getattr(a,k) if s.strip()]
    if v: e[k]=v
j['entradas'].insert(0,e); j['entradas']=j['entradas'][:300]; j['actualizado']=now.isoformat()
c=j.setdefault('contadores',{'corridas':0,'automaticas':0,'propuestas':0,'mejoras':0})
c['corridas']+=1; c['automaticas']+=len(e.get('hizo',[])); c['propuestas']+=len(e.get('propone',[])); c['mejoras']+=len(e.get('mejora',[]))
f.write_text(json.dumps(j,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
print('OK',e['fecha'],e['tarea'],e['titulo'])
