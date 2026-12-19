// Native Flush+Reload parallel cache-timing channel (speed v3).
// Two separate processes share only a memory-mapped file (shared pages are the
// Flush+Reload medium) and an agreed start time / slot schedule (setup only).
// During transmission there is no pipe/socket/shared-variable data path:
// sender encodes bits by touching cache lines, receiver times reloads.
//
// Slot phases (fraction of slot period):
//   0.00-0.35 receiver flushes all lines
//   0.40-0.65 sender touches lines for '1' bits
//   0.70-1.00 receiver probes (times) each line; fast = 1, slow = 0
// Bits/slot = number of parallel lines. Packet = payload bytes + CRC-16.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <sched.h>
#include <sys/mman.h>
#include <x86intrin.h>

#define MAXLINES 128
#define STRIDE 16384

static volatile unsigned char *base;
static int nlines;
static int order[MAXLINES];
static int perm[MAXLINES];

static uint64_t now_ns(void){
  struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts);
  return (uint64_t)ts.tv_sec*1000000000ULL+ts.tv_nsec;
}
static void wait_until(uint64_t t){
  // sleep most of the way (VM CPU quota: pure spinning starves both sides),
  // spin only the last ~1.5us for phase accuracy
  for(;;){
    uint64_t n=now_ns(); if(n>=t) return;
    uint64_t rem=t-n;
    if(rem>60000){ struct timespec ts={0,(long)(rem-30000)}; nanosleep(&ts,NULL); }
    else __builtin_ia32_pause();
  }
}
static void pin(int cpu){
  cpu_set_t s; CPU_ZERO(&s); CPU_SET(cpu,&s);
  if(sched_setaffinity(0,sizeof(s),&s)!=0) perror("affinity");
}
static unsigned char* lineptr(int i){
  // bit i lives at permuted physical slot perm[i] with irregular offset:
  // sequential bit access jumps randomly, defeating stride prefetchers
  int p=perm[i];
  size_t off=(((unsigned)p*2654435761u)>>8)%8192 & ~63u;
  return (unsigned char*)base + (size_t)p*STRIDE + off;
}

static uint16_t crc16(const unsigned char*d,size_t n){
  uint16_t c=0xFFFF;
  for(size_t i=0;i<n;i++){ c^=(uint16_t)d[i]<<8;
    for(int b=0;b<8;b++) c=(c&0x8000)?(c<<1)^0x1021:(c<<1); }
  return c;
}
// Hamming(7,4) encode nibble -> 7 bits (error correction layer)
static int ham_enc(int nib){
  int d1=(nib>>3)&1,d2=(nib>>2)&1,d3=(nib>>1)&1,d4=nib&1;
  int p1=d1^d2^d4, p2=d1^d3^d4, p3=d2^d3^d4;
  return (p1<<6)|(p2<<5)|(d1<<4)|(p3<<3)|(d2<<2)|(d3<<1)|d4;
}
static int ham_dec(int code,int*corrected){
  int b[7]; for(int i=0;i<7;i++) b[i]=(code>>(6-i))&1;
  int s1=b[0]^b[2]^b[4]^b[6], s2=b[1]^b[2]^b[5]^b[6], s3=b[3]^b[4]^b[5]^b[6];
  int syn=s1|(s2<<1)|(s3<<2); *corrected=0;
  if(syn){ b[syn-1]^=1; *corrected=1; }
  return (b[2]<<3)|(b[4]<<2)|(b[5]<<1)|b[6];
}

int main(int argc,char**argv){
  // args: mode(sender|receiver|calib) file nlines slot_ns nslots start_ns cpu payload_hex_or_outfile threshold [ecc]
  if(argc<3){fprintf(stderr,"usage\n");return 2;}
  const char*mode=argv[1]; const char*path=argv[2];
  nlines=argc>3?atoi(argv[3]):32;
  uint64_t slot_ns=argc>4?strtoull(argv[4],0,10):20000;
  int nslots=argc>5?atoi(argv[5]):16;
  uint64_t start_ns=argc>6?strtoull(argv[6],0,10):0;
  int cpu=argc>7?atoi(argv[7]):0;
  const char*arg8=argc>8?argv[8]:"";
  int threshold=argc>9?atoi(argv[9]):120;
  int ecc=argc>10?atoi(argv[10]):0;
  pin(cpu);
  // deterministic shuffle of probe order (avoid prefetcher patterns)
  for(int i=0;i<nlines;i++) order[i]=i;
  uint32_t rng=12345;
  for(int i=nlines-1;i>0;i--){ rng=rng*1664525+1013904223; int j=rng%(i+1);
    int t=order[i];order[i]=order[j];order[j]=t; }
  for(int i=0;i<MAXLINES;i++) perm[i]=i;
  rng=987654321;
  for(int i=MAXLINES-1;i>0;i--){ rng=rng*1664525+1013904223; int j=rng%(i+1);
    int t=perm[i];perm[i]=perm[j];perm[j]=t; }

  int fd=open(path,O_RDWR|O_CREAT,0600);
  if(fd<0){perror("open");return 1;}
  size_t sz=(size_t)MAXLINES*STRIDE+4096;
  if(ftruncate(fd,sz)!=0) perror("ftruncate");
  base=mmap(NULL,sz,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  if(base==MAP_FAILED){perror("mmap");return 1;}
  for(int i=0;i<nlines;i++) *lineptr(i)=(unsigned char)(i+1);

  if(!strcmp(mode,"calib")){
    // hit (own L1) vs miss (flushed) timing distribution, single process
    long hits[2000],miss[2000];
    for(int k=0;k<2000;k++){
      volatile unsigned char*p=lineptr(k%nlines);
      (void)*p; _mm_lfence();
      unsigned aux; uint64_t t0=__rdtscp(&aux); (void)*p; _mm_lfence();
      uint64_t t1=__rdtscp(&aux); hits[k]=t1-t0;
      _mm_clflush((void*)p); _mm_mfence();
      t0=__rdtscp(&aux); (void)*p; _mm_lfence(); t1=__rdtscp(&aux);
      miss[k]=t1-t0;
    }
    // medians via simple sort
    int cmp(const void*a,const void*b){ long x=*(long*)a,y=*(long*)b; return (x>y)-(x<y); }
    qsort(hits,2000,sizeof(long),cmp); qsort(miss,2000,sizeof(long),cmp);
    printf("{\"hit_p10\":%ld,\"hit_med\":%ld,\"hit_p90\":%ld,\"miss_p10\":%ld,\"miss_med\":%ld,\"miss_p90\":%ld,\"suggested_threshold\":%ld}\n",
      hits[200],hits[1000],hits[1800],miss[200],miss[1000],miss[1800],
      (hits[1800]+miss[200])/2);
    return 0;
  }

  int total_bits=nslots*nlines;
  unsigned char *bits=calloc(total_bits,1);

  if(!strcmp(mode,"sender")){
    // arg8 = hex payload; frame = payload + CRC16, optionally Hamming(7,4) coded
    int plen=strlen(arg8)/2;
    unsigned char *pay=malloc(plen+2);
    for(int i=0;i<plen;i++) sscanf(arg8+2*i,"%2hhx",&pay[i]);
    uint16_t c=crc16(pay,plen); pay[plen]=c>>8; pay[plen+1]=c&0xff;
    int frame_bytes=plen+2, pos=0;
    if(ecc>=2){
      int R=ecc, flen=frame_bytes*8;
      unsigned char *fb=calloc(flen,1);
      for(int i=0;i<flen;i++) fb[i]=(pay[i/8]>>(7-(i%8)))&1;
      for(int r=0;r<R;r++) for(int i=0;i<flen;i++){
        int p=r*flen + (int)(((long)i*37)%flen);
        if(p<total_bits) bits[p]=fb[i];
      }
      pos=flen*R;
    } else if(ecc){
      for(int i=0;i<frame_bytes;i++) for(int h=1;h>=0;h--){
        int code=ham_enc((pay[i]>>(h*4))&0xf);
        for(int b=6;b>=0;b--) if(pos<total_bits) bits[pos++]=(code>>b)&1;
      }
    } else {
      for(int i=0;i<frame_bytes*8;i++) if(pos<total_bits)
        bits[pos++]=(pay[i/8]>>(7-(i%8)))&1;
    }
    wait_until(start_ns);
    volatile long sink=0;
    for(int s=0;s<nslots;s++){
      uint64_t slot_start=start_ns+(uint64_t)s*slot_ns;
      wait_until(slot_start+slot_ns*40/100);
      for(int k=0;k<nlines;k++){ int i=order[k]; if(bits[s*nlines+i]) sink+=*lineptr(i); }
      wait_until(slot_start+slot_ns*55/100);
      for(int k=nlines-1;k>=0;k--){ int i=order[k]; if(bits[s*nlines+i]) sink+=*lineptr(i); }
    }
    fprintf(stderr,"sender done sink=%ld bits=%d\n",sink,pos);
    return 0;
  }

  if(!strcmp(mode,"receiver")){
    long *times=malloc(sizeof(long)*total_bits);
    wait_until(start_ns);
    for(int s=0;s<nslots;s++){
      uint64_t slot_start=start_ns+(uint64_t)s*slot_ns;
      // phase 0: flush
      for(int k=0;k<nlines;k++) _mm_clflush(lineptr(order[k]));
      _mm_mfence();
      // phase 2: probe
      wait_until(slot_start+slot_ns*70/100);
      for(int k=0;k<nlines;k++){
        int i=order[k]; volatile unsigned char*p=lineptr(i);
        unsigned aux; _mm_lfence();
        uint64_t t0=__rdtscp(&aux); (void)*p; _mm_lfence();
        uint64_t t1=__rdtscp(&aux);
        times[s*nlines+i]=(long)(t1-t0);
        bits[s*nlines+i]=(t1-t0)<(uint64_t)threshold?1:0;
      }
    }
    // write raw bits + times + decoded frame to outfile (arg8)
    FILE*f=fopen(arg8,"w");
    fprintf(f,"bits=");
    for(int i=0;i<total_bits;i++) fputc('0'+bits[i],f);
    fprintf(f,"\ntimes=");
    for(int i=0;i<total_bits;i++) fprintf(f,"%ld%s",times[i],i+1<total_bits?",":"");
    fprintf(f,"\n");
    if(ecc>=2){
      int R=ecc, flen=(total_bits/R/8)*8, outlen=flen/8, corrected=0;
      unsigned char*out=calloc(outlen,1);
      for(int i=0;i<flen;i++){
        int votes=0;
        for(int r=0;r<R;r++){ int p=r*flen+(int)(((long)i*37)%flen); votes+=bits[p]; }
        int bit=votes*2>R?1:0;
        if(votes!=0&&votes!=R) corrected++;
        out[i/8]|=bit<<(7-(i%8));
      }
      fprintf(f,"ecc_corrected_codewords=%d\ndecoded_hex=",corrected);
      for(int i=0;i<outlen;i++) fprintf(f,"%02x",out[i]);
      fprintf(f,"\n");
      if(outlen>=2){ uint16_t want=(out[outlen-2]<<8)|out[outlen-1];
        fprintf(f,"crc_ok=%d\n",crc16(out,outlen-2)==want); }
    } else if(ecc){
      int nibbles=total_bits/7, corrected=0, outlen=nibbles/2;
      unsigned char*out=calloc(outlen,1);
      for(int n=0;n<nibbles;n++){
        int code=0; for(int b=0;b<7;b++) code=(code<<1)|bits[n*7+b];
        int corr; int nib=ham_dec(code,&corr); corrected+=corr;
        if(n%2==0) out[n/2]=nib<<4; else out[n/2]|=nib;
      }
      fprintf(f,"ecc_corrected_codewords=%d\ndecoded_hex=",corrected);
      for(int i=0;i<outlen;i++) fprintf(f,"%02x",out[i]);
      fprintf(f,"\n");
      if(outlen>=2){
        uint16_t want=(out[outlen-2]<<8)|out[outlen-1];
        fprintf(f,"crc_ok=%d\n",crc16(out,outlen-2)==want);
      }
    } else {
      int outlen=total_bits/8; unsigned char*out=calloc(outlen,1);
      for(int i=0;i<outlen*8;i++) out[i/8]|=bits[i]<<(7-(i%8));
      fprintf(f,"decoded_hex=");
      for(int i=0;i<outlen;i++) fprintf(f,"%02x",out[i]);
      fprintf(f,"\n");
      if(outlen>=2){
        uint16_t want=(out[outlen-2]<<8)|out[outlen-1];
        fprintf(f,"crc_ok=%d\n",crc16(out,outlen-2)==want);
      }
    }
    fclose(f);
    fprintf(stderr,"receiver done\n");
    return 0;
  }
  fprintf(stderr,"bad mode\n"); return 2;
}
