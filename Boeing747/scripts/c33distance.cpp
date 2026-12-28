// Continuous directed surface distance. Operates only on read-only in-memory
// triangle arrays. Remove convex pieces certified inside a target triangle's
// closed offset; the maximum sampled nearest-surface distance is a lower
// bound. Coordinates and all distances in mm.
#include <algorithm>
#include <cmath>
#include <limits>
#include <numeric>
#include <vector>
using namespace std;
struct V {
  double x,y,z;
  double operator[](int k)const{return k==0?x:k==1?y:z;}
  V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
  V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
  V operator*(double s)const{return {x*s,y*s,z*s};}
  double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
  V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
  double norm2()const{return dot(*this);}
};
struct Bounds {
  V lo{1e10,1e10,1e10},hi{-1e10,-1e10,-1e10};
  void add(V p){
    lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};
    hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};
  }
  static double gap(double a,double b,double x){return max(0.,max(a-x,x-b));}
  double d2(V p)const{
    return V{gap(lo.x,hi.x,p.x),gap(lo.y,hi.y,p.y),gap(lo.z,hi.z,p.z)}.norm2();
  }
};
struct Face {
  V v[3],e[3],n,in[3],center;
  double len2[3],normal2;
  int id;
  Face(const double *p,int idx):id(idx) {
    for(int k=0;k<3;k++) v[k]={p[3*k],p[3*k+1],p[3*k+2]};
    center=(v[0]+v[1]+v[2])*(1./3.);
    n=(v[1]-v[0]).cross(v[2]-v[0]);
    normal2=n.norm2();
    for(int k=0;k<3;k++) {
      e[k]=v[(k+1)%3]-v[k];
      len2[k]=e[k].norm2();
      in[k]=n.cross(e[k]);
    }
  }
  double d2(V p)const{
    V a=p-v[0],b=p-v[1],c=p-v[2];
    if(normal2>0 && a.dot(in[0])>=0 && b.dot(in[1])>=0 && c.dot(in[2])>=0) {
      double q=a.dot(n);
      return q*q/normal2;
    }
    double best=1e50;
    for(int i=0;i<3;i++){
      V r=p-v[i];
      double t=len2[i]>0?max(0.,min(1.,r.dot(e[i])/len2[i])):0.;
      best=min(best,(r-e[i]*t).norm2());
    }
    return best;
  }
};
struct Node{Bounds box;int first,last,left=-1,right=-1;};
struct Nearest{double d2=1e60; int k=-1;};
struct Tree {
  vector<Face> f;
  vector<Node> nodes;
  int build(int l,int r){
    int idx=nodes.size();
    nodes.emplace_back();
    Node &node=nodes[idx];
    node.first=l;node.last=r;
    for(int i=l;i<r;i++) for(auto p:f[i].v) node.box.add(p);
    if(r-l>8){
      V extent=node.box.hi-node.box.lo;
      int k=extent.x>extent.y?0:1;
      if(extent.z>extent[k]) k=2;
      int mid=(l+r)/2;
      nth_element(f.begin()+l,f.begin()+mid,f.begin()+r,[k](const Face&a,const Face&b){return a.center[k]<b.center[k];});
      node.left=build(l,mid);node.right=build(mid,r);
    }
    return idx;
  }
  Tree(const double *t,int n){
    nodes.reserve(n*2+1);f.reserve(n);
    for(int i=0;i<n;i++) f.emplace_back(t+9*i,i);
    build(0,n);
  }
  void query(int i,V p,Nearest& hit)const{
    const Node& node=nodes[i];
    if(node.left<0){
      for(int j=node.first;j<node.last;j++){
        double d=f[j].d2(p);
        if(d<hit.d2)hit={d,j};
      }
    } else {
      int a=node.left,b=node.right;
      double da=nodes[a].box.d2(p),db=nodes[b].box.d2(p);
      if(db<da){swap(a,b);swap(da,db);}
      if(da<=hit.d2)query(a,p,hit);
      if(db<=hit.d2)query(b,p,hit);
    }
  }
};
struct Solver{
  const Tree &t;
  double tol,best=0;
  V witness{};
  int target=-1;
  long long tests=0;
  Nearest sample(V p){
    Nearest s;
    t.query(0,p,s);
    ++tests;
    if(target<0 || s.d2>best*best) {
      best=sqrt(s.d2);witness=p;target=t.f[s.k].id;
    }
    return s;
  }
  static V chord(V a,V b,const Face&f,double r2) {
    // Initial a is covered, b is not. Always return the covered end.
    V ab=b-a;
    double l=0.,h=1.;
    for(int i=0;i<48;i++){
      double m=(l+h)*.5;
      if(f.d2(a+ab*m)<=r2)l=m;else h=m;
    }
    return a+ab*l;
  }
  int cover(const Face&src){
    vector<V> p(src.v,src.v+3);
    for(int j=0;j<3;j++){
      sample(src.v[j]);
      sample(src.v[j]+src.e[j]*.5);
    }
    for(int iter=0;iter<1000000;iter++){
      const int n=p.size();
      if(n>128)return -n;
      V c{0.,0.,0.};
      for(auto z:p)c=c+z;
      int mid=sample(c*(1./n)).k;
      double r2=pow(best+tol,2);
      bool entire=true;
      for(auto z:p) if(t.f[mid].d2(z)>r2){entire=false;break;}
      if(entire)return iter+1;
      // Remove a chain of corners, not an estimate of the polygon's area.
      // Convexity certifies every interior point of the discarded part.
      const Face& f=t.f[sample(p[0]).k];
      r2=pow(best+tol,2);
      int a=1,b=n-1;
      while(a<n && f.d2(p[a])<=r2) a++;
      if(a==n)return iter+1;
      while(b>a && f.d2(p[b])<=r2)b--;
      V u=chord(p[a-1],p[a],f,r2),v=chord(p[(b+1)%n],p[b],f,r2);
      vector<V> next(p.begin()+a,p.begin()+b+1);
      next.push_back(v); next.push_back(u);
      p.swap(next);
    }
    return -1000000;
  }
};
extern "C" int directed(const double*src,int n,const double*dst,int m,double eps,double*out){
  Tree t(dst,m);
  for(int i=0;i<n;i++){
    Solver s{t,eps};
    int steps=s.cover(Face(src+9*i,i));
    double *q=out+7*i;
    q[0]=s.best;q[1]=s.witness.x;q[2]=s.witness.y;q[3]=s.witness.z;
    q[4]=s.target;q[5]=steps;q[6]=s.tests;
    if(steps<0)return i;
  }
  return -1;
}
