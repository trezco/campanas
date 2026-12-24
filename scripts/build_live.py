#!/usr/bin/env python3
"""Construye live.json (pestaña Live) con resultados del conector de Meta (ads_get_ad_entities).

Uso (una --entrada por cuenta):
  python3 scripts/build_live.py \
     --entrada "Grupo Trezco" diario_trezco.json total_trezco.json \
     --entrada "AURUM APARTMENTS" diario_aurum.json total_aurum.json

Cada archivo es el resultado del conector tal cual ({"ad_entities": "<json>"}), nivel campaign, con los campos
id, name, effective_status, daily_budget, spend_cap, stop_time, amount_spent, results, impressions, clicks.
  diario: últimos 7 días (hoy incluido) con time_increment "1".
  total:  date_preset maximum.
Entran las campañas con gasto en esos 7 días. No hay IDs fijos: las campañas nuevas aparecen solas.
"""
import json, argparse, datetime, zoneinfo, unicodedata, sys

TZ = zoneinfo.ZoneInfo('America/Merida')

def load(p):
    d = json.load(open(p, encoding='utf-8'))
    if isinstance(d, dict) and 'ad_entities' in d:
        d = d['ad_entities']
        if isinstance(d, str): d = json.loads(d)
    return d

def num(x):
    if isinstance(x, dict): x = x.get('value')
    try: return float(x)
    except Exception: return 0.0

def conv(e):
    vals = (e.get('results') or {}).get('values')
    return int(num(vals[0].get('value'))) if vals else 0

def fila(e):
    return {"fecha": e.get('date_start'), "gasto": round(num(e.get('amount_spent')), 2), "conversaciones": conv(e),
            "impresiones": int(num(e.get('impressions'))), "clics": int(num(e.get('clicks')))}

def nombre_corto(n):
    partes = [p.strip() for p in n.split("·")]
    if len(partes) > 1 and partes[1].upper() != "WHATSAPP":
        return f"{partes[0]} · {partes[1].title()}"
    return partes[0]

ap = argparse.ArgumentParser()
ap.add_argument('--entrada', nargs=3, action='append', required=True, metavar=('CUENTA', 'DIARIO', 'TOTAL'))
ap.add_argument('--out', default='live.json')
a = ap.parse_args()
now = datetime.datetime.now(TZ); hoy = now.date(); desde = hoy - datetime.timedelta(days=6)
campanas = []
for cuenta, pd, pt in a.entrada:
    diario, total = load(pd), load(pt)
    tot = {e['id']: e for e in total}
    ids = []
    for e in diario:
        if e['id'] not in ids: ids.append(e['id'])
    for cid in ids:
        rows = [e for e in diario if e['id'] == cid]
        por = {e['date_start']: fila(e) for e in rows}
        serie = [por.get(str(desde + datetime.timedelta(days=i)),
                 {"fecha": str(desde + datetime.timedelta(days=i)), "gasto": 0.0, "conversaciones": 0, "impresiones": 0, "clics": 0}) for i in range(7)]
        if sum(d['gasto'] for d in serie) <= 0: continue
        meta = tot.get(cid) or rows[-1]
        acc = fila(tot[cid]) if cid in tot else {"gasto": 0, "conversaciones": 0, "impresiones": 0, "clics": 0}
        acc.pop('fecha', None)
        fin = (meta.get('stop_time') or '')[:10]
        campanas.append({"id": cid, "nombre": nombre_corto(meta['name']), "nombreCompleto": meta['name'], "cuenta": cuenta,
                         "autorizado": round(num(meta.get('spend_cap'))),
                         "estado": "ENDED" if fin and fin < str(hoy) else meta.get('effective_status', ''),
                         "presupuestoDiario": num(meta.get('daily_budget')), "fin": fin, "acumulado": acc, "dias": serie})
if not campanas: sys.exit('Sin campañas con gasto en 7 días: no se toca live.json')
orden = {"tabita": 0, "ameka": 1, "aurum": 2}
def key(c):
    n = unicodedata.normalize("NFD", c["nombre"].lower()).encode("ascii", "ignore").decode()
    return (orden.get(n.split("·")[0].strip(), 9), 1 if "·" in n else 0, c["nombre"])
campanas.sort(key=key)
prev = {}
try: prev = json.load(open(a.out, encoding='utf-8'))
except Exception: pass
out = {"actualizado": now.isoformat(timespec='minutes'),
       "fuente": prev.get("fuente", "Meta Ads · conversaciones de WhatsApp iniciadas (7 días)"),
       "automatico": True, "campanas": campanas}
json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', a.out, out['actualizado'], [(c['nombre'], c['acumulado']['gasto']) for c in campanas])
