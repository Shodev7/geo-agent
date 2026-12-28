#!/usr/bin/env python3
"""Замер цитирования бренда в ChatGPT (web_search), Gemini (google_search grounding) и Perplexity (sonar).

  python3 citations.py --brand "Brand" --domain example.com \
      --questions questions.json --runs 1 --city Warsaw --region Mazowieckie \
      --out ../data/citations_YYYYMMDD.json

Ключи читаются из ~/geo-optimizer-skill/.env.local
(OPENAI_API_KEY, GEMINI_API_KEY, PERPLEXITY_API_KEY).
Другой путь - через переменную окружения GEO_ENV_FILE.

SYS ниже - системный промпт: менять под язык и нишу рынка.
"""
import argparse, json, os, re, sys, time, urllib.request, urllib.error
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor

ENV = os.environ.get('GEO_ENV_FILE', os.path.expanduser('~/geo-optimizer-skill/.env.local'))
SYS = 'Отвечай на языке вопроса. Называй конкретные компании и сервисы с ссылками, если уместно. Приводи источники.'

def load_env():
    for line in open(ENV, encoding='utf-8'):
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', **headers})
    try:
        return json.load(urllib.request.urlopen(req, timeout=timeout)), None
    except urllib.error.HTTPError as e:
        return None, f'HTTP {e.code}: {e.read().decode()[:300]}'
    except Exception as e:
        return None, str(e)

def domain(u):
    h = urlparse(u).netloc.lower().replace('www.', '')
    return h or u

def ask_openai(q, model, loc):
    key = os.environ['OPENAI_API_KEY']
    tool = {'type': 'web_search'}
    if loc: tool['user_location'] = {'type': 'approximate', **loc}
    body = {'model': model, 'tools': [tool], 'input': q, 'instructions': SYS}
    data, err = post('https://api.openai.com/v1/responses', body, {'Authorization': 'Bearer ' + key})
    if not data: return {'error': err}
    text, urls = '', []
    for item in data.get('output', []):
        if item.get('type') == 'message':
            for c in item.get('content', []):
                text += c.get('text', '')
                for a in c.get('annotations', []):
                    if a.get('type') == 'url_citation' and a.get('url'): urls.append(a['url'])
    return {'text': text, 'urls': urls}

def ask_gemini(q, model, loc):
    key = os.environ['GEMINI_API_KEY']
    body = {'contents': [{'parts': [{'text': q}]}], 'tools': [{'google_search': {}}],
            'systemInstruction': {'parts': [{'text': SYS + (f" The user is located in {loc['city']}, {loc['region']}, Poland." if loc else '')}]}}
    data, err = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}', body, {})
    if not data: return {'error': err}
    cand = (data.get('candidates') or [{}])[0]
    text = ''.join(p.get('text', '') for p in cand.get('content', {}).get('parts', []))
    gm = cand.get('groundingMetadata', {}) or {}
    urls = [(ch.get('web') or {}).get('title', '').lower().replace('www.', '') for ch in gm.get('groundingChunks', []) or []]
    return {'text': text, 'urls': urls}

def ask_perplexity(q, model, loc):
    key = os.environ['PERPLEXITY_API_KEY']
    body = {'model': model, 'messages': [{'role': 'system', 'content': SYS}, {'role': 'user', 'content': q}], 'max_tokens': 900}
    if loc: body['web_search_options'] = {'user_location': {'country': 'PL', 'region': loc['region'], 'city': loc['city']}}
    data, err = post('https://api.perplexity.ai/chat/completions', body, {'Authorization': 'Bearer ' + key})
    if not data: return {'error': err}
    text = data['choices'][0]['message']['content']
    urls = data.get('citations') or [r.get('url') for r in data.get('search_results', []) if r.get('url')]
    return {'text': text, 'urls': urls}

ASK = {'openai': ask_openai, 'gemini': ask_gemini, 'perplexity': ask_perplexity}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--brand', required=True); ap.add_argument('--domain', required=True)
    ap.add_argument('--questions', required=True); ap.add_argument('--runs', type=int, default=1)
    ap.add_argument('--openai-model', default='gpt-4.1'); ap.add_argument('--gemini-model', default='gemini-3.6-flash')
    ap.add_argument('--pplx-model', default='sonar')
    ap.add_argument('--providers', default='openai,gemini,perplexity')
    ap.add_argument('--city', default='Warsaw'); ap.add_argument('--region', default='Mazowieckie')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    load_env()
    loc = {'country': 'PL', 'region': a.region, 'city': a.city}
    questions = json.load(open(a.questions))
    brand_re = re.compile(re.escape(a.brand), re.I); dom = a.domain.lower()
    models = {'openai': a.openai_model, 'gemini': a.gemini_model, 'perplexity': a.pplx_model}
    result = {'brand': a.brand, 'domain': a.domain, 'runs_per_query': a.runs, 'date': time.strftime('%Y-%m-%d'), 'location': loc, 'providers': {}}

    def one(prov, q):
        e = {'query': q, 'runs': a.runs, 'mention_runs': 0, 'citation_runs': 0, 'cited_domains': [], 'errors': [], 'answers': []}
        for _ in range(a.runs):
            res = ASK[prov](q, models[prov], loc)
            if 'error' in res: e['errors'].append(res['error']); continue
            doms = [u if prov == 'gemini' else domain(u) for u in res['urls']]
            e['cited_domains'].extend(doms); e['answers'].append(res['text'][:1500])
            if brand_re.search(res['text']): e['mention_runs'] += 1
            if any(dom in d for d in doms) or dom in res['text'].lower(): e['citation_runs'] += 1
        print(f'[{prov}] {e["mention_runs"]}/{a.runs} згадок, {e["citation_runs"]}/{a.runs} цитат · {q[:70]}', file=sys.stderr)
        return e

    for prov in a.providers.split(','):
        with ThreadPoolExecutor(max_workers=3 if prov != 'perplexity' else 1) as ex:
            entries = list(ex.map(lambda q: one(prov, q), questions))
        n = sum(a.runs - len(e['errors']) for e in entries)
        result['providers'][prov] = {'model': models[prov], 'total_answers': n,
            'brand_mention_rate': round(sum(e['mention_runs'] for e in entries) / n, 3) if n else None,
            'domain_citation_rate': round(sum(e['citation_runs'] for e in entries) / n, 3) if n else None, 'entries': entries}
    json.dump(result, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('written', a.out, file=sys.stderr)

if __name__ == '__main__':
    main()
