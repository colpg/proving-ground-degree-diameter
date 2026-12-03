// Necessary conditions for growing the 108-vertex record by one vertex.
// Reads the primary graph's "n m" header and unordered edges from stdin.
#include <array>
#include <algorithm>
#include <iostream>
#include <map>
#include <stdexcept>
#include <vector>
using Bits=__uint128_t;
constexpr int N=108,D=11;
using Adj=std::array<Bits,N>;
Bits bit(int u){return Bits(1)<<u;}
int count(Bits z){return __builtin_popcountll(static_cast<unsigned long long>(z))+__builtin_popcountll(static_cast<unsigned long long>(z>>64));}
int first(Bits z){auto l=static_cast<unsigned long long>(z);return l?__builtin_ctzll(l):64+__builtin_ctzll(static_cast<unsigned long long>(z>>64));}
Bits lost(const Adj& g,int u,int v){
    Bits ans=(g[u]&g[v])?0:bit(u)|bit(v);
    for(int pass=0;pass<2;pass++){
        for(Bits ws=g[u]&~bit(v);ws;ws&=ws-1){
            int w=first(ws);
            if(!(g[v]&bit(w)) && (g[v]&g[w])==bit(u))ans|=bit(v)|bit(w);
        }
        std::swap(u,v);
    }
    return ans;
}
int main(){
    int n,m,u,v;std::cin>>n>>m;if(n!=N||m!=594)return 2;
    Adj g{};std::vector<std::pair<int,int>> edges;
    while(std::cin>>u>>v){
        if(u<0||u>=v||v>=N||(g[u]&bit(v)))return 2;
        g[u]|=bit(v);g[v]|=bit(u);edges.emplace_back(u,v);
    }
    if(edges.size()!=594)return 2;
    for(int a=0;a<N;a++){
        if(count(g[a])!=D)return 2;
        for(int b=a+1;b<N;b++)if(!(g[a]&bit(b)) && !(g[a]&g[b]))return 2;
    }
    std::map<int,int> h;
    for(auto [a,b]:edges){
        Bits q=lost(g,a,b);++h[count(q)];
        if(count(q)<=D){std::cout<<"deletable candidate "<<a<<" "<<b<<" obligation";while(q){std::cout<<" "<<first(q);q&=q-1;}std::cout<<"\n";}
    }
    for(auto [s,k]:h)std::cout<<"histogram "<<s<<" "<<k<<"\n";
    long num=0,slots=0,dominate=0,survivors=0,maxcover=0;
    for(int a=0;a<N;a++)for(int b=a+1;b<N;b++){
        if(g[a]&bit(b))continue;
        ++num;g[a]|=bit(b);g[b]|=bit(a); // The designated new old-old edge is retained.
        int degreeRoom[N]={},attachments[N]={};
        for(auto [x,y]:edges){
            Bits q=lost(g,x,y);
            if(count(q)>D)continue;
            ++degreeRoom[x];++degreeRoom[y];
            if(count(q|bit(x))<=D)++attachments[x];
            if(count(q|bit(y))<=D)++attachments[y];
        }
        if(!degreeRoom[a]||!degreeRoom[b])++slots;
        else{
            Bits eligible=0,cover=0;
            for(int x=0;x<N;x++)if(attachments[x]>=1+(x==a||x==b))eligible|=bit(x);
            for(Bits z=eligible;z;z&=z-1)cover|=g[first(z)];
            cover|=eligible;maxcover=std::max(maxcover,long(count(cover)));
            if(count(cover)<N)++dominate;
            else{++survivors;std::cout<<"unresolved "<<a<<" "<<b<<" "<<count(eligible)<<"\n";}
        }
        g[a]^=bit(b);g[b]^=bit(a);
    }
    std::cout<<"one extra edge: total "<<num<<" degree-impossible "<<slots<<" domination-impossible "<<dominate<<" unresolved "<<survivors<<" max-covered "<<maxcover<<"\n";
}
