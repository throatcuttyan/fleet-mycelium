import os, time, json, multiprocessing as mp

def sender(bits, ready):
    os.sched_setaffinity(0,{0})
    ready.set()
    for bit in bits:
        end=time.perf_counter()+0.25
        if bit=='1':
            x=0
            while time.perf_counter()<end: x+=1
        else:
            time.sleep(0.25)
        time.sleep(0.05)

def receiver(n, ready, out):
    os.sched_setaffinity(0,{0})
    ready.wait()
    vals=[]
    for i in range(n):
        # probe during sender window: count work in 0.20s on same core
        end=time.perf_counter()+0.20; c=0
        while time.perf_counter()<end: c+=1
        vals.append(c)
        time.sleep(0.10)
    out.put(vals)

if __name__=='__main__':
    bits="10110101"
    ready=mp.Event(); out=mp.Queue()
    r=mp.Process(target=receiver,args=(len(bits),ready,out)); s=mp.Process(target=sender,args=(bits,ready))
    r.start(); s.start(); vals=out.get(); r.join(); s.join()
    print(json.dumps({"bits":bits,"receiver_counts_same_core0":vals},indent=2))
