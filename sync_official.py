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

# Confirmed exceptions from the existing app; no undocumented endpoints.
SHORT_TITLES=re.compile(r'내일이 무서운거야|내 짝사랑|나에게 너는 뭐야|치지직 싱드컵|온[!！]? 데이루',re.I)
COVER=re.compile(r'cover|커버|歌ってみた',re.I)
NAME=re.compile(r'한량\s*1234|HANRYANG(?:1234)?',re.I)
ROLE=re.compile(r'vocal(?:s|ist)?|보컬|가창|노래|歌唱|歌い手',re.I)
OTHER=re.compile(r'mix|master|illustration|artwork|movie|video|design|기획|믹싱|마스터링|일러스트|영상|편집',re.I)
def short(v):
    title=v['title']; desc=v['description']
    if SHORT_TITLES.search(title) or re.search(r'#shorts\b|#쇼츠|\bshorts\b|쇼츠',title,re.I): return True
    m=re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',v['duration'])
    seconds=sum(int(x or 0)*k for x,k in zip(m.groups(),(3600,60,1))) if m else None
    if seconds is None or seconds>180: return False
    if re.search(r'#shorts\b|#쇼츠',desc,re.I): return True
    # Short non-cover clips are candidates, not verified Shorts.
    return not COVER.search(title) and 0<seconds<=60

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
            for row in rows: row['category']='shorts' if short(row) else ('solo' if COVER.search(row['title']) else 'other')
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
