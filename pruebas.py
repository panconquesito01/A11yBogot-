"""Pruebas reproducibles: Python 3.10+, pip install playwright, python -m playwright install chromium."""
from pathlib import Path
import csv, os, shutil
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parent
OUT=BASE/'evidencias'; OUT.mkdir(exist_ok=True)
rows=[]; extra=[]; new=[]
def record(target, id, description, expected, observed):
    target.append([id,description,str(expected),str(observed),'Aprobada' if expected==observed else 'Fallida'])
def save(name, data):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['ID','Prueba','Esperado','Observado','Estado']);w.writerows(data)
def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.reader(f))
with sync_playwright() as p:
    path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
    kwargs={'executable_path':path} if path else {}
    b=p.chromium.launch(**kwargs)
    page=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    errors=[]; requests=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    source_file=BASE/'A11yBogota.html' if (BASE/'A11yBogota.html').exists() else BASE/'index.html'
    html=source_file.read_text(encoding='utf-8')
    simulated=os.environ.get('A11Y_STORAGE_DOUBLE')=='1'
    url=source_file.as_uri()
    def route_local(route):
        requests.append(route.request.url);route.abort()
    def load_page(target, stored=None):
        if simulated:
            target.evaluate("data=>{const m=new Map(Object.entries(data));Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k),snapshot:()=>Object.fromEntries(m)}})}",stored or {})
            target.set_content(html)
        else: target.goto(url)
    def reload_page():
        if simulated:
            stored=page.evaluate('localStorage.snapshot()');page.goto('about:blank');load_page(page,stored)
        else: page.reload()
    page.route('http://**/*',route_local);page.route('https://**/*',route_local)
    load_page(page);page.screenshot(path=str(OUT/'inicio.png'),full_page=True)
    def run(mode): page.click('#'+mode);page.click('#run')
    def reset(): page.click('#reset')
    def count(id): return int(page.locator('#'+id).inner_text())
    def evaluate(name, html):
        page.fill('#name',name); page.fill('#source',html); page.click('#run')
    for mode,expected in [('bad',6),('good',0)]:
        reset()
        for i in range(1,4):
            prior=count('alerts');run(mode);actual=count('alerts')-prior
            record(rows,f'{mode}-{i}',f'{mode}, repetición {i}',expected,actual)
            if i==1:
                page.screenshot(path=str(OUT/f'{mode}.png'),full_page=True)
                page.locator('section.results').screenshot(path=str(OUT/f'{mode}_detalle.png'))
        run(mode);record(rows,f'limite-{mode}','Límite de escenarios',3,count('count'))
        if mode=='good':
            with page.expect_download() as dl:page.click('#export')
            dl.value.save_as(str(OUT/'matriz_exportada.csv'))
            record(rows,'csv','Filas de datos exportadas',27,len(read_csv(OUT/'matriz_exportada.csv'))-1)
    reset();record(rows,'reset','Escenarios después de reiniciar',0,count('count'))
    page.click('#run');record(rows,'vacio','Rechazo de entradas vacías',0,count('count'))
    page.set_viewport_size({'width':390,'height':844});record(rows,'movil','Ancho del documento no excede pantalla',True,page.evaluate('document.documentElement.scrollWidth <= innerWidth'));page.screenshot(path=str(OUT/'movil.png'),full_page=True)
    for width in [320,768,1440]:
        page.set_viewport_size({'width':width,'height':900});reset();run('bad');record(extra,f'responsive-{width}','Sin desbordamiento de página con resultados',True,page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    page.set_viewport_size({'width':1440,'height':1000});reset();run('bad');run('good');run('good');page.click('#run')
    record(extra,'limite-mensaje','Mensaje de límite visible',True,'Límite de tres escenarios' in page.locator('#status').inner_text())
    page.screenshot(path=str(OUT/'comparacion.png'),full_page=True)
    with page.expect_download() as dl:page.click('#export')
    dl.value.save_as(str(OUT/'matriz_demostracion.csv'))
    matrix=read_csv(OUT/'matriz_demostracion.csv')
    record(extra,'csv-mixto','27 filas y seis alertas en sesión mixta',(27,6),(len(matrix)-1,sum(r[2]=='Alerta' for r in matrix[1:])))
    base='<!doctype html><html lang="es"><head><title>Prueba</title></head><body><h1>Prueba</h1>{}</body></html>'
    reset();evaluate('Select sin etiqueta',base.format('<select><option>Seleccione</option></select>'));record(extra,'select','Select sin etiqueta detectado',1,count('alerts'))
    reset();evaluate('Etiqueta vacía',base.format('<label><input></label>'));record(extra,'label-vacia','Etiqueta envolvente vacía detectada',1,count('alerts'))
    reset();evaluate('Etiqueta correcta',base.format('<label>Ciudad<select><option>Bogotá</option></select></label>'));record(extra,'label-valida','Select etiquetado',0,count('alerts'))
    reset();evaluate('Entrada extensa','x'*200001);record(extra,'longitud','Rechazo de más de 200.000 caracteres',0,count('count'))
    reset();evaluate(' =1+1',base.format('<img src="https://example.invalid/p.png" alt="Ejemplo"><script>window.ejecutado=1</script>'));record(extra,'script-inerte','Código de entrada no ejecutado',True,page.evaluate('window.ejecutado === undefined'))
    record(extra,'red','Sin solicitudes HTTP externas observadas',0,len(requests))
    with page.expect_download() as dl:page.click('#export')
    safe=OUT/'_csv_check.csv';dl.value.save_as(str(safe));record(extra,'csv-seguro','Neutralización de fórmula en nombre',True,read_csv(safe)[1][0].startswith("'="));safe.unlink()
    keyboard=b.new_page();keyboard.route('http://**/*',route_local);keyboard.route('https://**/*',route_local);load_page(keyboard);keyboard.keyboard.press('Tab');record(extra,'teclado','Primer foco en enlace de salto',True,keyboard.evaluate('document.activeElement.classList.contains("skip")'))
    record(extra,'js','Errores JavaScript durante ensayos',0,len(errors))
    reset();evaluate('Texto plano','texto sin etiquetas');record(new,'texto','Rechazo de texto plano',0,count('count'))
    reset();evaluate('Idioma inválido',base.replace('lang="es"','lang="123"').format(''));record(new,'idioma','Idioma inválido detectado',1,count('alerts'))
    reset();evaluate('Enlace oculto',base.format('<a href="#"><span aria-hidden="true">Oculto</span></a>'));record(new,'enlace-oculto','Texto oculto no basta para nombre',1,count('alerts'))
    reset();evaluate('Etiqueta imagen',base.format('<label><img alt="Nombre"><input></label>'));record(new,'label-imagen','Imagen con alt en etiqueta',0,count('alerts'))
    reset();evaluate('Nuevas reglas',base.format('<button></button><iframe></iframe><div id="a"></div><div id="a"></div>'));record(new,'reglas-nuevas','Tres alertas nuevas',3,count('alerts'))
    page.select_option('#filter','high');record(new,'filtro-alta','Solo botón sin nombre',1,page.locator('#rows tr').count());page.select_option('#filter','medium');record(new,'filtro-media','Marco e identificador duplicado',2,page.locator('#rows tr').count());page.select_option('#filter','all')
    page.locator('section.results').screenshot(path=str(OUT/'nuevas_reglas.png'))
    reset();evaluate('Corregido',base.format('<button>Enviar</button><iframe title="Ayuda"></iframe><div id="a"></div><div id="b"></div>'));record(new,'reglas-nuevas-ok','Cero alertas en caso corregido ampliado',0,count('alerts'))
    reset();evaluate('Repetido',base.format(''));evaluate('Repetido',base.format(''))
    with page.expect_download() as dl:page.click('#export')
    f=OUT/'_ids.csv';dl.value.save_as(str(f));data=read_csv(f);record(new,'identificadores','IDs distintos y 18 filas',({'E1','E2'},18),(set(r[4] for r in data[1:]),len(data)-1));f.unlink()
    reset();page.check('#persist');evaluate('Persistencia',base.format('<p>secreto-sintetico</p>'));record(new,'persistencia-sin-html','No almacena HTML fuente',True,page.evaluate('!localStorage.getItem("a11ybogota.v3.results").includes("secreto-sintetico")'))
    reload_page();record(new,'persistencia-recarga','Recupera escenario guardado',1,count('count'));reset();page.uncheck('#persist');reload_page();record(new,'persistencia-borrado','Elimina resultados guardados',0,count('count'))
    record(new,'js-v3','Sin errores JS en toda la prueba',0,len(errors));record(new,'red-v3','Sin solicitudes externas en toda la prueba',0,len(requests))
    b.close()
save('resultados_pruebas.csv',rows);save('pruebas_complementarias.csv',extra)
save('pruebas_v3.csv',new)
for row in rows+extra+new: print(' | '.join(row))
print(f'Principal: {sum(r[-1]=="Aprobada" for r in rows)}/{len(rows)}; complementaria: {sum(r[-1]=="Aprobada" for r in extra)}/{len(extra)}')
print('Almacenamiento: doble de prueba en memoria' if simulated else 'Almacenamiento: navegador real')
print(f'Ampliación: {sum(r[-1]=="Aprobada" for r in new)}/{len(new)}')
if any(r[-1]=='Fallida' for r in rows+extra+new): raise SystemExit(1)
