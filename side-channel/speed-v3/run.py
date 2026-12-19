#!/usr/bin/env python3
import subprocess, time, os, random, hashlib, json, sys
DIR=os.path.dirname(os.path.abspath(__file__))
BIN=os.path.join(DIR,"channel")
SHARED="/tmp/sc_shared.bin"; OUT="/tmp/sc_recv.txt"

def crc16(d):
    c=0xFFFF
    for b in d:
        c^=b<<8
        for _ in range(8): c=((c<<1)^0x1021)&0xFFFF if c&0x8000 else (c<<1)&0xFFFF
    return c
def ham_enc(nib):
    d1,d2,d3,d4=(nib>>3)&1,(nib>>2)&1,(nib>>1)&1,nib&1
    return ((d1^d2^d4)<<6)|((d1^d3^d4)<<5)|(d1<<4)|((d2^d3^d4)<<3)|(d2<<2)|(d3<<1)|d4

def frame_bits(payload,ecc):
    c=crc16(payload); frame=payload+bytes([c>>8,c&0xff]); bits=[]
    if ecc>=2:
        fb=[]
        for byte in frame: fb+=[(byte>>(7-i))&1 for i in range(8)]
        bits=[0]*(len(fb)*ecc)
        for r in range(ecc):
            for i,b in enumerate(fb): bits[r*len(fb)+(i*37)%len(fb)]=b
    elif ecc:
        for byte in frame:
            for h in (1,0):
                code=ham_enc((byte>>(h*4))&0xf)
                bits+=[(code>>b)&1 for b in range(6,-1,-1)]
    else:
        for byte in frame: bits+=[(byte>>(7-i))&1 for i in range(8)]
    return bits

def trial(nlines,slot_us,payload,ecc=0,threshold=114,scpu=2,rcpu=3):
    bits=frame_bits(payload,ecc)
    nslots=(len(bits)+nlines-1)//nlines
    start=time.clock_gettime_ns(time.CLOCK_MONOTONIC)+300_000_000
    args_r=[BIN,"receiver",SHARED,str(nlines),str(slot_us*1000),str(nslots),str(start),str(rcpu),OUT,str(threshold),str(ecc)]
    args_s=[BIN,"sender",SHARED,str(nlines),str(slot_us*1000),str(nslots),str(start),str(scpu),payload.hex(),str(threshold),str(ecc)]
    r=subprocess.Popen(args_r,stderr=subprocess.PIPE)
    s=subprocess.Popen(args_s,stderr=subprocess.PIPE)
    s.communicate(timeout=30); r.communicate(timeout=30)
    kv={}
    for line in open(OUT):
        if "=" in line: k,v=line.strip().split("=",1); kv[k]=v
    got=[int(ch) for ch in kv["bits"][:len(bits)]]
    errors=sum(1 for a,b in zip(bits,got) if a!=b)
    miss=[i for i,(a,b) in enumerate(zip(bits,got)) if a!=b]
    dur=nslots*slot_us/1e6
    return {"nlines":nlines,"slot_us":slot_us,"ecc":ecc,"slots":nslots,
      "frame_bits":len(bits),"payload_bytes":len(payload),"errors":errors,
      "ber":errors/len(bits),"miss_positions":miss[:50],
      "raw_bps":len(bits)/dur,"payload_bps":len(payload)*8/dur,
      "crc_ok":kv.get("crc_ok"),"decoded_hex":kv.get("decoded_hex"),
      "ecc_corrected":kv.get("ecc_corrected_codewords")}

if __name__=="__main__":
    random.seed(42)
    results=[]
    for nlines,slot in [(1,200),(1,100),(8,50),(8,20),(32,50),(32,20),(32,10),(64,50),(64,20),(64,10),(128,50),(128,20)]:
        # payload sized ~512 frame bits raw
        payload=bytes(random.randrange(256) for _ in range(62))
        for t in range(2):
            res=trial(nlines,slot,payload)
            res["trial"]=t; results.append(res)
            print(f"lines={nlines} slot={slot}us raw={res['raw_bps']/1e6:.3f}Mb/s payload={res['payload_bps']/1e6:.3f}Mb/s err={res['errors']}/{res['frame_bits']} ber={res['ber']:.4f} crc={res['crc_ok']}",flush=True)
    json.dump(results,open(os.path.join(DIR,"sweep_local.json"),"w"),indent=1)
