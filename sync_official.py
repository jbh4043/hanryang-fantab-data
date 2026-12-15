import os, json, urllib.request, urllib.parse, datetime, pathlib, re
KEY=os.environ.get('YOUTUBE_API_KEY')
CHANNELS={'solo':'UCuoCL5doTWwXRBIQ2XrR8Zw','group':'UCx5t05D85_ojHUwY02HFaTA','archive':'UC7KNjesZGSEHA2sp5v8xeFg'}
EXTRA={'dyFcMFIv47I','bc616Z2ltbk'}
def api(method, **params):
    url='https://www.googleapis.com/youtube/v3/'+method+'?'+urllib.parse.urlencode({**params,'key':KEY})
    try:
        with urllib.request.urlopen(url, timeout=45) as r: return json.load(r)
    except Exception: raise RuntimeError(method+' request failed') from None
def channel_ids(cid):
    ch=api('channels',part='contentDetails',id=cid)['items']
    if len(ch)!=1: raise RuntimeError('Channel not found')
    upload=ch[0]['contentDetails']['relatedPlaylists']['uploads']; ids=[]; token=None; seen=set()
    while True:
        page=api('playlistItems',part='contentDetails',playlistId=upload,maxResults=50,**({'pageToken':token} if token else {}))
        ids.extend(x['contentDetails']['videoId'] for x in page['items']); token=page.get('nextPageToken')
        if not token: break
        if token in seen: raise RuntimeError('Repeated token')
        seen.add(token)
    return list(dict.fromkeys(ids))
def videos(ids):
    for i in range(0,len(ids),50):
        for v in api('videos',part='snippet,status,contentDetails',id=','.join(ids[i:i+50]))['items']:
            s=v['snippet']; st=v['status']
            if st.get('privacyStatus')!='public' or not st.get('embeddable') or st.get('uploadStatus')!='processed' or s.get('liveBroadcastContent') in ('live','upcoming'): continue
            yield {'id':v['id'],'title':s['title'],'published':s['publishedAt'],'description':s.get('description',''),'channelId':s['channelId'],'duration':v.get('contentDetails',{}).get('duration','')}
SHORT_TITLES=re.compile(r'\ub0b4\uc77c\uc774 \ubb34\uc11c\uc6b4\uac70\uc57c|\ub0b4 \uc9dd\uc0ac\ub791|\ub098\uc5d0\uac8c \ub108\ub294 \ubb50\uc57c|\uce58\uc9c0\uc9c1 \uc2f1\ub4dc\ucef5|\uc628[!\uff01]? \ub370\uc774\ub8e8',re.I)
COVER=re.compile(r'cover|\ucee4\ubc84|\u6b4c\u3063\u3066\u307f\u305f',re.I)
NAME=re.compile(r'\ud55c\ub7c9\s*1234|HANRYANG(?:1234)?',re.I)
ROLE=re.compile(r'vocal(?:s|ist)?|\ubcf4\uceec|\uac00\ucc3d|\ub178\ub798|\u6b4c\u5531|\u6b4c\u3044\u624b',re.I)
OTHER=re.compile(r'mix|master|illustration|artwork|movie|video|design|\uae30\ud68d|\ubbf9\uc2f1|\ub9c8\uc2a4\ud130\ub9c1|\uc77c\ub7ec\uc2a4\ud2b8|\uc601\uc0c1|\ud3b8\uc9d1',re.I)
SHORT_IDS={'Z8T5DimA5lk'}
def duration_seconds(v):
    m=re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',v['duration'])
    return sum(int(x or 0)*k for x,k in zip(m.groups(),(3600,60,1))) if m else None
def short(v):
    title=v['title']; desc=v['description']
    if v['id'] in SHORT_IDS or SHORT_TITLES.search(title) or re.search(r'#shorts\b|#\uc1fc\uce20|\bshorts\b|\uc1fc\uce20',title,re.I): return True
    seconds=duration_seconds(v)
    if seconds is None or seconds>180: return False
    if re.search(r'#shorts\b|#\uc1fc\uce20',desc,re.I): return True
    return not COVER.search(title) and 0<seconds<=60
def solo_category(v):
    if short(v): return 'shorts'
    seconds=duration_seconds(v)
    if seconds is None or seconds<=0: return 'solo' if COVER.search(v['title']) else 'other'
    return 'shorts' if seconds<120 else 'solo'
def group_vocal(v):
    if v['id'] in EXTRA: return True
    return COVER.search(v['title']) and any(NAME.search(line) and ROLE.search(line) and not OTHER.search(line) for line in v['description'].splitlines())
def main():
    if not KEY: raise RuntimeError('YOUTUBE_API_KEY missing')
    now=datetime.datetime.now(datetime.timezone.utc).isoformat(); outputs={}
    for name,cid in CHANNELS.items():
        ids=channel_ids(cid)
        if name=='group': ids=list(dict.fromkeys(ids+sorted(EXTRA)))
        rows=[v for v in videos(ids) if v['channelId']==cid or (name=='group' and v['id'] in EXTRA)]
        if not rows: raise RuntimeError('Empty '+name+' catalog')
        if name=='solo':
            for row in rows: row['category']=solo_category(row)
        if name=='group':
            rows=[v for v in rows if group_vocal(v) and (v['id'] in EXTRA or not short(v))]
            if not rows: raise RuntimeError('Empty group catalog after filtering')
            for row in rows: row['category']='group'
        if name=='archive':
            for row in rows: row['category']='archive'
        outputs[name]={'schema':1,'updatedAt':now,'source':name,'items':sorted(rows,key=lambda v:v['published'],reverse=True)}
    for name,data in outputs.items():
        p=pathlib.Path('youtube-'+name+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8'); tmp.replace(p)
if __name__=='__main__': main()
