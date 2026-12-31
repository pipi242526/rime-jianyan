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
  char keys[240];
  while(scanf("%235s",keys)==1) {
    api->clear_composition(s);
    if(argc>2){for(char *p=keys;*p;p++)api->process_key(s,*p,0);}
    else if(!api->set_input(s,keys))return 4;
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
