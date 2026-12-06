import os, json, urllib.request, urllib.parse, urllib.error, datetime, pathlib, re
KEY=os.environ.get('YOUTUBE_API_KEY')
CHANNELS={'hanryangMusic':'한량1234 노래 다이어리','RyangSave1234':'한량1234 노래보관함'}
def api(method, **params):
    url='https://www.googleapis.com/youtube/v3/'+method+'?'+urllib.parse.urlencode({**params,'key':KEY})
    try:
        with urllib.request.urlopen(url,timeout=45) as r: return json.load(r)
    except urllib.error.HTTPError as e: raise RuntimeError(f'{method}: HTTP {e.code}') from None
    except Exception: raise RuntimeError(f'{method}: request failed') from None

def main():
    if not KEY: raise RuntimeError('YOUTUBE_API_KEY missing')
    rows={}; counts={}
    for handle, source in CHANNELS.items():
        ch=api('channels',part='contentDetails',forHandle=handle)['items']
        if len(ch)!=1: raise RuntimeError('Channel not found: '+handle)
        cid=ch[0]['id']; uploads=ch[0]['contentDetails']['relatedPlaylists']['uploads']; ids=[]; token=None; seen=set()
        while True:
            page=api('playlistItems',part='contentDetails',playlistId=uploads,maxResults=50,**({'pageToken':token} if token else {}))
            ids.extend(x['contentDetails']['videoId'] for x in page['items']); token=page.get('nextPageToken')
            if not token: break
            if token in seen: raise RuntimeError('Repeated page token')
            seen.add(token)
        ids=list(dict.fromkeys(ids)); count=0
        for i in range(0,len(ids),50):
            for v in api('videos',part='snippet,status',id=','.join(ids[i:i+50]))['items']:
                s=v['snippet']; status=v['status']
                if s['channelId']!=cid or status.get('privacyStatus')!='public' or not status.get('embeddable') or status.get('uploadStatus')!='processed': continue
                rows[v['id']]={'id':v['id'],'title':s['title'],'source':source,'description':s.get('description','')[:1200],'publishedAt':s['publishedAt']}; count+=1
        counts[handle]=count
        print(f'{handle}: {count} public embeddable videos')
    if not all(counts.values()): raise RuntimeError('Empty channel catalog; previous file preserved')
    output={'schema':1,'updatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'counts':counts,'items':sorted(rows.values(),key=lambda v:v['publishedAt'],reverse=True)}
    p=pathlib.Path('clip-catalog.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')),encoding='utf-8'); tmp.replace(p)
    print(f'Total: {len(rows)} videos')
if __name__=='__main__': main()
