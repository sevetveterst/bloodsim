"""Build the legacy T66 runner with selectable octree traversal in a scratch directory."""
from pathlib import Path
import subprocess as sp
import sys

core = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
here = Path(__file__).resolve().parent
sp.run(['blood','build','--release','--emit','staticlib','--emit-header',out/'walk.h','-o',out/'walk.a'],cwd=here,check=True)
(out/'mat').mkdir(exist_ok=True)
src = (core/'include/mat/treepm.hpp').read_text()
mark = '  auto walk = [&](size_t lo, size_t hi) {'
assert src.count(mark) == 1
src = src.replace(mark, r'''
  static_assert(sizeof(V3)==sizeof(t66_Point) && sizeof(SNode)==sizeof(t66_Node));
  static_assert(offsetof(SNode,X)==offsetof(t66_Node,mx) && offsetof(SNode,child)==offsetof(t66_Node,c0));
  const auto begin = std::chrono::steady_clock::now();
  struct Timer {
    std::chrono::steady_clock::time_point t;
    ~Timer() { walk_time += std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count(); ++calls; }
  } timer{begin};
  auto walk = [&](size_t lo, size_t hi) {
    if (use_blood) {
      if (active || o.G != 1 || o.soft <= 0 || blood_thread_enter() != 0) std::abort();
      auto done = t66_walk(reinterpret_cast<const t66_Point*>(x.data()),x.size(),m.data(),m.size(),
          reinterpret_cast<const t66_Node*>(T.data()),T.size(),idx.data(),idx.size(),tab.data(),tab.size(),
          reinterpret_cast<t66_Point*>(acc.data()+lo),hi-lo,lo,L,rs,du,o.soft,rc2,th2);
      if (done != hi-lo || blood_last_trap_code()) { std::fprintf(stderr,"Blood trap %d\n",blood_last_trap_code()); std::abort(); }
      blood_thread_leave();
      return;
    }
''')
(out/'mat/treepm.hpp').write_text('''#include "walk.h"
#include <chrono>
#include <cstddef>
inline bool use_blood = std::getenv("USE_BLOOD") != nullptr;
inline double walk_time = 0;
inline int calls = 0;
'''+src)
runner = (core/'tools/t66_live.cpp').read_text()
runner = runner.replace('  const auto t0 =',r'''  std::atexit([]{ std::printf("walk %.9f calls %d\n", walk_time,calls); });
  const auto t0 =''')
runner = runner.replace('JM.step(M);',r'''JM.step(M);
    if (std::getenv("PREFIX") && k+1==std::atoi(std::getenv("PREFIX"))) {
      if (!JM.ok) std::abort();
      FILE* f=std::fopen((dir+"/state").c_str(),"wb");
      for(auto* v:{&M.P.x,&M.P.p}) if (!f || fwrite(v->data(),sizeof(V3),v->size(),f)!=v->size()) std::abort();
      fclose(f);
      std::exit(0);
    }
''')
(out/'run.cpp').write_text(runner)
sp.run(['clang++','-std=c++20','-O3','-ffp-contract=off','-I',out,'-I',core/'include','-I',core/'tools',
        out/'run.cpp',core/'src/cosmo.cpp',out/'walk.a','-o',out/'run'],check=True)
