#!/usr/bin/env python3
"""Memoria del Vigía (vigia.json): salud por campaña, acciones y su resultado, propuestas y fuentes ya revisadas.
Es pública (la ven los socios): nunca nombres ni teléfonos de clientes.

  python3 scripts/vigia.py ver                      # imprime lo pendiente: acciones por evaluar, propuestas abiertas, fuentes vistas
  python3 scripts/vigia.py salud --campana Aurum --semaforo verde|amarillo|rojo|pausa --costo 91 --ritmo "+2%" \
        --gastado 13020 --autorizado 26000 --fin 2027-01-08 --nota "frase corta"
  python3 scripts/vigia.py accion --campana Aurum --que "Pausé el anuncio X" --metrica "costo por conversación del conjunto" --antes 180
  python3 scripts/vigia.py evaluar --id 3 --despues 120 --veredicto funciono|no|neutro --nota "..."
  python3 scripts/vigia.py propuesta --campana Ameka --texto "Subir 20% el diario" [--porque "..."]
  python3 scripts/vigia.py cerrar --id 2 --estado aprobada|descartada|aplicada
  python3 scripts/vigia.py fuente --url https://... --titulo "..." --aplica si|no --nota "..."
"""
import json, argparse, datetime, zoneinfo, pathlib, re, sys
F = pathlib.Path(__file__).resolve().parent.parent / 'vigia.json'
now = datetime.datetime.now(zoneinfo.ZoneInfo('America/Merida')).replace(microsecond=0)
hoy = str(now.date())
j = json.loads(F.read_text(encoding='utf-8')) if F.exists() else {}
for k in ('salud', 'acciones', 'propuestas', 'fuentes'): j.setdefault(k, [])
def nid(l): return max([x['id'] for x in l], default=0) + 1
def limpio(*t):
    if re.search(r'(?<!\d)(\+?52)?[\s-]?\d{2,3}[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)', ' '.join(x or '' for x in t)):
        sys.exit('Parece haber un teléfono en el texto. Este archivo es público: quítalo.')
ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
sp.add_parser('ver')
s = sp.add_parser('salud'); s.add_argument('--campana', required=True); s.add_argument('--semaforo', required=True, choices=['verde', 'amarillo', 'rojo', 'pausa'])
for k in ('costo', 'gastado', 'autorizado'): s.add_argument('--' + k, type=float)
for k in ('ritmo', 'fin', 'nota'): s.add_argument('--' + k, default='')
s = sp.add_parser('accion'); s.add_argument('--campana', required=True); s.add_argument('--que', required=True); s.add_argument('--metrica', required=True); s.add_argument('--antes', type=float, required=True)
s = sp.add_parser('evaluar'); s.add_argument('--id', type=int, required=True); s.add_argument('--despues', type=float, required=True); s.add_argument('--veredicto', required=True, choices=['funciono', 'no', 'neutro']); s.add_argument('--nota', default='')
s = sp.add_parser('propuesta'); s.add_argument('--campana', required=True); s.add_argument('--texto', required=True); s.add_argument('--porque', default='')
s = sp.add_parser('cerrar'); s.add_argument('--id', type=int, required=True); s.add_argument('--estado', required=True, choices=['aprobada', 'descartada', 'aplicada'])
s = sp.add_parser('fuente'); s.add_argument('--url', required=True); s.add_argument('--titulo', required=True); s.add_argument('--aplica', required=True, choices=['si', 'no']); s.add_argument('--nota', default='')
a = ap.parse_args()
if a.cmd == 'ver':
    print('HOY', hoy)
    print('ACCIONES POR EVALUAR (evalúa las que tengan 3 días o más):')
    for x in j['acciones']:
        if not x.get('veredicto'): print(' ', x['id'], x['fecha'], x['campana'], '|', x['que'], '|', x['metrica'], 'antes', x['antes'])
    print('PROPUESTAS ABIERTAS:')
    for x in j['propuestas']:
        if x['estado'] == 'pendiente': print(' ', x['id'], x['fecha'], x['campana'], '|', x['texto'])
    print('FUENTES YA REVISADAS (no repetir):')
    for x in j['fuentes'][-60:]: print(' ', x['fecha'], x['url'])
    sys.exit()
if a.cmd == 'salud':
    limpio(a.nota)
    e = {'campana': a.campana, 'semaforo': a.semaforo, 'fecha': now.isoformat()}
    for k in ('costo', 'gastado', 'autorizado', 'ritmo', 'fin', 'nota'):
        v = getattr(a, k)
        if v not in (None, ''): e[k] = v
    j['salud'] = [x for x in j['salud'] if x['campana'] != a.campana] + [e]
    orden = {'tábita': 0, 'ameka': 1, 'aurum': 2}; j['salud'].sort(key=lambda x: orden.get(x['campana'].lower(), 9))
elif a.cmd == 'accion':
    limpio(a.que); j['acciones'].append({'id': nid(j['acciones']), 'fecha': hoy, 'campana': a.campana, 'que': a.que, 'metrica': a.metrica, 'antes': a.antes})
elif a.cmd == 'evaluar':
    limpio(a.nota); x = next((x for x in j['acciones'] if x['id'] == a.id), None) or sys.exit('No existe esa acción')
    x.update({'despues': a.despues, 'veredicto': a.veredicto, 'evaluada': hoy}); 
    if a.nota: x['nota'] = a.nota
elif a.cmd == 'propuesta':
    limpio(a.texto, a.porque); e = {'id': nid(j['propuestas']), 'fecha': hoy, 'campana': a.campana, 'texto': a.texto, 'estado': 'pendiente'}
    if a.porque: e['porque'] = a.porque
    j['propuestas'].append(e)
elif a.cmd == 'cerrar':
    x = next((x for x in j['propuestas'] if x['id'] == a.id), None) or sys.exit('No existe esa propuesta'); x.update({'estado': a.estado, 'cerrada': hoy})
elif a.cmd == 'fuente':
    limpio(a.titulo, a.nota)
    if any(x['url'] == a.url for x in j['fuentes']): sys.exit('Esa fuente ya está revisada: busca otra.')
    j['fuentes'].append({'fecha': hoy, 'url': a.url, 'titulo': a.titulo, 'aplica': a.aplica == 'si', 'nota': a.nota}); j['fuentes'] = j['fuentes'][-200:]
j['actualizado'] = now.isoformat()
F.write_text(json.dumps(j, ensure_ascii=False, indent=1) + '\n', encoding='utf-8'); print('OK', a.cmd)
