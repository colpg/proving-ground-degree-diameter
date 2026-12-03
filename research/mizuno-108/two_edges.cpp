// Independent necessary-condition audit. Derive damaged pairs by deleting each original
// edge and directly checking all distances <= 2 in the damaged graph, before considering additions.
#include <array>
#include <iostream>
#include <vector>
#include <algorithm>
#include <cassert>
using B=__uint128_t; using P=std::pair<int,int>;
constexpr int N=108,D=11;
B bit(int v){return B(1)<<v;} int ct(B w){return __builtin_popcountll((unsigned long long)w)+__builtin_popcountll((unsigned long long)(w>>64));}
struct Rule{int u,v;std::vector<P> pairs;};
using A=std::array<B,N>;
int main(){
 int n,m,a,b; if(!(std::cin>>n>>m)||n!=N||m!=594)return 2;
 A g{};std::vector<Rule>rules;
 for(int i=0;i<m;i++){std::cin>>a>>b;if(a<0||a>=b||b>=n||(g[a]&bit(b)))return 2;
   g[a]|=bit(b);g[b]|=bit(a);rules.push_back({a,b,{}});}
 for(int i=0;i<n;i++){if(ct(g[i])!=D)return 2;for(int j=0;j<i;j++)if(!(g[i]&bit(j))&&!(g[i]&g[j]))return 2;}
 for(auto& r:rules){
   auto h=g;h[r.u]^=bit(r.v);h[r.v]^=bit(r.u);
   for(int i=0;i<n;i++)for(int j=0;j<i;j++)if(!(h[i]&bit(j))&&!(h[i]&h[j]))r.pairs.emplace_back(i,j);
 }
 long long stat[4][3]={},reps[4]={};int k,maxk=2;long long w;
 while(std::cin>>k>>w){
   if(k<0||k>3||w<=0)return 2;maxk=std::max(maxk,k);
   A h=g;std::array<int,N> surplus{},possible{},attach{};
   std::array<P,3> F{};for(int i=0;i<k;i++){std::cin>>a>>b;if(a<0||a>=b||b>=n||(h[a]&bit(b)))return 2;
     F[i]={a,b};h[a]|=bit(b);h[b]|=bit(a);++surplus[a];++surplus[b];}
   ++reps[k];
   for(const auto&r:rules){
     B q=0;const int u=r.u,v=r.v;
     for(auto [x,y]:r.pairs){
       auto ax=h[x],ay=h[y];
       if(x==u)ax^=bit(v);if(x==v)ax^=bit(u);
       if(y==u)ay^=bit(v);if(y==v)ay^=bit(u);
       if(!(ax&bit(y))&&!(ax&ay))q|=bit(x)|bit(y);
     }
     if(ct(q)>D)continue;
     ++possible[u];++possible[v];
     if(ct(q|bit(u))<=D)++attach[u];
     if(ct(q|bit(v))<=D)++attach[v];
   }
   bool bad=false;B cover=0;
   for(int x=0;x<N;x++){
     if(possible[x]<surplus[x]){bad=true;break;}
     if(attach[x]>=surplus[x]+1)cover|=bit(x)|h[x];
   }
   int outcome=bad?0:ct(cover)<N?1:2;stat[k][outcome]+=w;
   if(outcome==2){std::cout<<"unresolved "<<k;for(int i=0;i<k;i++)std::cout<<" "<<F[i].first<<" "<<F[i].second;std::cout<<" weight "<<w<<"\n";}
 }
 for(k=0;k<=maxk;k++)std::cout<<"k "<<k<<" representatives "<<reps[k]<<" degree "<<stat[k][0]<<" domination "<<stat[k][1]<<" unresolved "<<stat[k][2]<<"\n";
}
