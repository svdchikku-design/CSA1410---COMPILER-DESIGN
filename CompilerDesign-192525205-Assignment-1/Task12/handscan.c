/* handscan.c - hand-written scanner for the ORIGINAL token set (timing comparison only) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <time.h>
#include "symtab.h"
#define D(c) isdigit((unsigned char)(c))
#define A(c) (isalpha((unsigned char)(c))||(c)=='_')
int main(int argc,char **argv){
  FILE *f; long n, ntok=0, err=0, miss=0; int line=1; char *buf,*p,*s; struct timespec a,b;
  static const char *kw[]={"MISSION","IF","AND","OR","THEN","GOTO","ALT","LOG","LAND","RETURN"};
  if(argc<2 || !(f=fopen(argv[argc-1],"rb"))) return 2;
  clock_gettime(CLOCK_MONOTONIC,&a);
  fseek(f,0,SEEK_END); n=ftell(f); rewind(f);
  buf=malloc(n+1); n=fread(buf,1,n,f); buf[n]=0;          /* 0 is the sentinel */
  for(p=buf;*p;){
    s=p;
    if(*p=='\n'){ line++; p++; continue; }
    if(isspace((unsigned char)*p)){ p++; continue; }
    if(*p=='#'||(*p=='/'&&p[1]=='/')){ while(*p&&*p!='\n') p++; continue; }
    if(A(*p)){
      char w[128]; int i, len, k=0;
      while(A(*p)||D(*p)) p++;
      len=p-s; if(len>127) len=127; memcpy(w,s,len); w[len]=0;
      for(i=0;i<10;i++) if(!strcmp(w,kw[i])){ k=1; if(i==0) miss++; break; }
      if(!k) install_id(w,line);
    } else if(D(*p)||(*p=='-'&&D(p[1]))){
      p++; while(D(*p)) p++;
      if(*p=='.'||*p==':'){ p++; while(D(*p)) p++; }
    } else if(*p=='"'){
      p++; while(*p&&*p!='"'&&*p!='\n') p++;
      if(*p=='"') p++; else err++;
    } else if(*p=='<'||*p=='>'){ p++; if(*p=='=') p++; }
    else if((*p=='='||*p=='!')&&p[1]=='=') p+=2;
    else if(*p==';') p++;
    else { p++; err++; }
    ntok++;
  }
  clock_gettime(CLOCK_MONOTONIC,&b);
  printf("SUMMARY missions=%ld lines=%d tokens=%ld lex_errors=%ld range_errors=0 time_ms=%.3f\n",
    miss,line-1,ntok,err,(b.tv_sec-a.tv_sec)*1e3+(b.tv_nsec-a.tv_nsec)/1e6);
  return 0;
}
