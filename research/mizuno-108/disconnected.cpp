// Degree and diameter necessities for a fixed set of three new old--old edges.
// Path repairs are precomputed from the primary graph with each potential deletion,
// not from assumptions about an eventual extension. GNU/Clang C++17, 128-bit integers.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>
#include <utility>
#include <vector>
using namespace std;
using B=__uint128_t; using U=uint32_t; using P=pair<int,int>; using L=long long;
constexpr int N=108,D=11,M=594,K=5184;
B bit(int v){return B(1)<<v;}
int ct(B x){return __builtin_popcountll(x)+__builtin_popcountll(x>>64);}
int ct32(U x){return __builtin_popcount(x);}
array<B,N> g; vector<P> old,ne;
int id[N][N],rankf[K]; vector<int> inc[N];
// Indexed edge-major: all three current rows stay hot while looking at many deletions.
U repair[K][M],corner[N][N][M];
struct Rule{int u,v;U all=0,atU=0,atV=0,center=0;array<array<B,256>,3> block{};};
Rule rule[M];
void prepare(){
 int n,m;cin>>n>>m;assert(n==N&&m==M);
 for(int i=0;i<N;i++)fill_n(id[i],N,-1);
 for(int k=0;k<m;k++){
  int u,v;cin>>u>>v;assert(0<=u&&u<v&&v<N&&!(g[u]&bit(v)));
  old.emplace_back(u,v);g[u]|=bit(v);g[v]|=bit(u);inc[u].push_back(k);inc[v].push_back(k);
 }
 for(int i=0;i<N;i++){assert(ct(g[i])==D);for(int j=i+1;j<N;j++)if(!(g[i]&bit(j))){
   assert(g[i]&g[j]);id[i][j]=id[j][i]=ne.size();ne.emplace_back(i,j);
 }}
 assert(ne.size()==K);
 for(int e=0;e<M;e++){
  auto [u,v]=old[e];auto h=g;h[u]^=bit(v);h[v]^=bit(u);
  auto &r=rule[e];r.u=u;r.v=v;vector<P> losses;
  for(int i=0;i<N;i++)for(int j=i+1;j<N;j++)if(!(h[i]&bit(j))&&!(h[i]&h[j])){
   unsigned z=losses.size();assert(z<24);U flag=U(1)<<z;losses.emplace_back(i,j);r.all|=flag;
   bool x=i==u||j==u,y=i==v||j==v;assert(x||y);
   if(x)r.atU|=flag;if(y)r.atV|=flag;if(x&&y)r.center|=flag;
   corner[i][j][e]=corner[j][i][e]=flag;
   for(int f=0;f<K;f++){
    auto [a,b]=ne[f];
    bool fixed=(a==i&&b==j)||(a==i&&(h[b]&bit(j)))||(b==i&&(h[a]&bit(j)))
                         ||(a==j&&(h[b]&bit(i)))||(b==j&&(h[a]&bit(i)));
    if(fixed)repair[f][e]|=flag;
   }
  }
  for(int k=0;k<3;k++)for(int s=1;s<256;s++){
   int j=8*k+__builtin_ctz(s);B q=r.block[k][s&(s-1)];
   if(j<(int)losses.size())q|=bit(losses[j].first)|bit(losses[j].second);
   r.block[k][s]=q;
  }
  // Distinct damaged pairs outside {u,v} have distinct non-centre endpoints.
  B q=0;for(int k=0;k<3;k++)q|=r.block[k][(r.all>>(8*k))&255];
  assert(ct(q)==ct32(r.all&~r.center)+bool(r.all&r.atU)+bool(r.all&r.atV));
 }
}
struct Opt{int x,y;B q;int size;};
enum { DEG, DOM, UNKNOWN };
// The sole optional two-new-edge repair for a wedge is a direct two-step path
// between its outer endpoints. For a matching there is no such path.
int test(int a,int b,int c,int x,int y){
 const U *pa=repair[a],*pb=repair[b],*pc=repair[c],*bonus=corner[x][y];
 auto lost=[&](int e){return rule[e].all & ~(pa[e]|pb[e]|pc[e]|bonus[e]);};
 auto size=[&](int e,U d){const auto&r=rule[e];return ct32(d&~r.center)+int(bool(d&r.atU))+int(bool(d&r.atV));};
 int vv[]={ne[a].first,ne[a].second,ne[b].first,ne[b].second,ne[c].first,ne[c].second};
 for(int i=0;i<6;i++){
  int w=vv[i];if(find(vv,vv+i,w)!=vv+i)continue;
  int need=count(vv+i,vv+6,w);
  for(int e:inc[w])if(size(e,lost(e))<=D && !--need)break;
  if(need)return DEG;
 }
 array<int,N> extra{};for(int w:vv)++extra[w];
 auto h=g;for(int f:{a,b,c}){auto [l,r]=ne[f];h[l]|=bit(r);h[r]|=bit(l);}
 vector<Opt> choices;choices.reserve(32);
 for(int e=0;e<M;e++){
  U d=lost(e);int k=size(e,d);if(k>D)continue;
  auto&r=rule[e];B q=0;for(int j=0;j<3;j++)q|=r.block[j][(d>>(8*j))&255];
  assert(ct(q)==k);choices.push_back({r.u,r.v,q,k});
 }
 B all=(bit(N)-1),T=all;
 for(;;){
  array<int,N> options{},attach{};
  for(auto o:choices)if(!(o.q&~T)){
   ++options[o.x];++options[o.y];
   if(o.size<D||(o.q&bit(o.x)))++attach[o.x];
   if(o.size<D||(o.q&bit(o.y)))++attach[o.y];
  }
  B next=0,cover=0;
  for(int v=0;v<N;v++){
   if(options[v]<extra[v])return DEG;
   if((T&bit(v))&&attach[v]>extra[v]){next|=bit(v);cover|=bit(v)|h[v];}
  }
  if(ct(next)<10||cover!=all)return DOM;
  if(next==T)return UNKNOWN;
  T=next;
 }
}
int main(int argc,char**argv){
 assert(argc==2);string mode=argv[1];assert(mode=="wedge"||mode=="matching"||mode=="control"||mode=="inspect");
 ios::sync_with_stdio(false);cin.tie(nullptr);prepare();
 if(mode=="control"){
  int n;while(cin>>n){int a,b,c,x,y;cin>>a>>b>>c>>x>>y;cout<<n<<" "<<test(a,b,c,x,y)<<"\n";}
  return 0;
 }
 if(mode=="inspect"){
  int n,e,a,b,c,x,y;while(cin>>n>>e>>a>>b>>c>>x>>y){
   auto&r=rule[e];U d=r.all&~(repair[a][e]|repair[b][e]|repair[c][e]|corner[x][y][e]);
   B q=0;for(int j=0;j<3;j++)q|=r.block[j][(d>>(8*j))&255];
   cout<<n<<" "<<(uint64_t)(q>>64)<<" "<<(uint64_t)q<<"\n";
  }
  return 0;
 }
 int num;cin>>num;vector<pair<int,int>> roots;fill_n(rankf,K,-1);
 for(int i=0;i<num;i++){
  int a,b,w;cin>>a>>b>>w;roots.emplace_back(id[a][b],w);
  for(int j=0;j<w;j++){int x,y;cin>>x>>y;int f=id[x][y];assert(f>=0&&rankf[f]==-1);rankf[f]=i;}
 }
 for(int r:rankf)assert(r>=0);
 L totals[3]={},cases=0;
 auto visit=[&](int a,int b,int c,int x,int y,L weight6){
  int ans=test(a,b,c,x,y);totals[ans]+=weight6;++cases;
  if(ans==UNKNOWN){cout<<"undecided";for(int f:{a,b,c})cout<<" "<<ne[f].first<<" "<<ne[f].second;cout<<" weight6 "<<weight6<<"\n";}
 };
 int wedges;cin>>wedges;
 for(int i=0;i<wedges;i++){
  int v,x,y,w;cin>>v>>x>>y>>w;
  if(mode!="wedge")continue;
  B used=bit(v)|bit(x)|bit(y);
  for(int c=0;c<K;c++)if(!(used&(bit(ne[c].first)|bit(ne[c].second))))visit(id[v][x],id[v][y],c,x,y,6LL*w);
 }
 if(mode=="matching")for(int i=0;i<num;i++){
  auto [a,w]=roots[i];B p=bit(ne[a].first)|bit(ne[a].second);
  vector<int> avail;for(int b=0;b<K;b++)if(rankf[b]>=i&&!(p&(bit(ne[b].first)|bit(ne[b].second))))avail.push_back(b);
  for(size_t j=0;j<avail.size();j++){
   int b=avail[j];B q=bit(ne[b].first)|bit(ne[b].second);
   for(size_t k=j+1;k<avail.size();k++){
    int c=avail[k];if(q&(bit(ne[c].first)|bit(ne[c].second)))continue;
    int ties=1+(rankf[b]==i)+(rankf[c]==i);
    visit(a,b,c,0,0,6LL*w/ties);
   }
  }
  cerr<<"finished matching anchor "<<i+1<<"/"<<num<<"\n";
 }
 L tot=totals[0]+totals[1]+totals[2],wed=108LL*96*95/2*(5184-3*96+2)+3LL*147033;
 L all=5184LL*5183*5182/6,expected=mode=="matching"?all-wed-61922574:wed;
 assert(tot==6*expected);
 cout<<"shape "<<mode<<" labelled "<<expected<<" passes "<<cases<<" degree_x6 "<<totals[DEG]
     <<" domination_x6 "<<totals[DOM]<<" undecided_x6 "<<totals[UNKNOWN]<<"\n";
}
