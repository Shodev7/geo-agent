import re,json,html,urllib.request,ssl,sys
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/128 Safari/537.36'
def get(u,t=25):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept-Language':'en,uk,ru,pl'}),timeout=t,context=ctx)
        return r.status,r.read().decode('utf-8','ignore'),r.geturl()
    except Exception as e: return 0,str(e)[:80],u
doms=sys.argv[1:]
res={}
for d in doms:
    st,s,fin=get('https://'+d+'/')
    r={'status':st,'final':fin}
    if st==200:
        r['title']=(re.findall(r'<title[^>]*>(.*?)</title>',s,re.S) or [''])[0].strip()[:120]
        r['desc']=(re.findall(r'<meta name="description" content="([^"]*)"',s) or [''])[0][:160]
        r['lang']=(re.findall(r'<html[^>]*lang="([^"]*)"',s) or [''])[0]
        r['hreflang']=sorted(set(re.findall(r'hreflang="([^"]+)"',s)))[:8]
        txt=re.sub(r'<script.*?</script>|<style.*?</style>','',s,flags=re.S); txt=html.unescape(re.sub('<[^>]+>',' ',txt)); txt=re.sub(r'\s+',' ',txt)
        r['words']=len(txt.split())
        r['ld_types']=sorted(set(re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"',s)))[:10]
        r['prices']=re.findall(r'(?:€|£|\$|zł|PLN|EUR|грн|UAH)\s?\d{2,5}|\d{2,5}\s?(?:€|£|zł|PLN|EUR|грн|UAH|USD)',txt)[:8]
        r['whatsapp']='wa.me' in s or 'whatsapp' in s.lower()
        r['telegram']='t.me' in s
        r['pixels']={'fb':'fbq(' in s,'gtm':bool(re.search(r'GTM-[A-Z0-9]+',s)),'aw':bool(re.search(r'AW-\d+',s)),'ga4':bool(re.search(r'G-[A-Z0-9]{6,}',s)),'hotjar':'hotjar' in s,'clarity':'clarity.ms' in s}
        r['platform']='wordpress' if 'wp-content' in s else ('tilda' if 'tilda' in s.lower() else ('webflow' if 'webflow' in s.lower() else ('wix' if 'wix.com' in s else ('shopify' if 'shopify' in s else 'other'))))
        r['reviews_widget']=any(k in s.lower() for k in ['trustpilot','google reviews','elfsight','reviews.io','aggregaterating'])
        r['blog_link']=bool(re.search(r'href="[^"]*/(blog|news|articles|baza-wiedzy|poradnik|guide|faq)[/"]',s,re.I))
        r['faq']='faq' in s.lower()
        r['online_booking']=any(k in s.lower() for k in ['calendly','book now','umów','zapisz','book online','booking'])
    for sm in ['/sitemap.xml','/sitemap_index.xml','/sitemap-index.xml']:
        st2,s2,_=get('https://'+d+sm,20)
        if st2==200 and '<loc>' in s2:
            locs=re.findall(r'<loc>([^<]+)</loc>',s2)
            if 'sitemapindex' in s2:
                tot=0
                for l in locs[:12]:
                    st3,s3,_=get(l,20); tot+=s3.count('<loc>') if st3==200 else 0
                r['urls']=tot; r['sitemaps']=len(locs)
            else: r['urls']=len(locs)
            break
    st4,s4,_=get('https://'+d+'/llms.txt',15); r['llms']=st4==200 and 'html' not in s4[:200].lower()
    st5,s5,_=get('https://'+d+'/robots.txt',15); r['robots_blocks_ai']=bool(re.search(r'(?i)user-agent:\s*(gptbot|claudebot|perplexitybot|ccbot)',s5)) if st5==200 else None
    res[d]=r; print(d,json.dumps(r,ensure_ascii=False)[:700],file=sys.stderr)
json.dump(res,open('scan.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
