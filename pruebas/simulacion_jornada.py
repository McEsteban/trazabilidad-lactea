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
ops_lab=G('/operarios?area=Laboratory'); ops_rec=G('/operarios?area=Receiving')
assert ops_lab and ops_rec
OL,OR=ops_lab[0]['id'],ops_rec[0]['id']
tag=str(int(time.time()))[-5:]
# ================= SUPPLIERS AND RAW MATERIAL RECEIVING =================
S='Receiving/Suppliers'
s,pv=T(S,'Create new supplier','ok','POST','/proveedores',{'nombre':'Simulated Supplier '+tag,'tipo_materia_prima':'Protein base'}); PID=pv['id']
T(S,'Create duplicate supplier','err','POST','/proveedores',{'nombre':'Simulated Supplier '+tag})
T(S,'Create supplier with no name','err','POST','/proveedores',{'nombre':'   '})
prods=G('/lab/productos'); pid={p['nombre']:p['id'] for p in prods}
T(S,'Assign products to the supplier','ok','PUT',f'/proveedores/{PID}/productos',{'producto_ids':[pid['Semi-hard'],pid['Mozzarella']]})
T(S,'Assign nonexistent product','err','PUT',f'/proveedores/{PID}/productos',{'producto_ids':[99999]})
mp1=f'SIM-{tag}-A'
T(S,'Normal raw material receipt','ok','POST','/mp/recepciones',{'lote_mp':mp1,'proveedor_id':PID,'producto':'Protein base','cantidad':800,'unidad':'kg','temperatura':4.5,'operario_id':OR,'caracteristicas':[{'caracteristica':'Color','conforme':True},{'caracteristica':'Odor','conforme':True}],'chofer':'Test driver','hora_llegada':'07:10','hora_salida':'07:40','temperatura_camion':5})
T(S,'Repeated raw material lot','err','POST','/mp/recepciones',{'lote_mp':mp1,'proveedor_id':PID,'producto':'Protein base','cantidad':100,'unidad':'kg','operario_id':OR})
T(S,'Zero quantity','err','POST','/mp/recepciones',{'lote_mp':mp1+'0','proveedor_id':PID,'producto':'Protein base','cantidad':0,'unidad':'kg','operario_id':OR})
T(S,'Negative quantity','err','POST','/mp/recepciones',{'lote_mp':mp1+'N','proveedor_id':PID,'producto':'Protein base','cantidad':-50,'unidad':'kg','operario_id':OR})
T(S,'Nonexistent supplier','err','POST','/mp/recepciones',{'lote_mp':mp1+'P','proveedor_id':99999,'producto':'Protein base','cantidad':50,'unidad':'kg','operario_id':OR})
T(S,'Nonexistent operator','err','POST','/mp/recepciones',{'lote_mp':mp1+'O','proveedor_id':PID,'producto':'Protein base','cantidad':50,'unidad':'kg','operario_id':99999})
T(S,'Empty lot','err','POST','/mp/recepciones',{'lote_mp':'  ','proveedor_id':PID,'producto':'Protein base','cantidad':50,'unidad':'kg','operario_id':OR})
T(S,'Absurd temperature (500 °C)','err','POST','/mp/recepciones',{'lote_mp':mp1+'T','proveedor_id':PID,'producto':'Protein base','cantidad':50,'unidad':'kg','temperatura':500,'operario_id':OR})
T(S,'Unknown physical characteristic','err','POST','/mp/recepciones',{'lote_mp':mp1+'C','proveedor_id':PID,'producto':'Protein base','cantidad':50,'unidad':'kg','operario_id':OR,'caracteristicas':[{'caracteristica':'Made-up','conforme':False}]})
T(S,'Receipt with a non-conforming characteristic','ok','POST','/mp/recepciones',{'lote_mp':mp1+'B','proveedor_id':PID,'producto':'Protein base','cantidad':120,'unidad':'kg','temperatura':9.0,'operario_id':OR,'caracteristicas':[{'caracteristica':'Odor','conforme':False}],'observaciones':'Sour odor'})
T(S,'Arrival time with invalid format','err','POST','/mp/recepciones',{'lote_mp':mp1+'H','proveedor_id':PID,'producto':'Protein base','cantidad':50,'unidad':'kg','operario_id':OR,'hora_llegada':'25:99'})
# despachos MP
T(S,'Partial raw material dispatch','ok','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':300,'unidad':'kg','destino':'Analog production','operario_id':OR,'chofer':'In-house'})
T(S,'Raw material dispatch exceeds balance','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':600,'unidad':'kg','destino':'Analog production','operario_id':OR})
T(S,'Raw material dispatch, nonexistent lot','err','POST','/mp/despachos',{'lote_mp':'NOEXISTE','cantidad':5,'unidad':'kg','destino':'X','operario_id':OR})
T(S,'Raw material dispatch, negative quantity','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':-5,'unidad':'kg','destino':'X','operario_id':OR})
T(S,'Raw material dispatch, empty destination','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':5,'unidad':'kg','destino':' ','operario_id':OR})
T(S,'Raw material dispatch exactly the balance','ok','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':500,'unidad':'kg','destino':'Bakery cheese production','operario_id':OR})
T(S,'Dispatch with zero balance','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':1,'unidad':'kg','destino':'X','operario_id':OR})
T(S,'Depleted lot leaves the available list','ok','GET','/mp/lotes-disponibles')
disp=[x['lote_mp'] for x in G('/mp/lotes-disponibles')]
R.append((S,'Depleted lot does NOT appear as available','ok',200,mp1 not in disp,''))
T(S,'Listar recepciones','ok','GET','/mp/recepciones?limit=5'); T(S,'Listar despachos','ok','GET','/mp/despachos?limit=5')
T(S,'Supplier statistics','ok','GET',f'/estadistica/proveedores/{PID}'); T(S,'Statistics for a nonexistent supplier','err','GET','/estadistica/proveedores/99999')
rl=G('/reportes/movimientos?limit=3')   # the PDF goes by movement number (as on screen), not by receipt
if rl and isinstance(rl,list) and 'id' in rl[0]: T(S,'Receipt PDF','ok','GET',f"/reportes/movimiento/{rl[0]['id']}.pdf",raw=True)
T(S,'Suppliers PDF','ok','GET','/reportes/proveedores.pdf',raw=True)
# ================= LABORATORY =================
S='Laboratory'
def num(**k): return [{'prueba':a,'valor':v} for a,v in k.items()]
sem=pid['Semi-hard']; moz=pid['Mozzarella']
s,a=T(S,'Conforming semi-hard (FP)','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-1','tipo_muestra':'producto_terminado','operario_id':OL,'temperatura_prueba':20,'numericas':num(Salt=2.4,pH=6.9,Moisture=52),'conformes':[{'prueba':x,'conforme':True} for x in('Color','Flavor','Odor','Texture')]}); A1=a.get('id') if isinstance(a,dict) else None
s,a2=T(S,'Semi-hard with pH and moisture out of range','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-2','operario_id':OL,'numericas':num(Salt=2.4,pH=7.6,Moisture=60),'conformes':[]})
R.append((S,'  -> the result must be no_conforme','ok',s,isinstance(a2,dict) and a2.get('resultado')=='no_conforme',str(a2)[:100]))
s,a3=T(S,'Semi-hard with non-conforming sensory','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-3','operario_id':OL,'numericas':num(Salt=2.4,pH=6.9,Moisture=52),'conformes':[{'prueba':'Flavor','conforme':False}]})
R.append((S,'  -> bad sensory must give no_conforme','ok',s,isinstance(a3,dict) and a3.get('resultado')=='no_conforme',str(a3)[:100]))
T(S,'Raw material with supplier','ok','POST','/lab/analisis',{'producto_id':sem,'lote':mp1,'tipo_muestra':'materia_prima','proveedor_id':PID,'operario_id':OL,'numericas':num(Salt=2.0,pH=6.9,Moisture=51),'conformes':[]})
T(S,'Raw material WITHOUT supplier','err','POST','/lab/analisis',{'producto_id':sem,'lote':'MP-X','tipo_muestra':'materia_prima','operario_id':OL,'numericas':num(pH=6.9),'conformes':[]})
T(S,'Mozzarella with melt test','ok','POST','/lab/analisis',{'producto_id':moz,'lote':f'MOZ-{tag}','operario_id':OL,'temperatura_prueba':22,'numericas':num(Salt=1.8,pH=5.2,Moisture=44),'conformes':[{'prueba':'Melt','conforme':True}]})
T(S,'Mozzarella without melt test','err','POST','/lab/analisis',{'producto_id':moz,'lote':f'MOZ-{tag}B','operario_id':OL,'numericas':num(Salt=1.8,pH=5.2,Moisture=44),'conformes':[]})
T(S,'Nonexistent product','err','POST','/lab/analisis',{'producto_id':99999,'lote':'X1','operario_id':OL,'numericas':[],'conformes':[]})
T(S,'Empty lot','err','POST','/lab/analisis',{'producto_id':sem,'lote':' ','operario_id':OL,'numericas':num(pH=6.9),'conformes':[]})
T(S,'Test that does not exist for the product','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X2','operario_id':OL,'numericas':num(MadeUp=3),'conformes':[]})
T(S,'Negative numeric value (pH -3)','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X3','operario_id':OL,'numericas':num(pH=-3),'conformes':[]})
T(S,'Moisture 250 %','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X4','operario_id':OL,'numericas':num(Moisture=250),'conformes':[]})
T(S,'Analysis with no measurement','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X5','operario_id':OL,'numericas':[],'conformes':[]})
T(S,'Same test repeated in the analysis','err','POST','/lab/analisis',{'producto_id':sem,'lote':'X6','operario_id':OL,'numericas':num(pH=6.9)+num(pH=6.8),'conformes':[]})
T(S,'Same lot analyzed twice','ok','POST','/lab/analisis',{'producto_id':sem,'lote':f'SEM-{tag}-1','operario_id':OL,'numericas':num(pH=6.9),'conformes':[]})
T(S,'List analyses by lot','ok','GET',f'/lab/analisis?lote=SEM-{tag}-1')
if A1: T(S,'Analysis detail','ok','GET',f'/lab/analisis/{A1}'); T(S,'Analysis PDF','ok','GET',f'/reportes/laboratorio/{A1}.pdf',raw=True)
T(S,'Nonexistent detail','err','GET','/lab/analisis/999999')
# ================= PRODUCTION =================
S='Production'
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
# Portioning F-FRA
c=cat('Portioning'); cf=[x for x in c if x['presentacion'].startswith('Portioned')][0]; o=opp('Portioning')
base=dict(tipo='Portioning',tanda=1,fecha_elaboracion=FECHA,catalogo_id=cf['id'],operario_id=o,materias_primas=[L(tipo='Block',lote='B1',cantidad_kg=100)],producto_terminado=[L(tipo=cf['presentacion'],unidades=80,cantidad_kg=80)],recortes=[L(tipo='Trimmings',cantidad_kg=15)],hora_inicio='07:00',hora_final='10:00')
s,r1=reg('Normal portioning','ok',base)
s,r2=reg('Portioning, 2nd lot of the same product (batch 2)','ok',{**base,'tanda':2})
reg('Portioning repeating batch 1 (duplicate)','err',base)
reg('Portioning without batch','err',{**base,'tanda':None})
reg('Portioning with batch 6','err',{**base,'tanda':6})
reg('Portioning with batch 0','err',{**base,'tanda':0})
if isinstance(r1,dict) and isinstance(r2,dict): R.append((S,'  -> distinct, consecutive lots','ok',s,r1.get('codigo_lote')!=r2.get('codigo_lote'),f"{r1.get('codigo_lote')} / {r2.get('codigo_lote')}"))
reg('Portioning: finished product larger than raw material','err',{**base,'producto_terminado':[L(tipo='x',unidades=200,cantidad_kg=200)]})
reg('Portioning with negative quantity','err',{**base,'materias_primas':[L(tipo='Block',lote='B1',cantidad_kg=-100)]})
reg('Portioning without raw material','err',{**base,'materias_primas':[]})
reg('Portioning without operator','err',{k:v for k,v in base.items() if k!='operario_id'})
reg('Portioning with nonexistent operator','err',{**base,'operario_id':99999})
reg('Portioning with a product from another sheet (Mozzarella block)','err',{**base,'catalogo_id':[x for x in cat('Mozzarella')][0]['id']}) if cat('Mozzarella') and cat('Mozzarella')[0]['id'] not in [x['id'] for x in c] else None
reg('Portioning with nonexistent product','err',{**base,'catalogo_id':999999})
reg('Portioning with a future date (1 year)','err',{**base,'fecha_elaboracion':'2027-11-03'})
reg('Portioning end time before start time','err',{**base,'hora_inicio':'10:00','hora_final':'07:00'})
T(S,'Calculate portioning balance','ok','POST','/prod/calcular',base)
# Packaging / Mozzarella F-EMP
for tp in ('Packaging','Mozzarella'):
    c=cat(tp)
    if not c: R.append((S,f'{tp}: empty catalog','ok',0,False,'no products')); continue
    cx=c[0]; o=opp(tp)
    b=dict(tipo=tp,tanda=4,fecha_elaboracion=FECHA,catalogo_id=cx['id'],operario_id=o,materias_primas=[L(tipo='Block',lote='B2',cantidad_kg=60)],unidades_total=100,hora_inicio='08:00',hora_final='11:00')
    reg(f'{tp} normal','ok',b); reg(f'{tp}: more product than raw material','err',{**b,'unidades_total':100000}); reg(f'{tp}: negative units','err',{**b,'unidades_total':-5})
# Bakery cheese / Smoked
for tp in ('Bakery cheese','Smoked'):
    c=cat(tp)
    if not c: R.append((S,f'{tp}: empty catalog','ok',0,False,'no products')); continue
    cx=c[0]; o=opp(tp)
    b=dict(tipo=tp,tanda=3,fecha_elaboracion=FECHA,catalogo_id=cx['id'],operario_id=o,materias_primas=[L(tipo='Protein base',lote=mp1,cantidad_kg=200)],aditivos=[L(tipo='Salt',cantidad_kg=5),L(tipo='Water',cantidad_kg=40)],producto_terminado=[L(tipo=cx['presentacion'],cantidad_kg=210)],proceso={'marmita':'1','temperatura':'72','tiempo':'45 min'},hora_inicio='06:30',hora_final='09:30')
    reg(f'{tp} normal','ok',b); st,cv=T(S,f'{tp}: calculate with more product than raw material (must warn)','ok','POST','/prod/calcular',{**b,'producto_terminado':[L(tipo='x',cantidad_kg=900)]})
    R.append((S,'  -> the balance warning appears','ok',200,bool(isinstance(cv,dict) and cv.get('advertencias')),str(cv)[:100])); reg(f'{tp}: without finished product','err',{**b,'producto_terminado':[]})
# Dehydrated
c=cat('Dehydration input'); o=opp('Dehydration input')
if c:
    b=dict(tipo='Dehydration input',tanda=1,fecha_elaboracion=FECHA,catalogo_id=c[0]['id'],operario_id=o,materias_primas=[L(tipo=c[0]['producto'],lote='Q1',detalle='Demo Cheesemaker',cantidad_kg=120)],aditivos=[L(tipo='Salt',cantidad_kg=4)])
    s,e=reg('Dehydration input','ok',b); lote_d=e.get('codigo_lote') if isinstance(e,dict) else None
    ab=G('/prod/deshidratado/lotes-abiertos'); R.append((S,'  -> the lot shows as open','ok',200,any(x.get('codigo_lote',x.get('lote'))==lote_d for x in ab) if lote_d else False,str(ab)[:100]))
    od=opp('Dehydration output')
    reg('Dehydration output: weighs more than what went in','err',dict(tipo='Dehydration output',operario_id=od,lote_origen=lote_d,producto_terminado=[L(tipo='Dry',cantidad_kg=500)]))
    reg('Dehydration output with nonexistent lot','err',dict(tipo='Dehydration output',operario_id=od,lote_origen='0000000000',producto_terminado=[L(tipo='Dry',cantidad_kg=50)]))
    reg('Normal dehydration output','ok',dict(tipo='Dehydration output',operario_id=od,lote_origen=lote_d,producto_terminado=[L(tipo='Dry',cantidad_kg=70)]))
    reg('Dehydration output a 2nd time for the same lot','err',dict(tipo='Dehydration output',operario_id=od,lote_origen=lote_d,producto_terminado=[L(tipo='Dry',cantidad_kg=10)]))
reg('Nonexistent production type','err',{**base,'tipo':'Made-up'})
# Pasteurization (sheet: date, incoming lots with their weight, total going out)
op_p=opp('Pasteurization')
past=dict(tipo='Pasteurization',operario_id=op_p,materias_primas=[L(lote='1234567890',cantidad_kg=500),L(lote='1234567891',cantidad_kg=300)],producto_terminado=[L(cantidad_kg=780)])
s,rp=reg('Normal pasteurization','ok',past)
if s==201:
    R.append((S,'Pasteurization: balance 800 in / 780 out / loss 20','ok',201,(rp['mp_total_kg'],rp['pt_total_kg'],rp['merma_kg'])==(800,780,20),str(rp.get('codigo_lote'))))
    s2,rp2=reg('Pasteurization, 2nd of the same day (next sequence)','ok',past)
    R.append((S,'Pasteurization: distinct lots on the same day','ok',s2,s2==201 and rp2['codigo_lote']!=rp['codigo_lote'],str(rp2.get('codigo_lote'))))
    T(S,'Pasteurization PDF','ok','GET',f"/reportes/produccion/{rp['registro_id']}.pdf",raw=True)
reg('Pasteurization without lots','err',{**past,'materias_primas':[]})
reg('Pasteurization without output total','err',{**past,'producto_terminado':[]})
reg('Pasteurization: more out than in (warning, does not block)','ok',{**past,'producto_terminado':[L(cantidad_kg=900)]})
reg('Pasteurization with negative weight','err',{**past,'materias_primas':[L(lote='1',cantidad_kg=-5)]})
# Admin panel: each supplier's products
HDR['X-Admin-Clave']='admin-demo'
sp,pp=T('Admin suppliers',"View the supplier's products",'ok','GET',f'/admin/proveedores/{PID}/productos')
if isinstance(pp,dict):
    R.append(('Admin suppliers','Assigned and available do not overlap','ok',200,not({x['id'] for x in pp['asignados']}&{x['id'] for x in pp['disponibles']}),''))
    libre=pp['disponibles'][0]['id']
    T('Admin suppliers','Assign product','ok','POST',f'/admin/proveedores/{PID}/productos/{libre}')
    T('Admin suppliers','Assign again (idempotent)','ok','POST',f'/admin/proveedores/{PID}/productos/{libre}')
    T('Admin suppliers','Remove product','ok','DELETE',f'/admin/proveedores/{PID}/productos/{libre}')
T('Admin suppliers','Nonexistent supplier','err','GET','/admin/proveedores/99999/productos')
T('Admin suppliers','Nonexistent product','err','POST',f'/admin/proveedores/{PID}/productos/99999')
HDR.clear()
T('Admin suppliers','Without admin password','err','GET',f'/admin/proveedores/{PID}/productos')
T(S,'List records','ok','GET','/prod/registros?limit=10')
# ================= AGENTS =================
S='Agents'
s,ag=T(S,'Create agent','ok','POST','/agentes',{'nombre':'Simulated Agent '+tag}); AID=ag['id']
T(S,'Create duplicate agent','err','POST','/agentes',{'nombre':'Simulated Agent '+tag})
disp=[x for x in G('/agentes/producto-disponible') if x['saldo']>=40]     # a lot with enough balance to dispatch 20
if disp:
    d0=disp[0]; sal=d0['saldo']
    T(S,'Dispatch: nonexistent lot','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':'0000000000','cantidad':5}]})
    T(S,'Dispatch: quantity above balance','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':sal+1000}]})
    T(S,'Dispatch: negative quantity','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':-3}]})
    T(S,'Dispatch: no lines','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[]})
    T(S,'Dispatch: no driver','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':' ','lineas':[{'lote':d0['lote'],'cantidad':5}]})
    T(S,'Dispatch: nonexistent agent','err','POST','/agentes/despachos',{'agente_id':99999,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':5}]})
    T(S,'Dispatch: same lot in 2 lines that together exceed the balance','err','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'cantidad':sal},{'lote':d0['lote'],'cantidad':sal}]})
    s,dd=T(S,'Normal dispatch (20 units)','ok','POST','/agentes/despachos',{'agente_id':AID,'operario_id':OR,'chofer':'Test driver','hora_llegada':'13:00','hora_salida':'13:30','temperatura_camion':4,'lineas':[{'lote':d0['lote'],'cantidad':20}]})
    nuevo=[x for x in G('/agentes/producto-disponible') if x['lote']==d0['lote']][0]['saldo']
    R.append((S,'  -> the lot balance drops by exactly 20','ok',200,abs(nuevo-(sal-20))<1e-6,f'{sal} -> {nuevo}'))
    da=G(f'/agentes/{AID}/despachos-abiertos'); R.append((S,'  -> dispatch shows as open','ok',200,bool(da),str(da)[:100]))
    did=dd.get('movimiento_id') if isinstance(dd,dict) else None
    if did:
        T(S,'Receipt: returns more than dispatched','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'devuelta':50}]})
        T(S,'Receipt: negative return','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'devuelta':-1}]})
        T(S,'Receipt: lot that was not in the dispatch','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':'0000000000','devuelta':1}]})
        T(S,'Normal receipt (returns 5)','ok','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Test driver','lineas':[{'lote':d0['lote'],'devuelta':5}]})
        T(S,'Receipt a 2nd time for the same dispatch','err','POST','/agentes/recepciones',{'despacho_id':did,'operario_id':OR,'chofer':'Pedro','lineas':[{'lote':d0['lote'],'devuelta':1}]})
        T(S,'Receipt for a nonexistent dispatch','err','POST','/agentes/recepciones',{'despacho_id':999999,'operario_id':OR,'chofer':'P','lineas':[{'lote':d0['lote'],'devuelta':1}]})
        T(S,'Dispatch PDF','ok','GET',f'/reportes/movimiento/{did}.pdf',raw=True)
        res=[x for x in G('/agentes/resumen') if x['agente_id']==AID]
        R.append((S,'  -> summary: dispatched 20, returned 5, sold 15','ok',200,bool(res) and (res[0]['despachado'],res[0]['devuelto'],res[0]['vendido'])==(20,5,15),str(res)[:120]))
    # returned product goes back into the balance
    nuevo2=[x for x in G('/agentes/producto-disponible') if x['lote']==d0['lote']][0]['saldo']
    R.append((S,'  -> what is returned goes back to the balance (sal-15)','ok',200,abs(nuevo2-(sal-15))<1e-6,f'{nuevo2} expected {sal-15}'))
T(S,'Agents summary','ok','GET','/agentes/resumen')
# ================= CONCURRENCY / LOAD =================
S='Concurrency'
import threading
res=[]
def w(i):
    s,j=call('POST','/lab/analisis',{'producto_id':sem,'lote':f'CC-{tag}-{i}','operario_id':OL,'numericas':[{'prueba':'pH','valor':6.9}],'conformes':[]}); res.append(s)
th=[threading.Thread(target=w,args=(i,)) for i in range(30)]; t0=time.time(); [t.start() for t in th]; [t.join() for t in th]
R.append((S,'30 simultaneous analyses','ok',200,all(x==201 or x==200 for x in res),f'{sorted(set(res))} in {time.time()-t0:.1f}s'))
# simultaneous production lots of the same product (must not repeat a code)
cf=[x for x in cat('Portioning') if x['presentacion'].startswith('Portioned')][0]; o=opp('Portioning'); out=[]
bb=dict(tipo='Portioning',tanda=1,catalogo_id=cf['id'],operario_id=o,materias_primas=[L(tipo='Block',lote='B1',cantidad_kg=100)],producto_terminado=[L(tipo=cf['presentacion'],unidades=80,cantidad_kg=80)],recortes=[L(tipo='Trimmings',cantidad_kg=15)],fecha_elaboracion=FECHA)
def w2(i):
    s,j=call('POST','/prod/registros',{**bb,'tanda':i%5+1}); out.append((s,j.get('codigo_lote') if isinstance(j,dict) else str(j)[:60]))
th=[threading.Thread(target=w2,args=(i,)) for i in range(8)]; [t.start() for t in th]; [t.join() for t in th]
cods=[c for s,c in out if s in(200,201)]
R.append((S,'8 simultaneous records (repeated batches): no duplicates and no 5xx','ok',200,len(cods)==len(set(cods)) and len(cods)==len(out)-sum(1 for s,_ in out if s==409) and not any(s>=500 for s,_ in out),f'{len(cods)} ok, {len(set(cods))} unique; statuses {sorted(set(s for s,_ in out))}'))
t=G('/prod/tipos'); et=[x['etiqueta'] for x in t] if isinstance(t,list) else []
R.append((S,'Analogs hidden from Production','ok',200,not any('Analog' in e for e in et),str(et)[:100]))
# ================= PINS (nobody records on someone else's behalf) AND NUMERIC FIELDS =================
S='PINs and numbers'
def lab(lote,**extra): return {'producto_id':sem,'lote':f'CLV-{tag}-{lote}','operario_id':OL,'numericas':num(Salt=2.4,pH=6.9),'conformes':[],**extra}
T(S,'Record with the correct PIN','ok','POST','/lab/analisis',lab(1))
T(S,'Wrong PIN','err','POST','/lab/analisis',lab(2,clave='000001'))
T(S,'No PIN','err','POST','/lab/analisis',lab(3,clave=''))
OTRO=next(o['id'] for o in ops_lab+ops_rec if o['id']!=OL)
T(S,"With ANOTHER operator's PIN",'err','POST','/lab/analisis',lab(4,clave=pin(OTRO)))
SOLO_REC=[o['id'] for o in G('/operarios') if o['id'] not in {x['id'] for x in ops_lab}]
if SOLO_REC: T(S,'Operator from another area signing in Laboratory','err','POST','/lab/analisis',{**lab(5),'operario_id':SOLO_REC[0],'clave':pin(SOLO_REC[0])})
HDR['X-Admin-Clave']=os.getenv('TRAZA_ADMIN_CLAVE','admin-demo')
T(S,'Admin assigns a trivial PIN (1234)','err','PUT',f'/admin/operarios/{OL}/clave',{'clave':'1234'})
HDR.pop('X-Admin-Clave')
T(S,'Change my PIN with the wrong current one','err','POST',f'/operarios/{OL}/clave',{'actual':'000001','nueva':'975310'})
T(S,'Letters in a number ("12abc")','err','POST','/lab/analisis',lab(6,temperatura_prueba='12abc'))
T(S,'"NaN" in a number','err','POST','/lab/analisis',lab(7,temperatura_prueba='NaN'))
T(S,'"Infinity" in a quantity','err','POST','/mp/despachos',{'lote_mp':mp1,'cantidad':'Infinity','unidad':'kg','destino':'Analog production','operario_id':OR})
T(S,'Lot with letters on a production sheet','err','POST','/prod/registros',{'tipo':'Portioning','lote_manual':'25ABC12345','operario_id':OL})
# Lockout: after several failed attempts the operator is locked for a while, even if they then enter the right PIN.
# (It goes last because it leaves OL locked for a few minutes.)
for k in range(int(os.getenv('TRAZA_PIN_MAX_FALLOS','5'))): call('POST','/lab/analisis',lab(f'F{k}',clave='000001'))
s,_=T(S,'Lockout after failed attempts (correct PIN rejected)','err','POST','/lab/analisis',lab(8))
if s!=429: R[-1]=(*R[-1][:4],False,f'expected 429 (locked), got {s}')
# ================= output =================
fallos=[r for r in R if not r[4]]
print(f'\nTOTAL {len(R)} tests · OK {len(R)-len(fallos)} · WITH PROBLEMS {len(fallos)}\n')
for r in fallos: print(f'[{r[0]}] {r[1]} | expected {r[2]} -> HTTP {r[3]} | {r[5]}')
import sys
sys.exit(1 if fallos else 0)
