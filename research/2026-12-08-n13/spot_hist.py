# Pull US daily Spotify streams per track from kworb track pages (public). Prints last ~30 days and last year's same window.
import re,html,requests,sys,json
tracks={'Brenda Lee':'2EjXfH91m7f8HiJN1yQg97','Bobby Helms':'7vQbuQcyTflfCIOu3Uzzya','Mariah Carey':'0bYg9bo50gSsH3LtXe2SQn','Wham':'2FRnf9qhLbvw8fu4IBXx78'}
out={}
for name,tid in tracks.items():
    t=requests.get(f'https://kworb.net/spotify/track/{tid}.html',headers={'User-Agent':'Mozilla/5.0'},timeout=30).text
    # find US table: kworb track pages have a table with dates and per-country columns
    out[name]=t
    open(f'/tmp/kw_{tid}.html','w').write(t)
    print(name,len(t))
