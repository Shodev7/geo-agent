#!/usr/bin/env python3
"""Собирает deploy/index.html из data/history.json. Запускать после каждого snapshot.py."""
import json, os, html, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = lambda s: html.escape(str(s))
ORDER = ['M0', 'M1', 'M2', 'M3']
NAMES = {'presence': 'Присутствие в ответах', 'citation': 'Цитирование домена',
         'sov': 'Доля голоса среди бизнесов', 'memory': 'Память моделей', 'tech': 'Технический скор'}
EXPL = {'presence': 'доля ответов, где звучит бренд',
        'citation': 'доля ответов со ссылкой на наш домен',
        'sov': 'наши цитаты среди всех коммерческих источников',
        'memory': 'узнаёт ли модель бренд без веб-поиска',
        'tech': 'готовность сайтов к цитированию, geo_audit 0-100'}
ENG = {'perplexity': 'Perplexity', 'openai': 'ChatGPT Search', 'gemini': 'Gemini / AI Overviews'}


def fmt(v, suf='', dash='-'):
    return dash if v is None else f'{v}{suf}'


def delta(cur, prev, suf=''):
    if prev is None or cur is None:
        return ''
    d = round(cur - prev, 1)
    if abs(d) < 0.05:
        return '<span class="d flat">0</span>'
    cls = 'up' if d > 0 else 'down'
    return f'<span class="d {cls}">{"+" if d > 0 else ""}{d}{suf}</span>'


def trend_svg(hist, targets):
    W, Hh, pad = 860, 260, 38
    labels = ORDER
    xs = {l: pad + i * (W - 2 * pad) / (len(labels) - 1) for i, l in enumerate(labels)}
    ymax = max([targets[l]['avi'] for l in labels] + [h['avi'] for h in hist] + [50])
    ymax = (int(ymax / 10) + 2) * 10
    y = lambda v: Hh - pad - (v / ymax) * (Hh - 2 * pad)
    g = [f'<svg viewBox="0 0 {W} {Hh}" class="chart" role="img" aria-label="Динамика индекса AI-видимости">']
    for i in range(0, ymax + 1, 10):
        g.append(f'<line x1="{pad}" x2="{W-pad}" y1="{y(i):.1f}" y2="{y(i):.1f}" class="grid"/>')
        g.append(f'<text x="{pad-8}" y="{y(i)+4:.1f}" class="ax ar">{i}</text>')
    tp = ' '.join(f'{xs[l]:.1f},{y(targets[l]["avi"]):.1f}' for l in labels)
    g.append(f'<polyline points="{tp}" class="tline"/>')
    for l in labels:
        g.append(f'<circle cx="{xs[l]:.1f}" cy="{y(targets[l]["avi"]):.1f}" r="4" class="tdot"/>')
        g.append(f'<text x="{xs[l]:.1f}" y="{y(targets[l]["avi"])-12:.1f}" class="tlab">'
                 f'{targets[l]["avi"]}</text>')
    done = [h for h in hist if h['label'] in labels]
    if done:
        fp = ' '.join(f'{xs[h["label"]]:.1f},{y(h["avi"]):.1f}' for h in done)
        g.append(f'<polyline points="{fp}" class="fline"/>')
        for h in done:
            g.append(f'<circle cx="{xs[h["label"]]:.1f}" cy="{y(h["avi"]):.1f}" r="6" class="fdot"/>')
            g.append(f'<text x="{xs[h["label"]]:.1f}" y="{y(h["avi"])+26:.1f}" class="flab">'
                     f'{h["avi"]}</text>')
    for l in labels:
        g.append(f'<text x="{xs[l]:.1f}" y="{Hh-10}" class="ax am">{l}</text>')
    g.append('</svg>')
    return '\n'.join(g)


def build():
    cfg = json.load(open(f'{ROOT}/tools/config.json', encoding='utf-8'))
    hist = json.load(open(f'{ROOT}/data/history.json', encoding='utf-8'))
    targets = cfg['targets']
    EXPL['sov'] += f", {cfg['sov_target'] * 100:g}% = 100 баллов"
    cur = hist[-1]
    prev = hist[-2] if len(hist) > 1 else None
    tgt = targets.get(cur['label'], {})
    nxt = None
    for l in ORDER:
        if l not in [h['label'] for h in hist]:
            nxt = targets[l]; nxt_label = l; break

    p = []
    p.append(f'''<div class="wrap">
<header>
 <div><div class="eyebrow">AI Visibility · панель роста</div>
 <h1>{H(cfg['brand'])} · видимость в нейросетях</h1>
 <div class="sub">{H(" + ".join(cfg["domains"]))} · {H(cfg.get("niche",""))}</div></div>
 <div class="meta"><div><b>Замер</b> {H(cur['label'])} · {H(cur['date'])}</div>
 <div><b>Панель</b> {cur['questions']} вопросов x {cur['runs_per_question']} прогона</div>
 <div><b>Движки</b> {H(', '.join(ENG.get(e, e) for e in cur['engines_measured']))}</div></div>
</header>''')

    avi_prev = prev['avi'] if prev else None
    p.append(f'''<section class="hero">
 <div class="big"><div class="num">{cur['avi']}<span>/100</span></div>
  <div class="cap">Индекс AI-видимости {delta(cur['avi'], avi_prev)}</div></div>
 <div class="herotxt">
  <p>Один показатель, который считается каждый месяц одним и тем же способом: та же панель
  из {cur['questions']} вопросов, те же движки, та же формула. Поэтому его можно сравнивать месяц к месяцу -
  и видеть, двигается работа или нет.</p>
  <p class="goal">План на {H(cur['label'])}: <b>{tgt.get('avi', '-')}</b> ·
  факт <b>{cur['avi']}</b>{' · следующая цель ' + str(nxt['avi']) + ' к ' + nxt['date'] if nxt else ''}</p>
 </div>
</section>''')

    p.append('<section><h2>Динамика: план против факта</h2>')
    p.append(trend_svg(hist, targets))
    p.append('<div class="legend"><span class="lg f"></span>факт <span class="lg t"></span>план</div>')
    p.append('<div class="mrow">')
    for l in ORDER:
        t = targets[l]
        f = next((h for h in hist if h['label'] == l), None)
        st = 'done' if f else 'wait'
        val = f'{f["avi"]}' if f else '-'
        p.append(f'''<div class="mcard {st}"><div class="ml">{l}</div>
         <div class="mn">{val}<small>/{t["avi"]}</small></div>
         <div class="mt">{H(t["label"])}</div><div class="md">{H(t["date"])}</div></div>''')
    p.append('</div></section>')

    p.append('<section><h2>Из чего складывается индекс</h2>'
             '<p class="note">Пять блоков. Первые три двигает контент и ссылки, четвёртый - '
             'упоминания на стороне, пятый - код сайта. Вес показывает, сколько баллов из 100 '
             'даёт блок на максимуме.</p><div class="comps">')
    for k in ['presence', 'citation', 'sov', 'memory', 'tech']:
        c = cur['components'][k]
        pv = prev['components'][k]['score'] if prev else None
        tv = tgt.get(k)
        carried = ' <span class="tag">перенесено</span>' if c.get('carried_forward') else ''
        p.append(f'''<div class="comp">
  <div class="ch"><span class="cn">{NAMES[k]}</span><span class="cw">вес {c['weight']}</span></div>
  <div class="cv">{c['score']}<small>/100</small> {delta(c['score'], pv)}{carried}</div>
  <div class="track"><div class="fill" style="width:{min(c['score'],100)}%"></div>
   {f'<div class="tmark" style="left:{min(tv,100)}%"></div>' if tv is not None else ''}</div>
  <div class="cx">{EXPL[k]}{f' · план {tv}' if tv is not None else ''}</div>
  <div class="cb">вклад в индекс: {round(c['score']*c['weight']/100, 1)} из {c['weight']}</div>
 </div>''')
    p.append('</div></section>')

    p.append('<section><h2>По движкам</h2><div class="tbl"><table><thead><tr>'
             '<th>Движок</th><th>Ответов</th><th>Бренд в ответе</th><th>Ссылка на домен</th>'
             '<th>Вопросов выиграно</th><th>Доля голоса</th></tr></thead><tbody>')
    for e in ['perplexity', 'openai', 'gemini']:
        d = cur['panel'].get(e)
        if not d:
            p.append(f'<tr class="off"><td>{ENG[e]}</td><td colspan="5">не измерялся в этом '
                     f'замере</td></tr>')
            continue
        p.append(f'''<tr><td><b>{ENG[e]}</b><div class="mm">{H(d['model'])}</div></td>
        <td>{d['answers_ok']}/{d['answers_planned']}</td>
        <td>{round((d['mention_rate'] or 0)*100, 1)}%</td>
        <td>{round((d['citation_rate'] or 0)*100, 1)}%</td>
        <td>{d['questions_won']} из {d['questions_total']}</td>
        <td>{round(d['sov']*100, 2)}% <div class="mm">{d['our_citations']} из {d['business_citations']}</div></td></tr>''')
    p.append('</tbody></table></div></section>')

    eng0 = cur['engines_measured'][0] if cur['engines_measured'] else None
    if eng0:
        d = cur['panel'][eng0]
        p.append(f'<section><h2>Вопросы панели · {ENG.get(eng0, eng0)}</h2>'
                 '<p class="note">Выиграли = бренд прозвучал хотя бы в одном прогоне. '
                 '«Доля бизнесов» показывает, насколько вопрос вообще отдаётся коммерческим '
                 'сайтам: чем выше, тем легче туда встать.</p>'
                 '<div class="tbl"><table><thead><tr><th>#</th><th>Вопрос</th><th>Бренд</th>'
                 '<th>Ссылка</th><th>Доля бизнесов</th></tr></thead><tbody>')
        for i, e in enumerate(d['entries'], 1):
            bs = e['biz_share']
            cls = 'good' if (bs or 0) >= 0.5 else ('warn' if (bs or 0) >= 0.3 else 'crit')
            won = 'pill good' if e['m'] else 'pill n'
            p.append(f'''<tr><td class="mm">{i}</td><td class="q">{H(e['q'])}</td>
            <td><span class="{won}">{e['m']}/{d['runs_per_question'] if 'runs_per_question' in d else cur['runs_per_question']}</span></td>
            <td><span class="pill {'good' if e['c'] else 'n'}">{e['c']}</span></td>
            <td><span class="pill {cls}">{int((bs or 0)*100)}%</span></td></tr>''')
        p.append('</tbody></table></div></section>')

        p.append('<section><h2>Кого AI советует вместо нас</h2>'
                 '<p class="note">Коммерческие домены из тех же ответов, по частоте. '
                 'Это и есть список, из которого нужно вытеснять.</p><div class="bars">')
        top = d['top_business'][:12]
        mx = max([n for _, n in top] + [1])
        for dom, n in top:
            mine = any(x in dom for x in cfg['domains'])
            p.append(f'''<div class="bar {'me' if mine else ''}"><span class="bl">{H(dom)}</span>
            <span class="track"><span class="fill" style="width:{n/mx*100:.0f}%"></span></span>
            <span class="bv">{n}</span></div>''')
        if not any(any(x in dom for x in cfg['domains']) for dom, _ in top):
            ours = d['our_citations']
            p.append(f'''<div class="bar me"><span class="bl">{H(" + ".join(cfg["domains"]))}</span>
            <span class="track"><span class="fill" style="width:{ours/mx*100:.0f}%"></span></span>
            <span class="bv">{ours}</span></div>
            <div class="bv" style="text-align:left;margin-top:6px">наше место в списке - ниже двенадцатого</div>''')
        p.append('</div></section>')

    if cur['tech']:
        p.append('<section><h2>Технический скор сайтов</h2><div class="tbl"><table><thead><tr>'
                 '<th>Домен</th><th>Скор</th><th>Schema</th><th>llms.txt</th><th>sameAs</th>'
                 '<th>Доверие</th><th>Alt-тексты</th><th>Интенты</th><th>Боты</th>'
                 '</tr></thead><tbody>')
        for dom, t in cur['tech'].items():
            if 'error' in t:
                p.append(f'<tr><td>{H(dom)}</td><td colspan="8">{H(t["error"])}</td></tr>'); continue
            yn = lambda b: '<span class="pill good">есть</span>' if b else '<span class="pill crit">нет</span>'
            p.append(f'''<tr><td><b>{H(dom)}</b></td>
            <td><b>{t['score']}</b>/100 <div class="mm">{H(t['band'])}</div></td>
            <td>{yn(t['has_schema'])}</td><td>{yn(t['has_llms'])}</td><td>{yn(t['has_sameas'])}</td>
            <td>{t['trust']}/25</td><td>{int((t['alt_coverage'] or 0)*100)}%</td>
            <td>{t['intent_score']}/100</td>
            <td>{'<span class="pill crit">блок</span>' if t['bots_blocked'] else '<span class="pill good">открыты</span>'}</td></tr>''')
        p.append('</tbody></table></div></section>')

    sem = cur.get('semrush') or {}
    if sem.get('domains'):
        p.append('<section><h2>Органика и выдача Google</h2>'
                 '<p class="note">Данные Semrush по польской базе. Панель из 15 вопросов меряет '
                 'глубину по продуктам, эти цифры - широту по всей выдаче. Колонка AI Overviews '
                 'показывает, по скольким запросам домен попадает в ответ Google с AI: '
                 'это единственная метрика присутствия в AI, которую видно без живых прогонов.</p>'
                 '<div class="tbl"><table><thead><tr><th>Домен</th><th class="r">Ключей в органике</th>'
                 '<th class="r">Трафик</th><th class="r">AI Overviews</th>'
                 '<th class="r">Люди также спрашивают</th><th class="r">Быстрый ответ</th>'
                 '</tr></thead><tbody>')
        for dom, v in sem['domains'].items():
            mine = any(x in dom for x in cfg['domains'])
            p.append(f'''<tr><td><b>{H(dom)}</b></td>
            <td class="r">{v.get('organic_keywords', '-')}</td>
            <td class="r">{v.get('organic_traffic', '-')}</td>
            <td class="r"><span class="pill {'good' if v.get('ai_overview_keywords') else 'crit'}">
              {v.get('ai_overview_keywords', 0)}</span></td>
            <td class="r">{v.get('people_also_ask_keywords', '-')}</td>
            <td class="r">{v.get('featured_snippet_keywords', '-')}</td></tr>''')
        p.append('</tbody></table></div>')
        if sem.get('note'):
            p.append(f'<p class="note" style="margin-top:10px">{H(sem["note"])}</p>')
        p.append(f'<p class="note">Снято {H(sem.get("pulled", "-"))}, база '
                 f'{H(sem.get("database", "-"))}. Как добирать - tools/semrush_pull.md</p>')
        p.append('</section>')

    plan = open(f'{ROOT}/tools/plan_block.html', encoding='utf-8').read() if os.path.exists(
        f'{ROOT}/tools/plan_block.html') else ''
    p.append(plan)

    skipped = cur.get('engines_skipped') or []
    p.append(f'''<section><h2>Метод и ограничения</h2>
<div class="two"><div>
<h3>Как считается</h3>
<ul>
<li>Панель из {cur['questions']} вопросов заморожена на все 3 месяца - иначе рост нельзя сравнивать.</li>
<li>Каждый вопрос задаётся {cur['runs_per_question']} раза: ответы нейросетей нестабильны, нужна средняя.</li>
<li>Гео запроса: {H(cfg['location']['city'])}, {H(cfg['location']['region'])}, {H(cfg['location']['country'])}. Язык - украинский, как у аудитории.</li>
<li>Бренд считается упомянутым при любом из вариантов: {H(', '.join(cfg['brand_aliases']))}.</li>
<li>Домен считается процитированным, если в источниках ответа есть {H(' или '.join(cfg['domains']))}.</li>
<li>Доля голоса считается только по коммерческим доменам: государственные сайты и медиа исключены, их не обыграть и не нужно.</li>
<li>Технический скор - geo_audit по главным страницам обоих доменов, среднее.</li>
<li>Индекс = 0.35 присутствие + 0.25 цитирование + 0.15 доля голоса + 0.10 память + 0.15 техника.</li>
</ul></div><div>
<h3>Что сейчас не измерено</h3>
<ul>
{''.join(f'<li><b>{ENG.get(e, e)}</b> - вне замера в этой точке.</li>' for e in skipped) or '<li>Все движки в замере.</li>'}
{'<li>Память моделей перенесена с прошлого замера, не переснята.</li>' if cur['components']['memory'].get('carried_forward') else ''}
<li>Трафик из нейросетей на сайт - нужен доступ к GA4 и Search Console, чтобы отделить переходы с chat.openai.com, perplexity.ai и Google AI.</li>
<li>Заявки из AI-источников - нужна пометка источника в CRM.</li>
</ul>
<h3>Почему это честный замер</h3>
<p class="note">{H(cur['note']) if cur['note'] else 'Все цифры получены живыми запросами к API движков в день замера. Ничего не оценивалось «на глаз».'}</p>
</div></div></section>''')

    p.append(f'<footer>{H(cfg["brand"])} · AI Visibility · замер {H(cur["label"])} от {H(cur["date"])} · '
             f'собрано {time.strftime("%d.%m.%Y")} · внутренний документ, noindex</footer></div>')

    body = '\n'.join(p).replace('–', '-').replace('—', '-')
    css = open(f'{ROOT}/tools/style.css', encoding='utf-8').read()
    doc = ('<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
           '<meta name="robots" content="noindex, nofollow">\n'
           f'<title>{H(cfg["brand"])} AI Visibility</title>\n'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
           'family=Barlow+Condensed:wght@600;700&family=Source+Sans+3:wght@400;600&'
           'family=IBM+Plex+Mono:wght@500&display=swap">\n<style>\n' + css +
           '\n</style>\n</head>\n<body>\n' + body + '\n</body>\n</html>\n')
    os.makedirs(f'{ROOT}/deploy', exist_ok=True)
    open(f'{ROOT}/deploy/index.html', 'w', encoding='utf-8').write(doc)
    open(f'{ROOT}/deploy/vercel.json', 'w').write('{"cleanUrls":true}')
    print(f'deploy/index.html собран · {len(doc)} байт · точек в истории: {len(hist)}')


if __name__ == '__main__':
    build()
