import urllib.request, pathlib, time
UA = {'User-Agent': 'Mozilla/5.0 (compatible; contest-radar/1.0; +https://github.com/yeogreenji/autonomous-luca)'}
out = pathlib.Path(__file__).parent / 'samples'
urls = {
 'herox.html': 'https://www.herox.com/crowdsourcing-projects',
 'challengegov.html': 'https://www.challenge.gov/',
 'contestwatchers.html': 'https://www.contestwatchers.com/',
 'winningwriters.html': 'https://winningwriters.com/the-best-free-literary-contests',
 'mlh.html': 'https://mlh.io/seasons/2027/events',
 'devfolio.json': 'https://api.devfolio.co/api/search/hackathons',
 'dorahacks.html': 'https://dorahacks.io/hackathon',
 'wevity_cat1_p5.html': 'https://www.wevity.com/?c=find&s=1&gub=1&cidx=1&gp=5',
 'contestkorea.html': 'https://www.contestkorea.com/sub/list.php?int_gbn=1',
 'allforyoung.html': 'https://www.allforyoung.com/posts/contest',
 'unstop.html': 'https://unstop.com/api/public/opportunity/search-result?opportunity=hackathons&per_page=15',
 'kaggle.html': 'https://www.kaggle.com/competitions',
 'gitcoin.html': 'https://grants.gitcoin.co/',
 'superteam.json': 'https://earn.superteam.fun/api/listings/?take=20',
}
for name, u in urls.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()
        (out / name).write_bytes(b); print(name, len(b))
    except Exception as e:
        print(name, 'ERR', str(e)[:80])
    time.sleep(1)
