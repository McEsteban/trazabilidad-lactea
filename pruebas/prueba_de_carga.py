import asyncio, httpx, random, time, sys, datetime, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claves_demo import asignar_claves, firmar
B=os.getenv('TRAZA_URL','http://localhost:8000')
N=int(sys.argv[1]); DUR=int(sys.argv[2]); THINK=(float(sys.argv[3]),float(sys.argv[4])) if len(sys.argv)>4 else (.05,.4); tag=str(int(time.time()))[-6:]
lat=collections.defaultdict(list); err=collections.Counter(); st=collections.Counter()
async def req(c,name,m,p,**k):
    if 'json' in k: k['json']=firmar(k['json'])
    t=time.perf_counter()
    try:
        r=await c.request(m,p,**k); d=(time.perf_counter()-t)*1000
        lat[name].append(d); st[(name,r.status_code)]+=1
        if r.status_code>=500: err[name]+=1
        return r
    except Exception as e:
        err[name+' EXC '+type(e).__name__]+=1
async def dispositivo(i,c,ctx,fin):
    n=0; rnd=random.Random(i)
    while time.time()<fin:
        n+=1; a=rnd.random()
        if a<.30:
            await req(c,'GET listas','GET',rnd.choice(['/lab/productos','/proveedores','/operarios?area=Laboratorio','/mp/lotes-disponibles','/agentes/producto-disponible','/prod/tipos','/prod/catalogo?tipo=Fraccionado','/agentes/resumen','/prod/registros?limit=20']))
        elif a<.50:
            await req(c,'POST lab análisis','POST','/lab/analisis',json={'producto_id':ctx['sem'],'lote':f'LD{tag}-{i}-{n}','operario_id':ctx['ol'],'numericas':[{'prueba':'pH','valor':round(rnd.uniform(6.8,7.0),2)},{'prueba':'Sal','valor':2.4}],'conformes':[{'prueba':'Color','conforme':True}]})
        elif a<.65:
            await req(c,'POST recepción MP','POST','/mp/recepciones',json={'lote_mp':f'LD{tag}-{i}-{n}','proveedor_id':ctx['pid'],'producto':'Base Proteica','cantidad':rnd.randint(100,900),'unidad':'kg','temperatura':4.5,'operario_id':ctx['or'],'caracteristicas':[{'caracteristica':'Color','conforme':True}]})
        elif a<.80:
            f=str(datetime.date(2025,1,1)+datetime.timedelta(days=rnd.randint(0,300)))
            await req(c,'POST producción','POST','/prod/registros',json={'tipo':'Fraccionado','tanda':rnd.randint(1,5),'catalogo_id':ctx['cat']['id'],'operario_id':ctx['of'],'fecha_elaboracion':f,'materias_primas':[{'tipo':'Block','lote':'B','cantidad_kg':100}],'producto_terminado':[{'tipo':'x','unidades':80,'cantidad_kg':80}],'recortes':[{'tipo':'R','cantidad_kg':15}]})
        elif a<.90:
            await req(c,'POST despacho agente','POST','/agentes/despachos',json={'agente_id':ctx['ag'],'operario_id':ctx['or'],'chofer':'Chofer '+str(i),'lineas':[{'lote':ctx['lote'],'cantidad':1}]})
        else:
            await req(c,'GET PDF','GET','/reportes/proveedores.pdf')
        await asyncio.sleep(rnd.uniform(*THINK))
async def main():
    asignar_claves(B)
    async with httpx.AsyncClient(base_url=B,timeout=60,limits=httpx.Limits(max_connections=N*2)) as c:
        g=lambda p: c.get(p)
        prods={x['nombre']:x['id'] for x in (await g('/lab/productos')).json()}
        cat=[x for x in (await g('/prod/catalogo?tipo=Fraccionado')).json() if x['presentacion'].startswith('Fraccionado')][0]
        ctx=dict(sem=prods['Semiduro'],ol=(await g('/operarios?area=Laboratorio')).json()[0]['id'],or_=None)
        ctx['or']=(await g('/operarios?area=Recepci%C3%B3n')).json()[0]['id']; ctx['of']=(await g('/operarios?tipo=Fraccionado')).json()[0]['id']
        ctx['pid']=(await g('/proveedores')).json()[0]['id']; ctx['cat']=cat
        ctx['ag']=(await c.post('/agentes',json={'nombre':f'Agente carga {tag}'})).json()['id']
        disp=(await g('/agentes/producto-disponible')).json(); ctx['lote']=disp[0]['lote']; ctx['saldo0']=disp[0]['saldo']
        t0=time.time(); fin=t0+DUR
        await asyncio.gather(*[dispositivo(i,c,ctx,fin) for i in range(N)])
        el=time.time()-t0; tot=sum(len(v) for v in lat.values())
        print(f'\n== {N} dispositivos · {DUR}s · {tot} peticiones · {tot/el:.1f} req/s ==')
        print(f'{"operación":<24}{"n":>6}{"p50":>8}{"p95":>8}{"p99":>8}{"máx":>8} ms')
        for k,v in sorted(lat.items()):
            v=sorted(v); q=lambda p: v[min(len(v)-1,int(p*len(v)))]
            print(f'{k:<24}{len(v):>6}{q(.5):>8.0f}{q(.95):>8.0f}{q(.99):>8.0f}{v[-1]:>8.0f}')
        print('estados:',dict(sorted((f'{k[0]} {k[1]}',v) for k,v in st.items() if k[1]>=400)) or 'solo 2xx')
        print('errores 5xx / excepciones:',dict(err) or 'ninguno')
        sal=[x for x in (await g('/agentes/producto-disponible')).json() if x['lote']==ctx['lote']]
        desp=st[('POST despacho agente',201)]
        print(f"despachos de 1 unidad aceptados: {desp}; saldo {ctx['saldo0']} -> {sal[0]['saldo'] if sal else 0} (esperado {ctx['saldo0']-desp})")
asyncio.run(main())
