
import json,collections,subprocess
allx=json.load(open("data/hip3_all.json"))
g=collections.defaultdict(list)
for x in allx: g[x["name"].split(":")[1]].append(x["name"])
coins=sorted({c for v in g.values() if len(v)>1 for c in v})
print(",".join(coins))
