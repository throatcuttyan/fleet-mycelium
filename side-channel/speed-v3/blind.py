#!/usr/bin/env python3
# Blind test: secret generated, SHA256 committed to file BEFORE transmission,
# payload passed only to sender process; receiver gets no secret.
import os, hashlib, json, sys
from run import trial
nlines=int(sys.argv[1]) if len(sys.argv)>1 else 32
slot=int(sys.argv[2]) if len(sys.argv)>2 else 100
ecc=int(sys.argv[3]) if len(sys.argv)>3 else 1
nbytes=int(sys.argv[4]) if len(sys.argv)>4 else 32
scpu=int(sys.argv[5]) if len(sys.argv)>5 else 2
rcpu=int(sys.argv[6]) if len(sys.argv)>6 else 3
threshold=int(sys.argv[7]) if len(sys.argv)>7 else 114
secret=os.urandom(nbytes)
commit=hashlib.sha256(secret).hexdigest()
open("blind_commit.txt","w").write(commit+"\n")
print("COMMIT_SHA256",commit,flush=True)
res=trial(nlines,slot,secret,ecc=ecc,threshold=threshold,scpu=scpu,rcpu=rcpu)
res["commit_sha256"]=commit
res["secret_revealed_after_decode"]=secret.hex()
res["secret_match"]=res["decoded_hex"][:nbytes*2]==secret.hex() if res["decoded_hex"] else False
print(json.dumps(res,indent=1))
json.dump(res,open("blind_result.json","w"),indent=1)
