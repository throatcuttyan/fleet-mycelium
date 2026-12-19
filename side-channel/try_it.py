import time, os, hashlib, json, statistics
# Local only: sender encodes bit by CPU burst (warm/work) vs idle (cool), receiver measures elapsed work capacity in same window.
# No external agent, no secret theft. Test whether shared-medium timing carries bits on this VM.
secret = "101101"
results=[]
for bit in secret:
    start=time.perf_counter()
    if bit=='1':
        # sender burst: burn CPU
        x=0
        while time.perf_counter()-start < 0.30:
            x+=1
        sender_work=x
    else:
        time.sleep(0.30)
        sender_work=0
    # receiver probe: time a fixed workload immediately after
    t0=time.perf_counter(); y=0
    for i in range(2000000): y+=i*i
    probe=time.perf_counter()-t0
    results.append({"bit":bit,"sender_work":sender_work,"probe_s":round(probe,4)})
print(json.dumps({"secret":secret,"results":results},indent=2))
# Cache-timing style: shared file page cache fast vs cold-ish (sync + drop not permitted), measure read timing
path="/tmp/side_channel_probe.bin"
with open(path,"wb") as f: f.write(os.urandom(5_000_000))
times=[]
for i in range(5):
    t0=time.perf_counter()
    with open(path,"rb") as f: data=f.read()
    times.append(round(time.perf_counter()-t0,4))
print("cached_read_times_s",times)
