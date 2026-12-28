#!/usr/bin/env python3
"""AI Visibility - месячный снимок бренда.

Один прогон = одна точка на графике. Запуск:

    python3 tools/snapshot.py --label M1 --date 2026-11-03
    python3 tools/snapshot.py --label M1 --engines perplexity   # если нет кредитов GPT/Gemini

Что делает:
  1. гонит замороженную панель вопросов через движки (3 прогона на вопрос)
  2. считает частоту доменов -> share of voice среди бизнес-источников
  3. гонит memory-промпты без веб-поиска (память моделей)
  4. снимает технический скор geo_audit по обоим доменам
  5. считает индекс AVI 0-100 и дописывает точку в data/history.json
  6. пересобирает дашборд

Ключи: ~/geo-optimizer-skill/.env.local (путь можно задать через GEO_ENV_FILE)
"""
import argparse, json, os, re, subprocess, sys, time, urllib.request, urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser('~')
# Где лежат ключи. Порядок: переменная GEO_ENV_FILE -> .env.local рядом со скриптами
# -> стандартное место установки geo-optimizer-skill.
ENV = os.environ.get('GEO_ENV_FILE') or next(
    (p for p in (os.path.join(ROOT, '.env.local'),
                 os.path.join(HOME, 'geo-optimizer-skill/.env.local'))
     if os.path.exists(p)),
    os.path.join(HOME, 'geo-optimizer-skill/.env.local'))


def _find_geo_bin():
    """Путь до CLI geo-optimizer: переменная GEO_BIN, типовая установка, иначе PATH."""
    cand = [os.environ.get('GEO_BIN'),
            os.path.join(HOME, 'geo-optimizer-skill/.venv/bin/geo'),
            os.path.join(HOME, '.venvs/geo-optimizer-skill/bin/geo')]
    for c in cand:
        if c and os.path.exists(c):
            return c
    from shutil import which
    return which('geo') or os.path.join(HOME, 'geo-optimizer-skill/.venv/bin/geo')


GEO_BIN = _find_geo_bin()
# Системные промпты строятся из config.json: language (на каком языке спрашиваем),
# country_name (как называется страна в промпте для движков).
SYS_SEARCH_TPL = ('Answer in {lang}. Name specific companies and services with links '
                  'where relevant. Cite your sources.')
SYS_MEMORY_TPL = ('Answer in {lang}, briefly. If you do not know - say plainly "I do not know". '
                  'Do not invent company names.')
SYS_SEARCH = SYS_MEMORY = None  # заполняются в main() из конфига


def load_env():
    if not os.path.exists(ENV):
        return
    for line in open(ENV, encoding='utf-8'):
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', **headers})
    try:
        return json.load(urllib.request.urlopen(req, timeout=timeout)), None
    except urllib.error.HTTPError as e:
        return None, f'HTTP {e.code}: {e.read().decode()[:200]}'
    except Exception as e:
        return None, str(e)


def host(u):
    h = urlparse(u).netloc.lower().replace('www.', '')
    return h or u.lower().replace('www.', '')


# ---------- движки ----------

def ask_openai(q, model, loc, search=True):
    body = {'model': model, 'input': q,
            'instructions': SYS_SEARCH if search else SYS_MEMORY}
    if search:
        tool = {'type': 'web_search'}
        if loc:
            tool['user_location'] = {'type': 'approximate', **loc}
        body['tools'] = [tool]
    d, err = post('https://api.openai.com/v1/responses', body,
                  {'Authorization': 'Bearer ' + os.environ.get('OPENAI_API_KEY', '')})
    if not d:
        return {'error': err}
    text, urls = '', []
    for item in d.get('output', []):
        if item.get('type') == 'message':
            for c in item.get('content', []):
                text += c.get('text', '')
                for a in c.get('annotations', []):
                    if a.get('type') == 'url_citation' and a.get('url'):
                        urls.append(a['url'])
    return {'text': text, 'urls': urls}


def ask_gemini(q, model, loc, search=True):
    key = os.environ.get('GEMINI_API_KEY', '')
    sysi = SYS_SEARCH if search else SYS_MEMORY
    if search and loc:
        sysi += f" The user is located in {loc['city']}, {loc['region']}, {loc.get('country_name', loc['country'])}."
    body = {'contents': [{'parts': [{'text': q}]}],
            'systemInstruction': {'parts': [{'text': sysi}]}}
    if search:
        body['tools'] = [{'google_search': {}}]
    d, err = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}'
                  f':generateContent?key={key}', body, {})
    if not d:
        return {'error': err}
    cand = (d.get('candidates') or [{}])[0]
    text = ''.join(p.get('text', '') for p in cand.get('content', {}).get('parts', []))
    gm = cand.get('groundingMetadata') or {}
    urls = [(ch.get('web') or {}).get('title', '').lower().replace('www.', '')
            for ch in (gm.get('groundingChunks') or [])]
    return {'text': text, 'urls': [u for u in urls if u]}


def ask_perplexity(q, model, loc, search=True):
    body = {'model': model, 'max_tokens': 900,
            'messages': [{'role': 'system', 'content': SYS_SEARCH if search else SYS_MEMORY},
                         {'role': 'user', 'content': q}]}
    if search and loc:
        body['web_search_options'] = {'user_location': {'country': loc['country'],
                                                        'region': loc['region'],
                                                        'city': loc['city']}}
    d, err = post('https://api.perplexity.ai/chat/completions', body,
                  {'Authorization': 'Bearer ' + os.environ.get('PERPLEXITY_API_KEY', '')})
    if not d:
        return {'error': err}
    text = d['choices'][0]['message']['content']
    urls = d.get('citations') or [r.get('url') for r in d.get('search_results', []) if r.get('url')]
    return {'text': text, 'urls': urls or []}


ASK = {'openai': ask_openai, 'gemini': ask_gemini, 'perplexity': ask_perplexity}


# ---------- расчёт ----------

def is_business(dom, cfg):
    return not any(p in dom for p in cfg['non_business_patterns'])


def run_panel(cfg, engines, runs, questions, loc):
    out = {}
    brand_re = re.compile('|'.join(re.escape(a) for a in cfg['brand_aliases']), re.I)
    doms = [d.lower() for d in cfg['domains']]

    def one(prov, q):
        e = {'query': q, 'runs': runs, 'mention_runs': 0, 'citation_runs': 0,
             'cited': [], 'errors': []}
        for _ in range(runs):
            r = ASK[prov](q, cfg['engines'][prov], loc, search=True)
            if 'error' in r:
                e['errors'].append(r['error']); continue
            got = [u if prov == 'gemini' else host(u) for u in r['urls']]
            e['cited'].extend(got)
            if brand_re.search(r['text']):
                e['mention_runs'] += 1
            if any(any(d in g for d in doms) for g in got) or any(d in r['text'].lower() for d in doms):
                e['citation_runs'] += 1
        print(f"  [{prov}] згадок {e['mention_runs']}/{runs} · цитат {e['citation_runs']}/{runs}"
              f" · {q[:60]}", file=sys.stderr)
        return e

    for prov in engines:
        print(f'--- панель: {prov} ---', file=sys.stderr)
        workers = 1 if prov == 'perplexity' else 3
        with ThreadPoolExecutor(max_workers=workers) as ex:
            entries = list(ex.map(lambda q: one(prov, q), questions))
        ok = sum(runs - len(e['errors']) for e in entries)
        counter = Counter(d for e in entries for d in e['cited'])
        biz = Counter({d: n for d, n in counter.items() if is_business(d, cfg)})
        ours = sum(n for d, n in counter.items() if any(x in d for x in cfg['domains']))
        out[prov] = {
            'model': cfg['engines'][prov],
            'answers_ok': ok,
            'answers_planned': runs * len(questions),
            'mention_rate': round(sum(e['mention_runs'] for e in entries) / ok, 4) if ok else None,
            'citation_rate': round(sum(e['citation_runs'] for e in entries) / ok, 4) if ok else None,
            'questions_won': sum(1 for e in entries if e['mention_runs'] > 0),
            'questions_total': len(questions),
            'sov': round(ours / sum(biz.values()), 4) if sum(biz.values()) else 0.0,
            'our_citations': ours,
            'business_citations': sum(biz.values()),
            'top_business': biz.most_common(15),
            'errors': [e for en in entries for e in en['errors']][:5],
            'entries': [{'q': e['query'], 'm': e['mention_runs'], 'c': e['citation_runs'],
                         'biz_share': round(sum(1 for d in e['cited'] if is_business(d, cfg))
                                            / len(e['cited']), 2) if e['cited'] else None}
                        for e in entries],
        }
    return out


# Отказы: модель повторяет название бренда из вопроса ("не знаю, что такое БРЕНД"),
# и это нельзя считать узнаванием. Список дополняется в config.json -> memory_refusals.
DEFAULT_REFUSALS = [
    r'не знаю', r'не маю (?:інформац|даних)', r'не володію інформац', r'невідом',
    r'не могу найти', r'не удалось найти', r'нет (?:информации|данных)', r'не располагаю',
    r"i (?:do not|don't) (?:know|have)", r'no (?:information|data|record)',
    r"(?:couldn't|could not|unable to) find", r'not (?:aware|familiar)',
    r'nie (?:wiem|znam|mam informacji)',
]


def run_memory(cfg, engines, prompts):
    brand_re = re.compile('|'.join(re.escape(a) for a in cfg['brand_aliases']), re.I)
    refusal_re = re.compile('|'.join(cfg.get('memory_refusals') or DEFAULT_REFUSALS), re.I)
    res = {}
    for prov in engines:
        hits, ok, refused, errs = 0, 0, 0, []
        for p in prompts:
            r = ASK[prov](p, cfg['engines'][prov], None, search=False)
            if 'error' in r:
                errs.append(r['error']); continue
            ok += 1
            if refusal_re.search(r['text']):
                refused += 1          # прямой отказ: узнаванием не считаем
            elif brand_re.search(r['text']):
                hits += 1
        res[prov] = {'hits': hits, 'asked': ok, 'refused': refused,
                     'rate': round(hits / ok, 4) if ok else None,
                     'errors': errs[:3]}
        print(f'  [memory/{prov}] {hits}/{ok}', file=sys.stderr)
    return res


def run_tech(domains):
    res = {}
    for d in domains:
        try:
            p = subprocess.run([GEO_BIN, 'audit', '--url', f'https://{d}', '--format', 'json', '--save-history'],
                               capture_output=True, text=True, timeout=240)
            j = json.loads(p.stdout[p.stdout.index('{'):p.stdout.rindex('}') + 1])
            res[d] = {'score': j.get('score'), 'band': j.get('band'),
                      'has_schema': bool(j.get('schema', {}).get('any_schema_found')),
                      'has_llms': bool(j.get('llms', {}).get('found')),
                      'has_sameas': bool(j.get('schema', {}).get('has_sameas')),
                      'trust': j.get('trust_stack', {}).get('composite_score'),
                      'citability': j.get('citability', {}).get('total_score'),
                      'bots_blocked': j.get('cdn_check', {}).get('any_blocked'),
                      'alt_coverage': j.get('multimodal', {}).get('alt_coverage'),
                      'intent_score': j.get('intent_mapping', {}).get('score')}
        except Exception as e:
            res[d] = {'error': str(e)[:160]}
            print(f'  [tech/{d}] НЕ ИЗМЕРЕНО: {res[d]["error"]}', file=sys.stderr)
            continue
        print(f"  [tech/{d}] {res[d].get('score')}", file=sys.stderr)
    return res


def mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def build_index(cfg, panel, memory, tech, prev):
    w = cfg['weights']
    presence = mean([p['mention_rate'] for p in panel.values()])
    citation = mean([p['citation_rate'] for p in panel.values()])
    sov = mean([p['sov'] for p in panel.values()])
    mem = mean([m['rate'] for m in memory.values()]) if memory else None
    mem_carried = False
    if mem is None:
        mem = (prev or {}).get('components', {}).get('memory', {}).get('value_raw', 0.0)
        mem_carried = True
    techv = mean([t.get('score') for t in tech.values()])
    tech_measured = techv is not None
    if not tech_measured:
        # geo_audit не отработал ни по одному домену. Ноль поставить нельзя: это не
        # «сайт плохой», а «не померили». Переносим прошлое значение и помечаем.
        techv = (prev or {}).get('components', {}).get('tech', {}).get('score', 0.0)

    sov_scaled = min((sov or 0) / cfg['sov_target'], 1.0)
    comp = {
        'presence': {'value_raw': presence, 'score': round((presence or 0) * 100, 1), 'weight': w['presence']},
        'citation': {'value_raw': citation, 'score': round((citation or 0) * 100, 1), 'weight': w['citation']},
        'sov': {'value_raw': sov, 'score': round(sov_scaled * 100, 1), 'weight': w['sov']},
        'memory': {'value_raw': mem, 'score': round((mem or 0) * 100, 1), 'weight': w['memory'],
                   'carried_forward': mem_carried},
        'tech': {'value_raw': (techv or 0) / 100, 'score': round(techv or 0, 1), 'weight': w['tech'],
                 'measured': tech_measured, 'carried_forward': not tech_measured},
    }
    avi = sum(c['score'] * c['weight'] for c in comp.values()) / 100
    return comp, round(avi, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--label', required=True, help='M0 / M1 / M2 / M3')
    ap.add_argument('--date', default=time.strftime('%Y-%m-%d'))
    ap.add_argument('--engines', default='perplexity,openai,gemini')
    ap.add_argument('--runs', type=int, default=None)
    ap.add_argument('--skip-memory', action='store_true')
    ap.add_argument('--skip-tech', action='store_true')
    ap.add_argument('--note', default='')
    a = ap.parse_args()

    load_env()
    cfg = json.load(open(os.path.join(ROOT, 'tools/config.json'), encoding='utf-8'))

    # Язык вопросов берём из конфига: панель задаётся на языке аудитории.
    global SYS_SEARCH, SYS_MEMORY
    lang = cfg.get('language', 'the language of the question')
    SYS_SEARCH = SYS_SEARCH_TPL.format(lang=lang)
    SYS_MEMORY = SYS_MEMORY_TPL.format(lang=lang)

    # CLI geo-optimizer обязателен для блока «техника». Без него считать нечем.
    if not os.path.exists(GEO_BIN):
        print(f'ВНИМАНИЕ: CLI geo-optimizer не найден ({GEO_BIN}).\n'
              f'  Блок «техника» (15 из 100 весов индекса) посчитан не будет.\n'
              f'  Установка: python3 -m venv ~/geo-optimizer-skill/.venv && '
              f'~/geo-optimizer-skill/.venv/bin/pip install geo-optimizer-skill\n'
              f'  Или укажи свой путь: export GEO_BIN=/путь/до/geo', file=sys.stderr)
    questions = json.load(open(os.path.join(ROOT, 'tools/panel.json'), encoding='utf-8'))
    runs = a.runs or cfg['runs']
    engines = [e for e in a.engines.split(',') if e in ASK]

    panel = run_panel(cfg, engines, runs, questions, cfg['location'])
    panel = {k: v for k, v in panel.items() if v['answers_ok']}
    skipped = [e for e in engines if e not in panel]

    memory = {}
    if not a.skip_memory:
        print('--- память моделей (без веб-поиска) ---', file=sys.stderr)
        memory = run_memory(cfg, list(panel) or engines, cfg['memory_prompts'])
        memory = {k: v for k, v in memory.items() if v['asked']}

    print('--- технический скор ---', file=sys.stderr)
    tech = {} if a.skip_tech else run_tech(cfg['domains'])

    # данные Semrush добирает агент и кладёт файлом: ключ лежит в коннекторе,
    # а не в окружении, поэтому скрипт туда не ходит. См. tools/semrush_pull.md
    semrush = {}
    sem_path = os.path.join(ROOT, f'data/semrush_{a.label}.json')
    if os.path.exists(sem_path):
        try:
            semrush = json.load(open(sem_path, encoding='utf-8'))
            print(f'  [semrush] подхвачен {os.path.basename(sem_path)}', file=sys.stderr)
        except Exception as e:
            print(f'  [semrush] не прочитался: {e}', file=sys.stderr)
    else:
        print('  [semrush] файла нет, блок органики будет пустым', file=sys.stderr)

    hist_path = os.path.join(ROOT, 'data/history.json')
    os.makedirs(os.path.dirname(hist_path), exist_ok=True)
    hist = json.load(open(hist_path, encoding='utf-8')) if os.path.exists(hist_path) else []
    prev = hist[-1] if hist else None
    comp, avi = build_index(cfg, panel, memory, tech, prev)

    snap = {'label': a.label, 'date': a.date, 'note': a.note, 'runs_per_question': runs,
            'questions': len(questions), 'engines_measured': list(panel),
            'engines_skipped': skipped, 'avi': avi, 'components': comp,
            'panel': panel, 'memory': memory, 'tech': tech, 'semrush': semrush}

    hist = [h for h in hist if h['label'] != a.label] + [snap]
    hist.sort(key=lambda h: h['date'])
    json.dump(hist, open(hist_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(snap, open(os.path.join(ROOT, f'data/snapshot_{a.label}_{a.date}.json'), 'w',
                         encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'\nAVI {a.label} = {avi}/100', file=sys.stderr)
    for k, c in comp.items():
        print(f'  {k:9s} {c["score"]:6.1f} x{c["weight"]}', file=sys.stderr)
    if skipped:
        print(f'  не измерено: {", ".join(skipped)}', file=sys.stderr)
    print(f'история: {hist_path} ({len(hist)} точек)', file=sys.stderr)


if __name__ == '__main__':
    main()
