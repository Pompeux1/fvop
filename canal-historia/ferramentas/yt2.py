import sys,re,json,urllib.request,urllib.parse
def get(url):
    r=urllib.request.Request(url,headers={'Accept-Language':'en-US','User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(r,timeout=40).read().decode('utf8','ignore')
def initdata(h):
    m=re.search(r'var ytInitialData = (\{.*?\});</script>',h,re.S)
    return json.loads(m.group(1)) if m else {}
def texts(o,acc):
    if isinstance(o,dict):
        for k,v in o.items():
            if k in('content','text','simpleText') and isinstance(v,str): acc.append(v)
            else: texts(v,acc)
    elif isinstance(o,list):
        for x in o: texts(x,acc)
    return acc
def walk(o,out):
    if isinstance(o,dict):
        v=o.get('videoRenderer')
        if v:
            t=''.join(x['text'] for x in v.get('title',{}).get('runs',[]))
            ch=''.join(x['text'] for x in v.get('ownerText',{}).get('runs',[]))
            out.append((v.get('videoId'),t,ch,v.get('viewCountText',{}).get('simpleText',''),v.get('lengthText',{}).get('simpleText',''),v.get('publishedTimeText',{}).get('simpleText','')))
        lv=o.get('lockupViewModel')
        if lv:
            md=lv.get('metadata',{}); a=texts(md,[])
            out.append((lv.get('contentId'),' | '.join(a),'','','',''))
        for x in o.values(): walk(x,out)
    elif isinstance(o,list):
        for x in o: walk(x,out)
mode=sys.argv[1]
for q in sys.argv[2:]:
    if mode=='search':
        url='https://www.youtube.com/results?search_query='+urllib.parse.quote(q)+'&sp=CAMSAhAB'  # sort by views, videos
    else:
        url=f'https://www.youtube.com/{q}/videos'
    out=[];walk(initdata(get(url)),out)
    print('====',q)
    for o in out[:20]: print('  ',' || '.join(x for x in o if x))
