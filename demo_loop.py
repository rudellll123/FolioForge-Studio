import folio.factory as f

orig = f.synthesize

def weak(*a, **k):
    d = orig(*a, **k)
    d["retrieval"]["follow_links"] = False
    d["retrieval"]["k"] = 3
    return d

f.synthesize = weak
brief = open("demos/loom/brief.txt", encoding="utf-8").read()
print(f.build(brief, "demos/loom/docs", "runs/loom-loop-demo"))
