// Euclidean mesh dilation along body-Z rays. No voxelization or mesh edits.
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <utility>
#include <vector>

namespace {
using V = std::array<double,3>;
using R = std::pair<double,double>;
constexpr double eps = 1e-10;
V sub(V a,V b) { return {a[0]-b[0],a[1]-b[1],a[2]-b[2]}; }
V mul(V a,double s) { return {a[0]*s,a[1]*s,a[2]*s}; }
double dot(V a,V b) { return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
V cross(V a,V b) { return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]}; }
bool ge(R& r,double k,double b) {
    if(std::abs(k)<eps) return b>=-eps;
    if(k>0) r.first=std::max(r.first,-b/k);
    else r.second=std::min(r.second,-b/k);
    return r.second>r.first;
}
void push(std::vector<R>& out,R r) { if(r.second-r.first>eps) out.push_back(r); }
struct Tri {
    V a,b,c,n;
    std::array<V,3> v,u,in;
    std::array<double,3> len;
    std::array<double,4> box;
    double zmin,zmax;
    Tri(const double* p):
        a{p[0],p[1],p[2]},b{p[3],p[4],p[5]},c{p[6],p[7],p[8]},v{a,b,c} {
        n=cross(sub(b,a),sub(c,a));
        double mag=std::sqrt(dot(n,n));
        if(mag>eps) n=mul(n,1/mag);
        for(int i=0;i<3;i++) {
            u[i]=sub(v[(i+1)%3],v[i]);
            len[i]=std::sqrt(dot(u[i],u[i]));
            if(len[i]>eps) u[i]=mul(u[i],1/len[i]);
            in[i]=cross(n,u[i]);
        }
        box={std::min({a[0],b[0],c[0]}),std::min({a[1],b[1],c[1]}),
             std::max({a[0],b[0],c[0]}),std::max({a[1],b[1],c[1]})};
        zmin=std::min({a[2],b[2],c[2]}); zmax=std::max({a[2],b[2],c[2]});
    }
    void ray(V zero,R bounds,double rad,std::vector<R>& out) const {
        if(zmax+rad<bounds.first || zmin-rad>bounds.second) return;
        if(zero[0]<box[0]-rad || zero[0]>box[2]+rad ||
           zero[1]<box[1]-rad || zero[1]>box[3]+rad) return;
        double d=dot(n,sub(zero,a));
        R face=bounds;
        if(dot(n,n)>.5&&ge(face,n[2],d+rad)&&ge(face,-n[2],rad-d)&&
           ge(face,in[0][2],dot(in[0],sub(zero,a)))&&
           ge(face,in[1][2],dot(in[1],sub(zero,b)))&&
           ge(face,in[2][2],dot(in[2],sub(zero,c)))) push(out,face);
        if(rad<=0) return;
        for(int i=0;i<3;i++) {
            V w=sub(zero,v[i]);
            double in_xy=w[0]*w[0]+w[1]*w[1];
            if(in_xy<rad*rad) {
                double f=std::sqrt(rad*rad-in_xy);
                push(out,{std::max(bounds.first,v[i][2]-f),std::min(bounds.second,v[i][2]+f)});
            }
            if(len[i] <= eps) continue;
            double proj=dot(w,u[i]), uz=u[i][2];
            R tube=bounds;
            if(!ge(tube,uz,proj)||!ge(tube,-uz,len[i]-proj)) continue;
            // Solve distance to the edge line, with z relative to the vertex.
            const double b0=w[0]*u[i][0]+w[1]*u[i][1], A=1-uz*uz;
            const double B=-b0*uz, C=in_xy-b0*b0-rad*rad;
            if(A<eps) {
                if(C<=0) push(out,tube);
            } else {
                double disc=B*B-A*C;
                if(disc<=0) continue;
                double s=std::sqrt(disc);
                push(out,{std::max(tube.first,v[i][2]+(-B-s)/A),std::min(tube.second,v[i][2]+(-B+s)/A)});
            }
        }
    }
};
struct Model {
    std::vector<Tri> ts;
    std::vector<std::vector<int>> bins;
    double x,y,rad;
    int nx,ny;
    static constexpr double cell=.12;
    int X(double v) const { return (int)std::floor((v-x)/cell); }
    int Y(double v) const { return (int)std::floor((v-y)/cell); }
    Model(const double* data,int n,double r): rad(r) {
        double mx=-1e30,my=-1e30;
        x=y=1e30;
        for(int i=0;i<n;i++) {
            ts.emplace_back(data+9*i);
            const auto & b=ts.back().box;
            x=std::min(x,b[0]-r); y=std::min(y,b[1]-r);
            mx=std::max(mx,b[2]+r); my=std::max(my,b[3]+r);
        }
        nx=X(mx)+1; ny=Y(my)+1; bins.resize(nx*ny);
        for(int k=0;k<n;k++) {
            const auto & b=ts[k].box;
            for(int i=std::max(0,X(b[0]-r));i<=std::min(nx-1,X(b[2]+r));i++)
                for(int j=std::max(0,Y(b[1]-r));j<=std::min(ny-1,Y(b[3]+r));j++) bins[i+nx*j].push_back(k);
        }
    }
    double length(V xy,R bounds,std::vector<R>& spans,std::vector<R>& crossings) const {
        int i=X(xy[0]),j=Y(xy[1]);
        if(i<0||j<0||i>=nx||j>=ny) return 0.;
        spans.clear(); crossings.clear();
        for(int k:bins[i+nx*j]) {
            const auto& t=ts[k];
            t.ray(xy,bounds,rad,spans);
            if(std::abs(t.n[2])<eps) continue;
            double z=-dot(t.n,sub(xy,t.a))/t.n[2];
            V pt{xy[0],xy[1],z};
            if(dot(t.in[0],sub(pt,t.a))>=-eps&&dot(t.in[1],sub(pt,t.b))>=-eps&&dot(t.in[2],sub(pt,t.c))>=-eps)
                crossings.emplace_back(z,t.n[2]);
        }
        std::sort(crossings.begin(),crossings.end());
        double start=0.; bool inside=false;
        for(size_t k=0;k<crossings.size();) {
            const double z=crossings[k].first;
            bool pos=false,neg=false;
            do {
                pos |= crossings[k].second>0;
                neg |= crossings[k].second<0;
                k++;
            } while(k<crossings.size()&&std::abs(crossings[k].first-z)<1e-7);
            if(neg&&!pos&&!inside) { inside=true; start=z; }
            else if(pos&&!neg&&inside) { push(spans,{std::max(start,bounds.first),std::min(z,bounds.second)}); inside=false; }
        }
        if(spans.empty()) return 0.;
        std::sort(spans.begin(),spans.end());
        R live=spans[0];
        double sum=0.;
        for(const auto& r:spans) {
            if(r.first>live.second) { sum+=live.second-live.first; live=r; }
            else live.second=std::max(live.second,r.second);
        }
        return sum+live.second-live.first;
    }
};
}

extern "C" void* solid_build(const double* t,int n,double r) { return n>0?new Model(t,n,r):nullptr; }
extern "C" void solid_free(void* handle) { delete static_cast<Model*>(handle); }
extern "C" void solid_length(void* handle,const double* rays,int n,double* out) {
    const Model* m=static_cast<Model*>(handle);
    std::vector<R> spans,crossings;
    for(int k=0;k<n;k++) {
        const double* p=rays+4*k;
        out[k]=m?m->length({p[0],p[1],0.},{p[2],p[3]},spans,crossings):0.;
    }
}
