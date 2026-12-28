import json,urllib.request,urllib.parse,time,sys
# ЗАПОЛНИ ПОД СВОЮ НИШУ. Это только пример формата: по 15-20 фраз на язык,
# так, как их пишет клиент в поиске, а не ключевиками.
seeds = {
 'uk': ["послуга у місті", "скільки коштує послуга", "хто робить послугу"],
 'ru': ["услуга в городе", "сколько стоит услуга", "кто делает услугу"],
 'pl': ["usluga miasto", "ile kosztuje usluga"],
 'en': ["service in city", "how much does service cost"],
}
regions={'uk':'ua','ru':'pl','pl':'pl','en':'pl'}
out={}
for lang,ss in seeds.items():
    for s in ss:
        for suffix in ['',' як',' де',' скільки',' чи'] if lang=='uk' else ([''," как"," где"," сколько"," можно ли"] if lang=='ru' else ['']):
            q=s+suffix
            url='https://suggestqueries.google.com/complete/search?client=firefox&hl='+lang+'&gl='+regions[lang]+'&q='+urllib.parse.quote(q)
            try:
                data=json.load(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=15))
                sug=[x for x in data[1] if x.strip()!=q.strip()]
            except Exception as e:
                sug=[]; print('ERR',q,e,file=sys.stderr)
            out.setdefault(lang,{}).setdefault(s,[])
            out[lang][s]+= [x for x in sug if x not in out[lang][s]]
            time.sleep(0.25)
json.dump(out,open('autocomplete.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
tot=sum(len(v) for l in out.values() for v in l.values()); print('total suggestions',tot)
for lang,d in out.items():
    print('\n===',lang)
    for s,v in d.items(): print(f'{s}: {len(v)} → {v[:12]}')
