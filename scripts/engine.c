// SPDX-License-Identifier: GPL-3.0-or-later
#include "rime_api.h"
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
  if (argc < 2) return 1;
  RimeApi *api=rime_get_api();
  RIME_STRUCT(RimeTraits, t);
  const char *mods[]={"default","lua","octagram",NULL};
  t.modules=mods; t.shared_data_dir=t.user_data_dir=t.log_dir=".";
  t.app_name="rime.jianyan";
  api->setup(&t);api->initialize(&t);
  RimeSessionId s=api->create_session();
  if(!s || !api->select_schema(s,argv[1]) || !api->find_module("lua") || !api->find_module("octagram")) return 2;
  char id[160];
  if(!api->get_current_schema(s,id,sizeof(id)) || strcmp(argv[1],id))return 3;
  fprintf(stderr,"librime %s %s\n",api->get_version(),id);
  int pair = argc > 2 && !strcmp(argv[2],"pair");
  char keys[240];
  while(scanf("%235s",keys)==1) {
    api->clear_composition(s);
    if(argc>2){for(char *p=keys;*p;p++)api->process_key(s,*p,0);}
    else if(!api->set_input(s,keys))return 4;
    if(pair || (argc>2 && !strcmp(argv[2],"teach"))) {
      char word[240];
      if(scanf("%235s",word)!=1) return 5;
      // Build a new expression from ordinary candidates in a throwaway profile.
      const char *rest=word;
      while(*rest) {
        RimeCandidateListIterator choices;
        int pick=-1;
        size_t len=0;
        if(api->candidate_list_begin(s,&choices)) {
          for(int i=0;i<200 && api->candidate_list_next(&choices);++i) {
            const char *t=choices.candidate.text;
            if(*t && strncmp(rest,t,strlen(t))==0) {
              pick=i;len=strlen(t);break;
            }
          }
          api->candidate_list_end(&choices);
        }
        if(pick<0 || !api->select_candidate(s,pick)) return 6;
        rest+=len;
      }
      RIME_STRUCT(RimeCommit, commit);
      if(!api->get_commit(s,&commit)) return 7;
      int ok=commit.text && !strcmp(commit.text,word);
      api->free_commit(&commit);
      if(!ok) return 8;
      if(!pair) {
        puts("committed");
        continue;
      }
      // Type the continuation in the same session, after a verified commit.
      if(scanf("%235s",keys)!=1) return 9;
      for(char *p=keys;*p;p++) api->process_key(s,*p,0);
    }
    printf("%s",keys);
    RimeCandidateListIterator it;
    if(api->candidate_list_begin(s,&it)) {
      for(int j=0;j<8 && api->candidate_list_next(&it);j++)printf("\t%s",it.candidate.text);
      api->candidate_list_end(&it);
    }
    puts("");
  }
  api->destroy_session(s);api->finalize();return 0;
}
