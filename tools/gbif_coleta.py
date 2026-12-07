# Coleta de dados públicos da API do GBIF (api.gbif.org, sem token) para o portfólio.
# Nenhum dado de órgão público entra aqui: os nomes de entrada são exemplos montados à mão
# (grafias antigas, sinônimos e erros de digitação comuns em cadastro de fauna).
import json, os, sys, time, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://api.gbif.org/v1/'
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {'User-Agent': 'portfolio-gbif-demo/1.0'}
SP = 'BRA.25_1'  # GADM nível 1 = estado de São Paulo

def get(path, **q):
    url = BASE + path + ('?' + urllib.parse.urlencode(q, doseq=True) if q else '')
    for t in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            if t == 4: raise
            time.sleep(6 * (t + 1))

# entrada (como chegaria num cadastro) -> observação do exemplo
ENTRADAS = [
    ('Sporophila caerulescens', 'nome atual'),
    ('Saltator similis', 'nome atual'),
    ('Sicalis flaveola', 'nome atual'),
    ('Oryzoborus angolensis', 'gênero antigo'),
    ('Oryzoborus maximiliani', 'gênero antigo'),
    ('Carduelis magellanica', 'gênero antigo'),
    ('Lanio cucullatus', 'gênero antigo'),
    ('Aratinga leucophthalma', 'gênero antigo'),
    ('Basileuterus flaveolus', 'gênero antigo'),
    ('Cyanocompsa brissonii', 'gênero antigo'),
    ('Paroaria dominicana', 'nome atual'),
    ('Gnorimopsar chopi', 'nome atual'),
    ('Turdus rufiventris', 'nome atual'),
    ('Amazona aestiva', 'nome atual'),
    ('Sporophila frontalis', 'nome atual'),
    ('Brotogeris tirica', 'nome atual'),
    ('Ramphastos toco', 'nome atual'),
    ('Galus domesticus', 'erro de digitação'),
    ('Callithrix penicilata', 'erro de digitação'),
    ('Saltator simillis', 'erro de digitação'),
    ('Chelonoidis carbonaria', 'nome atual'),
    ('Psittacus erithacus', 'espécie africana'),
    ('Serinus canaria', 'espécie doméstica'),
    ('Puma concolor', 'nome atual'),
]
MAPA = ['Sporophila caerulescens', 'Saltator similis', 'Sicalis flaveola', 'Sporophila angolensis',
        'Turdus rufiventris', 'Gnorimopsar chopi', 'Paroaria dominicana', 'Amazona aestiva',
        'Sporophila frontalis', 'Cyanoloxia brissonii']
LIC_OK = ('publicdomain/zero', 'licenses/by/4.0', 'licenses/by/', 'licenses/by-nc')

def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return ''.join(ch for ch in s if ch.isalnum())

def pt_name(key):
    try:
        res = get(f'species/{key}/vernacularNames', limit=200)['results']
    except Exception:
        return None
    pts = [r['vernacularName'] for r in res if r.get('language') in ('por', 'pt')]
    if not pts: return None
    # nome mais repetido entre as fontes
    cont = {}
    for n in pts:
        k = n.strip().lower(); cont[k] = cont.get(k, 0) + 1
    melhor = max(cont, key=lambda k: (cont[k], -len(k)))
    return melhor[0].upper() + melhor[1:]

def imagem(key, slug):
    from io import BytesIO
    from PIL import Image
    try:
        res = get('occurrence/search', taxonKey=key, mediaType='StillImage', limit=40,
                  license=['CC0_1_0', 'CC_BY_4_0', 'CC_BY_NC_4_0'])['results']
    except Exception:
        return None
    cands = []
    for oc in res:
        for m in oc.get('media', [])[:1]:
            ident = m.get('identifier') or ''
            lic = (m.get('license') or oc.get('license') or '').lower()
            if 'inaturalist' not in ident or m.get('type') != 'StillImage': continue
            rank = 0 if 'zero' in lic else 1 if '/by/' in lic else 2
            nome = 'CC0' if rank == 0 else 'CC BY 4.0' if rank == 1 else 'CC BY-NC 4.0'
            cands.append((rank, ident.replace('/original.', '/medium.'), m, oc, nome))
    cands.sort(key=lambda c: c[0])
    for rank, url, m, oc, nome in cands[:5]:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
                b = r.read()
            im = Image.open(BytesIO(b)).convert('RGB')
            im.thumbnail((420, 320))
            im.save(os.path.join(RAIZ, 'img', 'especies', slug + '.jpg'), quality=80)
        except Exception:
            continue
        return {'arq': 'img/especies/' + slug + '.jpg',
                'autor': m.get('rightsHolder') or m.get('creator') or oc.get('recordedBy') or '',
                'licenca': nome, 'ocorrencia': f"https://www.gbif.org/occurrence/{oc['key']}"}
    return None

def especie(entrada, nota):
    m = get('species/match', name=entrada, kingdom='Animalia', verbose='false')
    if m.get('matchType') == 'NONE':
        return {'entrada': entrada, 'nota': nota, 'match': 'NONE'}
    usage = m.get('usageKey'); aceito_key = m.get('acceptedUsageKey') or m.get('speciesKey') or usage
    ac = get(f'species/{aceito_key}')
    key = ac.get('speciesKey') or ac['key']
    if key != ac['key']: ac = get(f'species/{key}')
    nbr = get('occurrence/search', taxonKey=key, country='BR', limit=0)['count']
    nsp = get('occurrence/search', taxonKey=key, gadmLevel1Gid=SP, limit=0)['count']
    try:
        dist = get(f'species/{key}/distributions', limit=300)['results']
        ocorre = any((d.get('country') == 'BR' or 'brazil' in (d.get('locality') or '').lower()) and
                     d.get('establishmentMeans', 'NATIVE') not in ('INTRODUCED', 'NATURALISED', 'INVASIVE')
                     for d in dist)
    except Exception:
        ocorre = None
    slug = norm(ac.get('canonicalName'))
    return {
        'entrada': entrada, 'nota': nota,
        'match': m.get('matchType'), 'confianca': m.get('confidence'), 'status': m.get('status'),
        'encontrado': m.get('canonicalName'),
        'aceito': ac.get('canonicalName'), 'autor': ac.get('authorship', '').strip(),
        'key': key, 'classe': ac.get('class'), 'ordem': ac.get('order'), 'familia': ac.get('family'),
        'pt': pt_name(key), 'nativa_br': ocorre, 'n_br': nbr, 'n_sp': nsp,
        'img': imagem(key, slug),
    }

def main():
    os.makedirs(os.path.join(RAIZ, 'img', 'especies'), exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        especies = list(ex.map(lambda e: especie(*e), ENTRADAS))
    print('espécies ok', flush=True); print('', sum(1 for e in especies if e.get('match') != 'NONE'), '/', len(especies))

    # municípios de SP no GADM -> código IBGE (por nome normalizado)
    sp = json.load(open(os.path.join(RAIZ, 'data', 'sp.json'), encoding='utf-8'))
    ibge = {norm(m['n']): m['c'] for m in sp['mun']}
    nomes = {d['id']: d['name'] for d in get(f'geocode/gadm/{SP}/subdivisions')}
    gids = list(nomes)
    apelido = {'embu': 'embudasartes', 'mojimirim': 'mogimirim', 'moji-mirim': 'mogimirim',
               'saoluisdoparaitinga': 'saoluizdoparaitinga', 'florinia': 'florinea', 'biritibamirim': 'biritibamirim'}
    gid2ibge, sem = {}, []
    for g, n in nomes.items():
        k = norm(n); k = apelido.get(k, k)
        if k in ibge: gid2ibge[g] = ibge[k]
        else: sem.append(n)
    print('municípios GADM', len(gids), 'casados', len(gid2ibge), 'sem par', sem[:20])

    mapa = []
    for nome in MAPA:
        m = get('species/match', name=nome, kingdom='Animalia', verbose='false')
        key = m.get('acceptedUsageKey') or m.get('usageKey')
        f = get('occurrence/search', taxonKey=key, gadmLevel1Gid=SP, facet='gadmLevel2Gid', facetLimit=1000, limit=0)
        cont = {}
        for c in (f['facets'][0]['counts'] if f.get('facets') else []):
            cod = gid2ibge.get(c['name'])
            if cod: cont[cod] = cont.get(cod, 0) + c['count']
        info = next((e for e in especies if e.get('key') == key), None)
        mapa.append({'nome': nome, 'key': key, 'pt': (info or {}).get('pt') or pt_name(key),
                     'total': sum(cont.values()), 'mun': cont})
        print('mapa', nome, key, sum(cont.values()), len(cont))

    out = {'gerado': time.strftime('%Y-%m-%d'), 'fonte': 'GBIF.org, API pública v1 (species/match, species, vernacularNames, distributions, occurrence/search)',
           'especies': especies, 'mapa': mapa}
    json.dump(out, open(os.path.join(RAIZ, 'data', 'gbif.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('gravado data/gbif.json')

if __name__ == '__main__':
    main()
