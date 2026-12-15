import json, urllib.request, urllib.error, random, time, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claves_demo import asignar_claves, firmar, pin
B=os.getenv('TRAZA_URL','http://localhost:8000')
HDR={}
R=[]  # (seccion, caso, esperado, status, ok, detalle)
def call(m,p,b=None,raw=False):
    b=firmar(b)
    d=json.dumps(b).encode() if b is not None else None
    rq=urllib.request.Request(B+p,data=d,method=m,headers={'Content-Type':'application/json',**HDR})
    try:
        with urllib.request.urlopen(rq,timeout=30) as r: x=r.read(); return r.status,(x if raw else json.loads(x or b'null'))
    except urllib.error.HTTPError as e:
        x=e.read()
        try: return e.code,json.loads(x)
        except Exception: return e.code,x.decode()[:200]
def T(sec,caso,esp,m,p,b=None,raw=False):
    s,j=call(m,p,b,raw)
    ok=(200<=s<300) if esp=='ok' else (400<=s<500)
    det=j if isinstance(j,str) else (j.get('detail') if isinstance(j,dict) and 'detail' in j else '')
    if s>=500: ok=False
    R.append((sec,caso,esp,s,ok,str(det)[:150])); return s,j
def G(p): return call('GET',p)[1]
asignar_claves(B)
ops_lab=G('/operarios?area=Laboratorio'); ops_rec=G('/operarios?area=Recepci%C3%B3n')
assert ops_lab and ops_rec
OL,OR=ops_lab[0]['id'],ops_rec[0]['id']
tag=str(int(time.time()))[-5:]
# ================= PROVEEDORES Y RECEPCIÓN DE MP =================
S='Recepción/Proveedores'
s,pv=T(S,'Crear proveedor nuevo','ok','POST','/proveedores',{'nombre':'Proveedor Simulado '+tag,'tipo_materia_prima':'Base Proteica'}); PID=pv['id']
T(S,'Crear proveedor duplicado','err','POST','/proveedores',{'nombre':'Proveedor Simulado '+tag})
T(S,'Crear proveedor sin nombre','err','POST','/proveedores',{'nombre':'   '})
prods=G('/lab/productos'); pid={p['nombre']:p['id'] for p in prods}
T(S,'Asignar productos al proveedor','ok','PUT',f'/proveedores/{PID}/productos',{'producto_ids':[pid['Semiduro'],pid['Mozzarella']]})
T(S,'Asignar producto inexistente','err','PUT',f'/proveedores/{PID}/productos',{'producto_ids':[99999]})
mp1=f'SIM-{tag}-A'
T(S,'Recepción normal de MP','ok','POST','/mp/recepciones',{'lote_mp':mp1,'proveedor_id':PID,'producto':'Base Proteica','cantidad':800,'unidad':'kg','temperatura':4.5,'operario_id':OR,'caracteristicas':[{'caracteristica':'Color','conforme':True},{'caracteristica':'Olor','conforme':True}],'chofer':'Chofer de prueba','hora_llegada':'07:10','hora_salida':'07:40','temperatura_camion':5})
T(S,'Lote de MP repetido','err','POST','/mp/recepciones',{'lote_mp':mp1,'proveedor_id':PID,'producto':'Base Proteica','cantidad':100,'unidad':'kg','operario_id':OR})
T(S,'Cantidad cero','err','POST','/mp/recepciones',{'lote_mp':mp1+'0','proveedor_id':PID,'producto':'Base Proteica','cantidad':0,'unidad':'kg','operario_id':OR})
T(S,'Cantidad negativa','err','POST','/mp/recepciones',{'lote_mp':mp1+'N','proveedor_id':PID,'producto':'Base Proteica','cantidad':-50,'unidad':'kg','operario_id':OR})
T(S,'Proveedor inexistente','err','POST','/mp/recepciones',{'lote_mp':mp1+'P','proveedor_id':99999,'producto':'Base Proteica','cantidad':50,'unidad':'kg','operario_id':OR})
T(S,'Operario inexistente','err','POST','/mp/recepciones',{'lote_mp':mp1+'O','proveedor_id':PID,'producto':'Base Proteica','cantidad':50,'unidad':'kg','operario_id':99999})
T(S,'Lote vacío','err','POST','/mp/recepciones',{'lote_mp':'  ','proveedor_id':PID,'producto':'Base Proteica','cantidad':50,'unidad':'kg','operario_id':OR})
T(S,'Temperatura absurda (500 °C)','err','POST','/mp/recepciones',{'lote_mp':mp1+'T','proveedor_id':PID,'producto':'Base Proteica','cantidad':50,'unidad':'kg','temperatura':500,'operario_id':OR})
T(S,'Característica física desconocida','err','POST','/mp/recepciones',{'lote_mp':mp1+'C','proveedor_id':PID,'producto':'Base Proteica','cantidad':50,'unidad':'kg','operario_id':OR,'caracteristicas':[{'caracteristica':'Inventada','conforme':False}]})
T(S,'Recepción con característica no conforme','ok','POST','/mp/recepciones',{'lote_mp':mp1+'B','proveedor_id':PID,'producto':'Base Proteica','cantidad':120,'unidad':'kg','temperatura':9.0,'operario_id':OR,'caracteristicas':[{'caracteristica':'Olor','conforme':False}],'observaciones':'Olor ácido'})
T(S,'Hora de llegada con formato inválido','err','POST','/mp/recepciones',{'lote_mp':mp1+'H','proveedor_id':PID,'producto':'Base Proteica','cantidad':50,'unidad':'kg','operario_id':OR,'hora_llegada':'25:99'})
# despachos MP
T(S,'Despacho MP parcial','ok','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':300,'unidad':'kg','destino':'Producción Análogo','operario_id':OR,'chofer':'Interno'})
T(S,'Despacho MP excede saldo','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':600,'unidad':'kg','destino':'Producción Análogo','operario_id':OR})
T(S,'Despacho MP lote inexistente','err','POST','/mp/despachos',{'lote_mp':'NOEXISTE','cantidad':5,'unidad':'kg','destino':'X','operario_id':OR})
T(S,'Despacho MP cantidad negativa','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':-5,'unidad':'kg','destino':'X','operario_id':OR})
T(S,'Despacho MP destino vacío','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':5,'unidad':'kg','destino':' ','operario_id':OR})
T(S,'Despacho MP exacto al saldo','ok','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':500,'unidad':'kg','destino':'Producción Panadero','operario_id':OR})
T(S,'Despacho con saldo en cero','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':1,'unidad':'kg','destino':'X','operario_id':OR})
T(S,'Lote agotado sale de disponibles','ok','GET','/mp/lotes-disponibles')
disp=[x['lote_mp'] for x in G('/mp/lotes-disponibles')]
R.append((S,'Lote agotado NO aparece en disponibles','ok',200,mp1 not in disp,''))
T(S,'Listar recepciones','ok','GET','/mp/recepciones?limit=5'); T(S,'Listar despachos','ok','GET','/mp/despachos?limit=5')
T(S,'Estadística del proveedor','ok','GET',f'/estadistica/proveedores/{PID}'); T(S,'Estadística de proveedor inexistente','err','GET','/estadistica/proveedores/99999')
rl=G('/reportes/movimientos?limit=3')   # el PDF va por número de movimiento (como en la pantalla), no de recepción
if rl and isinstance(rl,list) and 'id' in rl[0]: T(S,'PDF de recepción','ok','GET',f"/reportes/movimiento/{rl[0]['id']}.pdf",raw=True)
T(S,'PDF de proveedores','ok','GET','/reportes/proveedores.pdf',raw=True)
# ================= LABORATORIO =================
S='Laboratorio'
def num(**k): return [{'prueba':a,'valor':v} for a,v in k.items()]
sem=pid['Semiduro']; moz=pid['Mozzarella']
s,a=T(S,'Semiduro conforme (PT)','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-1','tipo_muestra':'producto_terminado','operario_id':OL,'temperatura_prueba':20,'numericas':num(Sal=2.4,pH=6.9,Humedad=52),'conformes':[{'prueba':x,'conforme':True} for x in('Color','Sabor','Olor','Textura')]}); A1=a.get('id') if isinstance(a,dict) else None
s,a2=T(S,'Semiduro con pH y humedad fuera de rango','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-2','operario_id':OL,'numericas':num(Sal=2.4,pH=7.6,Humedad=60),'conformes':[]})
R.append((S,'  -> el resultado debe ser no_conforme','ok',s,isinstance(a2,dict) and a2.get('resultado')=='no_conforme',str(a2)[:100]))
s,a3=T(S,'Semiduro con sensorial no conforme','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-3','operario_id':OL,'numericas':num(Sal=2.4,pH=6.9,Humedad=52),'conformes':[{'prueba':'Sabor','conforme':False}]})
R.append((S,'  -> sensorial malo debe dar no_conforme','ok',s,isinstance(a3,dict) and a3.get('resultado')=='no_conforme',str(a3)[:100]))
T(S,'Materia prima con proveedor','ok','POST','/lab/analisis',{'producto_id':sem,'lote':mp1,'tipo_muestra':'materia_prima','proveedor_id':PID,'operario_id':OL,'numericas':num(Sal=2.0,pH=6.9,Humedad=51),'conformes':[]})
T(S,'Materia prima SIN proveedor','err','POST','/lab/analisis',{'producto_id':sem,'lote':'MP-X','tipo_muestra':'materia_prima','operario_id':OL,'numericas':num(pH=6.9),'conformes':[]})
T(S,'Mozzarella con fundido','ok','POST','/lab/analisis',{'producto_id':moz,'lote':f'MOZ-{tag}','operario_id':OL,'temperatura_prueba':22,'numericas':num(Sal=1.8,pH=5.2,Humedad=44),'conformes':[{'prueba':'Fundido','conforme':True}]})
T(S,'Mozzarella sin prueba de fundido','err','POST','/lab/analisis',{'producto_id':moz,'lote':f'MOZ-{tag}B','operario_id':OL,'numericas':num(Sal=1.8,pH=5.2,Humedad=44),'conformes':[]})
T(S,'Producto inexistente','err','POST','/lab/analisis',{'producto_id':99999,'lote':'X1','operario_id':OL,'numericas':[],'conformes':[]})
T(S,'Lote vacío','err','POST','/lab/analisis',{'producto_id':sem,'lote':' ','operario_id':OL,'numericas':num(pH=6.9),'conformes':[]})
T(S,'Prueba que no existe para el producto','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X2','operario_id':OL,'numericas':num(Inventada=3),'conformes':[]})
T(S,'Valor numérico negativo (pH -3)','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X3','operario_id':OL,'numericas':num(pH=-3),'conformes':[]})
T(S,'Humedad 250 %','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X4','operario_id':OL,'numericas':num(Humedad=250),'conformes':[]})
T(S,'Análisis sin ninguna medición','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X5','operario_id':OL,'numericas':[],'conformes':[]})
T(S,'Misma prueba repetida en el análisis','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X6','operario_id':OL,'numericas':num(pH=6.9)+num(pH=6.8),'conformes':[]})
T(S,'Mismo lote analizado dos veces','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-1','operario_id':OL,'numericas':num(pH=6.9),'conformes':[]})
T(S,'Listar análisis por lote','ok','GET',f'/lab/analisis?lote=SEM-{tag}-1')
if A1: T(S,'Detalle de análisis','ok','GET',f'/lab/analisis/{A1}'); T(S,'PDF de análisis','ok','GET',f'/reportes/laboratorio/{A1}.pdf',raw=True)
T(S,'Detalle inexistente','err','GET','/lab/analisis/999999')
# ================= PRODUCCIÓN =================
S='Producción'
tipos={t['etiqueta']:t for t in G('/prod/tipos')}
def cat(tipo): return G('/prod/catalogo?tipo='+urllib.request.quote(tipo))
def opp(tipo): 
    o=G('/operarios?tipo='+urllib.request.quote(tipo)); return o[0]['id'] if o else None
def L(**k): return k
import datetime
FECHA=str(datetime.date(2015,1,1)+datetime.timedelta(days=random.randint(0,3500)))
def reg(caso,esp,body):
    body={'fecha_elaboracion':FECHA,**body}
    return T(S,caso,esp,'POST','/prod/registros',body)
# Fraccionado F-FRA
c=cat('Fraccionado'); cf=[x for x in c if x['presentacion'].startswith('Fraccionado')][0]; o=opp('Fraccionado')
base=dict(tipo='Fraccionado',tanda=1,fecha_elaboracion=FECHA,catalogo_id=cf['id'],operario_id=o,materias_primas=[L(tipo='Block',lote='B1',cantidad_kg=100)],producto_terminado=[L(tipo=cf['presentacion'],unidades=80,cantidad_kg=80)],recortes=[L(tipo='Recortes',cantidad_kg=15)],hora_inicio='07:00',hora_final='10:00')
s,r1=reg('Fraccionado normal','ok',base)
s,r2=reg('Fraccionado 2º lote del mismo producto (tanda 2)','ok',{**base,'tanda':2})
reg('Fraccionado repitiendo la tanda 1 (duplicado)','err',base)
reg('Fraccionado sin tanda','err',{**base,'tanda':None})
reg('Fraccionado con tanda 6','err',{**base,'tanda':6})
reg('Fraccionado con tanda 0','err',{**base,'tanda':0})
if isinstance(r1,dict) and isinstance(r2,dict): R.append((S,'  -> lotes distintos y consecutivos','ok',s,r1.get('codigo_lote')!=r2.get('codigo_lote'),f"{r1.get('codigo_lote')} / {r2.get('codigo_lote')}"))
reg('Fraccionado: producto terminado mayor que la materia prima','err',{**base,'producto_terminado':[L(tipo='x',unidades=200,cantidad_kg=200)]})
reg('Fraccionado con cantidad negativa','err',{**base,'materias_primas':[L(tipo='Block',lote='B1',cantidad_kg=-100)]})
reg('Fraccionado sin materia prima','err',{**base,'materias_primas':[]})
reg('Fraccionado sin operario','err',{k:v for k,v in base.items() if k!='operario_id'})
reg('Fraccionado con operario inexistente','err',{**base,'operario_id':99999})
reg('Fraccionado con producto de otra hoja (Mozzarella block)','err',{**base,'catalogo_id':[x for x in cat('Mozzarella')][0]['id']}) if cat('Mozzarella') and cat('Mozzarella')[0]['id'] not in [x['id'] for x in c] else None
reg('Fraccionado con producto inexistente','err',{**base,'catalogo_id':999999})
reg('Fraccionado con fecha futura (1 año)','err',{**base,'fecha_elaboracion':'2027-11-03'})
reg('Fraccionado hora final antes que hora inicio','err',{**base,'hora_inicio':'10:00','hora_final':'07:00'})
T(S,'Calcular balance de fraccionado','ok','POST','/prod/calcular',base)
# Empaque / Mozzarella F-EMP
for tp in ('Empaque','Mozzarella'):
    c=cat(tp)
    if not c: R.append((S,f'{tp}: catálogo vacío','ok',0,False,'sin productos')); continue
    cx=c[0]; o=opp(tp)
    b=dict(tipo=tp,tanda=4,fecha_elaboracion=FECHA,catalogo_id=cx['id'],operario_id=o,materias_primas=[L(tipo='Block',lote='B2',cantidad_kg=60)],unidades_total=100,hora_inicio='08:00',hora_final='11:00')
    reg(f'{tp} normal','ok',b); reg(f'{tp}: más producto que materia prima','err',{**b,'unidades_total':100000}); reg(f'{tp}: unidades negativas','err',{**b,'unidades_total':-5})
# Panadero / Ahumado
for tp in ('Panadero','Ahumado'):
    c=cat(tp)
    if not c: R.append((S,f'{tp}: catálogo vacío','ok',0,False,'sin productos')); continue
    cx=c[0]; o=opp(tp)
    b=dict(tipo=tp,tanda=3,fecha_elaboracion=FECHA,catalogo_id=cx['id'],operario_id=o,materias_primas=[L(tipo='Base proteica',lote=mp1,cantidad_kg=200)],aditivos=[L(tipo='Sal',cantidad_kg=5),L(tipo='Agua',cantidad_kg=40)],producto_terminado=[L(tipo=cx['presentacion'],cantidad_kg=210)],proceso={'marmita':'1','temperatura':'72','tiempo':'45 min'},hora_inicio='06:30',hora_final='09:30')
    reg(f'{tp} normal','ok',b); st,cv=T(S,f'{tp}: calcular con más producto que materia prima (debe advertir)','ok','POST','/prod/calcular',{**b,'producto_terminado':[L(tipo='x',cantidad_kg=900)]})
    R.append((S,'  -> la advertencia de balance aparece','ok',200,bool(isinstance(cv,dict) and cv.get('advertencias')),str(cv)[:100])); reg(f'{tp}: sin producto terminado','err',{**b,'producto_terminado':[]})
# Deshidratado
c=cat('Entrada a deshidratado'); o=opp('Entrada a deshidratado')
if c:
    b=dict(tipo='Entrada a deshidratado',tanda=1,fecha_elaboracion=FECHA,catalogo_id=c[0]['id'],operario_id=o,materias_primas=[L(tipo=c[0]['producto'],lote='Q1',detalle='Quesera Demo',cantidad_kg=120)],aditivos=[L(tipo='Sal',cantidad_kg=4)])
    s,e=reg('Entrada a deshidratado','ok',b); lote_d=e.get('codigo_lote') if isinstance(e,dict) else None
    ab=G('/prod/deshidratado/lotes-abiertos'); R.append((S,'  -> el lote aparece como abierto','ok',200,any(x.get('codigo_lote',x.get('lote'))==lote_d for x in ab) if lote_d else False,str(ab)[:100]))
    od=opp('Salida de deshidratado')
    reg('Salida deshidratado: pesa más de lo que entró','err',dict(tipo='Salida de deshidratado',operario_id=od,lote_origen=lote_d,producto_terminado=[L(tipo='Seco',cantidad_kg=500)]))
    reg('Salida deshidratado con lote inexistente','err',dict(tipo='Salida de deshidratado',operario_id=od,lote_origen='0000000000',producto_terminado=[L(tipo='Seco',cantidad_kg=50)]))
    reg('Salida deshidratado normal','ok',dict(tipo='Salida de deshidratado',operario_id=od,lote_origen=lote_d,producto_terminado=[L(tipo='Seco',cantidad_kg=70)]))
    reg('Salida deshidratado 2ª vez del mismo lote','err',dict(tipo='Salida de deshidratado',operario_id=od,lote_origen=lote_d,producto_terminado=[L(tipo='Seco',cantidad_kg=10)]))
reg('Tipo de producción inexistente','err',{**base,'tipo':'Inventado'})
# Pasteurización (hoja: fecha, lotes que entran con su peso, total que sale)
op_p=opp('Pasteurización')
past=dict(tipo='Pasteurización',operario_id=op_p,materias_primas=[L(lote='1234567890',cantidad_kg=500),L(lote='1234567891',cantidad_kg=300)],producto_terminado=[L(cantidad_kg=780)])
s,rp=reg('Pasteurización normal','ok',past)
if s==201:
    R.append((S,'Pasteurización: balance 800 entra / 780 sale / merma 20','ok',201,(rp['mp_total_kg'],rp['pt_total_kg'],rp['merma_kg'])==(800,780,20),str(rp.get('codigo_lote'))))
    s2,rp2=reg('Pasteurización 2ª del mismo día (otro consecutivo)','ok',past)
    R.append((S,'Pasteurización: lotes distintos el mismo día','ok',s2,s2==201 and rp2['codigo_lote']!=rp['codigo_lote'],str(rp2.get('codigo_lote'))))
    T(S,'PDF de pasteurización','ok','GET',f"/reportes/produccion/{rp['registro_id']}.pdf",raw=True)
reg('Pasteurización sin lotes','err',{**past,'materias_primas':[]})
reg('Pasteurización sin total de salida','err',{**past,'producto_terminado':[]})
reg('Pasteurización: sale más de lo que entra (aviso, no bloquea)','ok',{**past,'producto_terminado':[L(cantidad_kg=900)]})
reg('Pasteurización con peso negativo','err',{**past,'materias_primas':[L(lote='1',cantidad_kg=-5)]})
# Panel de administración: productos de cada proveedor
HDR['X-Admin-Clave']='admin-demo'
sp,pp=T('Admin proveedores','Ver productos del proveedor','ok','GET',f'/admin/proveedores/{PID}/productos')
if isinstance(pp,dict):
    R.append(('Admin proveedores','Asignados y disponibles no se cruzan','ok',200,not({x['id'] for x in pp['asignados']}&{x['id'] for x in pp['disponibles']}),''))
    libre=pp['disponibles'][0]['id']
    T('Admin proveedores','Asignar producto','ok','POST',f'/admin/proveedores/{PID}/productos/{libre}')
    T('Admin proveedores','Asignar otra vez (idempotente)','ok','POST',f'/admin/proveedores/{PID}/productos/{libre}')
    T('Admin proveedores','Quitar producto','ok','DELETE',f'/admin/proveedores/{PID}/productos/{libre}')
T('Admin proveedores','Proveedor inexistente','err','GET','/admin/proveedores/99999/productos')
T('Admin proveedores','Producto inexistente','err','POST',f'/admin/proveedores/{PID}/productos/99999')
HDR.clear()
T('Admin proveedores','Sin clave de administrador','err','GET',f'/admin/proveedores/{PID}/productos')
T(S,'Listar registros','ok','GET','/prod/registros?limit=10')
# ================= AGENTES =================
S='Agentes'
s,ag=T(S,'Crear agente','ok','POST','/agentes',{'nombre':'Agente Simulado '+tag}); AID=ag['id']
T(S,'Crear agente duplicado','err','POST','/agentes',{'nombre':'Agente Simulado '+tag})
disp=[x for x in G('/agentes/producto-disponible') if x['saldo']>=40]     # un lote con saldo suficiente para despachar 20
if disp:
    d0=disp[0]; sal=d0['saldo']
    T(S,'Despacho: lote inexistente','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':'0000000000','cantidad':5}]})
    T(S,'Despacho: cantidad mayor al saldo','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':sal+1000}]})
    T(S,'Despacho: cantidad negativa','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':-3}]})
    T(S,'Despacho: sin líneas','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[]})
    T(S,'Despacho: sin chofer','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':' ','lineas':[{'lote':d0['lote'],'cantidad':5}]})
    T(S,'Despacho: agente inexistente','err','POST','/agentes/despachos',{'agente_id':99999,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':5}]})
    T(S,'Despacho: mismo lote repetido en 2 líneas que juntas superan saldo','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':sal},{'lote':d0['lote'],'cantidad':sal}]})
    s,dd=T(S,'Despacho normal (20 unidades)','ok','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Chofer de prueba','hora_llegada':'13:00','hora_salida':'13:30','temperatura_camion':4,'lineas':[{'lote':d0['lote'],'cantidad':20}]})
    nuevo=[x for x in G('/agentes/producto-disponible') if x['lote']==d0['lote']][0]['saldo']
    R.append((S,'  -> el saldo del lote baja exactamente 20','ok',200,abs(nuevo-(sal-20))<1e-6,f'{sal} -> {nuevo}'))
    da=G(f'/agentes/{AID}/despachos-abiertos'); R.append((S,'  -> despacho aparece como abierto','ok',200,bool(da),str(da)[:100]))
    did=dd.get('movimiento_id') if isinstance(dd,dict) else None
    if did:
        T(S,'Recepción: devuelve más de lo despachado','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'devuelta':50}]})
        T(S,'Recepción: devolución negativa','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'devuelta':-1}]})
        T(S,'Recepción: lote que no estaba en el despacho','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':'0000000000','devuelta':1}]})
        T(S,'Recepción normal (devuelve 5)','ok','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Chofer de prueba','lineas':[{'lote':d0['lote'],'devuelta':5}]})
        T(S,'Recepción 2ª vez del mismo despacho','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'devuelta':1}]})
        T(S,'Recepción de despacho inexistente','err','POST','/agentes/recepciones',{'despacho_id':999999,'operario_id':OR,'chofer':'P','lineas':[{'lote':d0['lote'],'devuelta':1}]})
        T(S,'PDF del despacho','ok','GET',f'/reportes/movimiento/{did}.pdf',raw=True)
        res=[x for x in G('/agentes/resumen') if x['agente_id']==AID]
        R.append((S,'  -> resumen: despachado 20, devuelto 5, vendido 15','ok',200,bool(res) and (res[0]['despachado'],res[0]['devuelto'],res[0]['vendido'])==(20,5,15),str(res)[:120]))
    # el producto devuelto vuelve al saldo
    nuevo2=[x for x in G('/agentes/producto-disponible') if x['lote']==d0['lote']][0]['saldo']
    R.append((S,'  -> lo devuelto vuelve al saldo (sal-15)','ok',200,abs(nuevo2-(sal-15))<1e-6,f'{nuevo2} esperado {sal-15}'))
T(S,'Resumen de agentes','ok','GET','/agentes/resumen')
# ================= CONCURRENCIA / CARGA =================
S='Concurrencia'
import threading
res=[]
def w(i):
    s,j=call('POST','/lab/analisis',{'producto_id':sem,'lote':f'CC-{tag}-{i}','operario_id':OL,'numericas':[{'prueba':'pH','valor':6.9}],'conformes':[]}); res.append(s)
th=[threading.Thread(target=w,args=(i,)) for i in range(30)]; t0=time.time(); [t.start() for t in th]; [t.join() for t in th]
R.append((S,'30 análisis simultáneos','ok',200,all(x==201 or x==200 for x in res),f'{sorted(set(res))} en {time.time()-t0:.1f}s'))
# lotes de producción simultáneos del mismo producto (no deben repetir código)
cf=[x for x in cat('Fraccionado') if x['presentacion'].startswith('Fraccionado')][0]; o=opp('Fraccionado'); out=[]
bb=dict(tipo='Fraccionado',tanda=1,catalogo_id=cf['id'],operario_id=o,materias_primas=[L(tipo='Block',lote='B1',cantidad_kg=100)],producto_terminado=[L(tipo=cf['presentacion'],unidades=80,cantidad_kg=80)],recortes=[L(tipo='Recortes',cantidad_kg=15)],fecha_elaboracion=FECHA)
def w2(i):
    s,j=call('POST','/prod/registros',{**bb,'tanda':i%5+1}); out.append((s,j.get('codigo_lote') if isinstance(j,dict) else str(j)[:60]))
th=[threading.Thread(target=w2,args=(i,)) for i in range(8)]; [t.start() for t in th]; [t.join() for t in th]
cods=[c for s,c in out if s in(200,201)]
R.append((S,'8 registros simultáneos (tandas repetidas): sin duplicados ni 5xx','ok',200,len(cods)==len(set(cods)) and len(cods)==len(out)-sum(1 for s,_ in out if s==409) and not any(s>=500 for s,_ in out),f'{len(cods)} ok, {len(set(cods))} únicos; estados {sorted(set(s for s,_ in out))}'))
t=G('/prod/tipos'); et=[x['etiqueta'] for x in t] if isinstance(t,list) else []
R.append((S,'Análogos ocultos de Producción','ok',200,not any('nálogo' in e for e in et),str(et)[:100]))
# ================= CLAVES (que nadie registre en nombre de otro) Y CAMPOS NUMÉRICOS =================
S='Claves y números'
def lab(lote,**extra): return {'producto_id':sem,'lote':f'CLV-{tag}-{lote}','operario_id':OL,'numericas':num(Sal=2.4,pH=6.9),'conformes':[],**extra}
T(S,'Registro con la clave correcta','ok','POST','/lab/analisis',lab(1))
T(S,'Clave incorrecta','err','POST','/lab/analisis',lab(2,clave='000001'))
T(S,'Sin clave','err','POST','/lab/analisis',lab(3,clave=''))
OTRO=next(o['id'] for o in ops_lab+ops_rec if o['id']!=OL)
T(S,'Con la clave de OTRO operario','err','POST','/lab/analisis',lab(4,clave=pin(OTRO)))
SOLO_REC=[o['id'] for o in G('/operarios') if o['id'] not in {x['id'] for x in ops_lab}]
if SOLO_REC: T(S,'Operario de otra área firmando en Laboratorio','err','POST','/lab/analisis',{**lab(5),'operario_id':SOLO_REC[0],'clave':pin(SOLO_REC[0])})
HDR['X-Admin-Clave']=os.getenv('TRAZA_ADMIN_CLAVE','admin-demo')
T(S,'Admin asigna clave trivial (1234)','err','PUT',f'/admin/operarios/{OL}/clave',{'clave':'1234'})
HDR.pop('X-Admin-Clave')
T(S,'Cambiar mi clave con la actual equivocada','err','POST',f'/operarios/{OL}/clave',{'actual':'000001','nueva':'975310'})
T(S,'Letras en un número ("12abc")','err','POST','/lab/analisis',lab(6,temperatura_prueba='12abc'))
T(S,'"NaN" en un número','err','POST','/lab/analisis',lab(7,temperatura_prueba='NaN'))
T(S,'"Infinity" en una cantidad','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':'Infinity','unidad':'kg','destino':'Producción Análogo','operario_id':OR})
T(S,'Lote con letras en una hoja de producción','err','POST','/prod/registros',{'tipo':'Fraccionado','lote_manual':'25ABC12345','operario_id':OL})
# Bloqueo: tras varios intentos fallidos el operario queda bloqueado un rato, aunque luego ponga la clave buena.
# (Va al final porque deja bloqueado a OL unos minutos.)
for k in range(int(os.getenv('TRAZA_PIN_MAX_FALLOS','5'))): call('POST','/lab/analisis',lab(f'F{k}',clave='000001'))
s,_=T(S,'Bloqueo tras intentos fallidos (clave correcta rechazada)','err','POST','/lab/analisis',lab(8))
if s!=429: R[-1]=(*R[-1][:4],False,f'esperaba 429 (bloqueado), llegó {s}')
# ================= salida =================
fallos=[r for r in R if not r[4]]
print(f'\nTOTAL {len(R)} pruebas · OK {len(R)-len(fallos)} · CON PROBLEMA {len(fallos)}\n')
for r in fallos: print(f'[{r[0]}] {r[1]} | esperaba {r[2]} -> HTTP {r[3]} | {r[5]}')
import sys
sys.exit(1 if fallos else 0)
