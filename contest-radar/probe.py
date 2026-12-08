import urllib.request, pathlib, time
UA = {'User-Agent': 'Mozilla/5.0 (contest-radar; personal research)'}
out = pathlib.Path(__file__).parent / 'samples'
urls = {
  'wevity_list_it.html': 'https://www.wevity.com/?c=find&s=1&gub=1&cidx=20',
  'wevity_list_idea.html': 'https://www.wevity.com/?c=find&s=1&gub=1&cidx=1',
  'wevity_detail.html': 'https://www.wevity.com/?c=find&s=1&gub=1&cidx=20&gbn=view&ix=112285',
  'devpost.json': 'https://devpost.com/api/hackathons?status[]=open&challenge_type[]=online&open_to[]=public&order_by=prize-amount',
  'thinkcontest.html': 'https://www.thinkcontest.com/thinkgood/user/contest/index.do',
}
for name, u in urls.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()
        (out / name).write_bytes(b); print(name, len(b))
    except Exception as e:
        print(name, 'ERR', e)
    time.sleep(2)
