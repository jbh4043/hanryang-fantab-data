import os, json, urllib.request, urllib.parse, datetime, pathlib, re
KEY=os.environ.get('YOUTUBE_API_KEY')
CHANNELS={'solo':'UCuoCL5doTWwXRBIQ2XrR8Zw','group':'UCx5t05D85_ojHUwY02HFaTA'}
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

def short(v):
    # Known titles and declared markers; Data API has no authoritative Shorts flag.
    return bool(re.search(r'내일이 무서운거야|내 짝사랑|나에게 너는 뭐야|치지직 싱드컵|온[!！]? 데이루',v['title'],re.I) or re.search(r'#shorts\b|#쇼츠|\bshorts\b|쇼츠',v['title']+' '+v['description'],re.I))

def main():
    if not KEY: raise RuntimeError('YOUTUBE_API_KEY missing')
    now=datetime.datetime.now(datetime.timezone.utc).isoformat(); outputs={}
    for name,cid in CHANNELS.items():
        ids=channel_ids(cid)
        if name=='group': ids=list(dict.fromkeys(ids+sorted(EXTRA)))
        rows=[v for v in videos(ids) if v['channelId']==cid or (name=='group' and v['id'] in EXTRA)]
        if not rows: raise RuntimeError('Empty '+name+' catalog')
        if name=='solo':
            for row in rows: row['category']='shorts' if short(row) else 'solo'
        outputs[name]={'schema':1,'updatedAt':now,'source':name,'items':sorted(rows,key=lambda v:v['published'],reverse=True)}
    for name,data in outputs.items():
        p=pathlib.Path('youtube-'+name+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8'); tmp.replace(p)
if __name__=='__main__': main()
