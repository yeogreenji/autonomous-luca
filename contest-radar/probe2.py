import urllib.request, pathlib, time
UA = {'User-Agent': 'Mozilla/5.0 (compatible; contest-radar/1.0; +https://github.com/yeogreenji/autonomous-luca)'}
out = pathlib.Path(__file__).parent / 'samples'
urls = {
 'cw_detail.html': 'https://www.contestwatchers.com/verallia-design-awards-2027/',
 'cw_open_p2.html': 'https://www.contestwatchers.com/category/open/page/2/',
 'cw_open_p1.html': 'https://www.contestwatchers.com/category/open/',
 'unstop_comp.json': 'https://unstop.com/api/public/opportunity/search-result?opportunity=competitions&per_page=30&oppstatus=open',
}
for name, u in urls.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()
        (out / name).write_bytes(b); print(name, len(b))
    except Exception as e:
        print(name, 'ERR', str(e)[:80])
    time.sleep(1)
