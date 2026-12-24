/* symtab.h - chained hash table that stores every identifier once */
#ifndef SYMTAB_H
#define SYMTAB_H
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#define NBUCKET 4096
struct sym { char *name; int first_line; long uses; int index; struct sym *next; };
static struct sym *bucket[NBUCKET];
static int nsym = 0;
static struct sym *install_id(const char *s, int line){
  unsigned h = 5381; const char *p;
  struct sym *e;
  for(p=s;*p;p++) h = h*33 + (unsigned char)*p;
  h %= NBUCKET;
  for(e=bucket[h]; e; e=e->next)
    if(!strcmp(e->name,s)){ e->uses++; return e; }
  e = malloc(sizeof *e);
  e->name = strdup(s); e->first_line = line; e->uses = 1; e->index = ++nsym;
  e->next = bucket[h]; bucket[h] = e;
  return e;
}
static void print_symtab(void){
  int i; struct sym *e;
  printf("\nSYMBOL TABLE\n%-6s %-20s %-10s %s\n","index","name","first_line","uses");
  for(i=0;i<NBUCKET;i++) for(e=bucket[i];e;e=e->next)
    printf("%-6d %-20s %-10d %ld\n",e->index,e->name,e->first_line,e->uses);
}
#endif
