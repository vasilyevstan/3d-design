// Independent exact point-to-capsule backing reader. Input: decompressed G-code on stdin.
// Usage: sag_capsules window gridstep [drop-support=0] [only_z=-1] [flow-width=0] [part-previous=0] [depthSubtractCurrentRadius=0] [c34-bridge=0] [first-bed-only=0]
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <set>
#include <string>
#include <string_view>
#include <vector>
using namespace std;
struct Pt {
    double x=0, y=0;
    Pt operator+(Pt v) const { return {x+v.x,y+v.y}; }
    Pt operator-(Pt v) const { return {x-v.x,y-v.y}; }
    Pt operator*(double s) const { return {x*s,y*s}; }
};
double dot(Pt a, Pt b) { return a.x*b.x+a.y*b.y; }
double cross(Pt a, Pt b) { return a.x*b.y-a.y*b.x; }
double norm(Pt a) { return sqrt(dot(a,a)); }
enum Kind { IGNORE, OUTER, INNER, OVER, FLOAT, BOTTOM, TOP, BRIDGE, GAP, SUPPORT, INFILL, BRIM };
const char* name[]={"ignored","Outer","Inner","Overhang","Floating","Bottom","Top","Bridge","Gap","Support","Infill","Brim"};
map<string,Kind> kinds={{"Outer wall",OUTER},{"Inner wall",INNER},{"Overhang wall",OVER},
    {"Floating vertical shell",FLOAT},{"Bottom surface",BOTTOM},{"Top surface",TOP},
    {"Bridge",BRIDGE},{"Gap infill",GAP},{"Support",SUPPORT},{"Support interface",SUPPORT},
    {"Support transition",SUPPORT},{"Internal solid infill",INFILL},{"Sparse infill",INFILL},
    {"Internal Bridge",INFILL},{"Ironing",INFILL},{"Brim",BRIM}};
bool skin(Kind q){return q>=OUTER&&q<=GAP;}
struct Seg { Pt a,b; double r; Kind type; int obj,path,line,tool; };
using Roads=vector<Seg>;
struct Grid {
    static constexpr double pitch=1.6;
    static constexpr int W=180,H=180,F=8;
    vector<vector<const Seg*>> cells=vector<vector<const Seg*>>(W*H);
    int ix(double x) const {return (int)floor(x/pitch)+F;}
    void insert(const Seg& s){
        int x0=max(0,ix(min(s.a.x,s.b.x)-s.r)),x1=min(W-1,ix(max(s.a.x,s.b.x)+s.r)),
            y0=max(0,ix(min(s.a.y,s.b.y)-s.r)),y1=min(H-1,ix(max(s.a.y,s.b.y)+s.r));
        for(int j=y0;j<=y1;j++) for(int i=x0;i<=x1;i++) cells[j*W+i].push_back(&s);
    }
    double distance(Pt p,double up,int obj=-1) const {
        int x0=max(0,ix(p.x-up)),x1=min(W-1,ix(p.x+up)),y0=max(0,ix(p.y-up)),y1=min(H-1,ix(p.y+up));
        double d=up;
        for(int j=y0;j<=y1;j++) for(int i=x0;i<=x1;i++){
            if(j*pitch>(p.y+d)+F*pitch||(j+1)*pitch<(p.y-d)+F*pitch||
               i*pitch>(p.x+d)+F*pitch||(i+1)*pitch<(p.x-d)+F*pitch) continue;
            for(const Seg* s:cells[j*W+i]){
                if(obj>=0&&(s->obj!=obj||s->type==SUPPORT||s->type==BRIM)) continue;
                Pt u=s->b-s->a,v=p-s->a;
                double t=clamp(dot(u,v)/dot(u,u),0.,1.);
                Pt e=v-u*t;
                double rr=d+s->r, dd=dot(e,e);
                if(dd<rr*rr){
                    d=sqrt(dd)-s->r;
                    if(d<=-1e-8) return d; // sign is enough; any negative value is good backing
                }
            }
        }
        return d;
    }
};
struct Sample { Pt p; double s,d,r; int line; };
struct Interval { double a,b; int i,j; };
vector<Interval> spans(const vector<Sample>& s,double threshold,bool above,bool subtractR=false){
    vector<Interval> out;
    auto d=[&](const Sample& p){return p.d-threshold-(subtractR?p.r:0.);};
    double last=d(s[0]), a=s[0].s;
    int start=0;
    auto keep=[&](double v){return above?v>0:v<=0;};
    for(int i=1;i<(int)s.size();i++){
        double now=d(s[i]);
        if(keep(now)!=keep(last)){
            double crossS=s[i-1].s+(s[i].s-s[i-1].s)*last/(last-now);
            if(keep(last)) out.push_back({a,crossS,start,i-1});
            else {a=crossS;start=i;}
        }
        last=now;
    }
    if(keep(last)) out.push_back({a,s.back().s,start,(int)s.size()-1});
    return out;
}
int main(int argc,char**argv){
    const double window=atof(argv[1]),step=atof(argv[2]);
    const bool drop=argc>3&&atoi(argv[3]),flow=argc>5&&atoi(argv[5]),prev_part=argc>6&&atoi(argv[6]),edge=argc>7&&atoi(argv[7]);
    const bool c34=argc>8&&atoi(argv[8]),first_only=argc>9&&atoi(argv[9]);
    const int only=argc>4?lround(1000*atof(argv[4])):-1;
    const double filament=M_PI*1.75*1.75/4.;
    map<int,Roads> layers;
    map<int,int> counts;
    string str;
    Pt xy;
    double zw=0,e0=0,w=.42,h=.12;
    int z=-1,obj=-1,path=0,lineno=0,tool=-1, arcse=0, arcfull=0;
    Kind kind=IGNORE;
    bool relE=true,relXYZ=false,active=false;
    size_t motions=0, positives=0, mismatch=0;
    while(getline(cin,str)){
        ++lineno;
        if(str.empty()) continue;
        if(str[0]==';'){
            if(str.compare(0,11,"; Z_HEIGHT:")==0){z=lround(1000*atof(str.c_str()+11));path++;active=true;}
            else if(str.compare(0,11,"; OBJECT_ID")==0){obj=atoi(str.c_str()+12);path++;}
            else if(str.compare(0,11,"; FEATURE: ")==0){kind=kinds[str.substr(11)];path++;}
            else if(str.compare(0,13,"; LINE_WIDTH:")==0) w=atof(str.c_str()+13);
            else if(str.compare(0,15,"; LAYER_HEIGHT:")==0) h=atof(str.c_str()+15);
            else if(str.find("; MACHINE_END_GCODE_START")==0||str.find("; EXECUTABLE_BLOCK_END")==0) {active=false;kind=IGNORE;}
            continue;
        }
        if(str[0]=='T'&&str.size()>1&&isdigit(str[1])){int next=atoi(str.c_str()+1); if(next<32) tool=next; path++; continue;}
        if(str=="M83"||str.rfind("M83 ",0)==0){relE=true;continue;}
        if(str=="M82"||str.rfind("M82 ",0)==0){relE=false;continue;}
        if(str[0]!='G') continue;
        const char* st=str.c_str(),*p=st+1;
        char* finish;
        int cmd=strtol(p,&finish,10);
        if(*finish!=' '&&*finish!='\0') continue;
        if(cmd==90){relXYZ=false;continue;}
        if(cmd==91){relXYZ=true;continue;}
        if(cmd!=92&&(cmd<0||cmd>3)) continue;
        array<double,26> words;
        words.fill(numeric_limits<double>::quiet_NaN());
        p=finish;
        while(*p&&*p!=';'){
            char c=*p++;
            if(c<'A'||c>'Z') continue;
            double v=strtod(p,&finish); if(finish==p) continue;
            words[c-'A']=v;p=finish;
        }
        auto val=[&](char c,double d){double q=words[c-'A'];return isnan(q)?d:q;};
        if(cmd==92){
            e0=val('E',e0);
            xy={val('X',xy.x),val('Y',xy.y)};zw=val('Z',zw);path++;
            continue;
        }
        Pt b=relXYZ?xy+Pt{val('X',0),val('Y',0)}:Pt{val('X',xy.x),val('Y',xy.y)};
        zw=relXYZ?zw+val('Z',0):val('Z',zw);
        bool arc=cmd==2||cmd==3;
        double e=relE?val('E',0):val('E',e0)-e0;
        if(!relE) e0+=e;
        ++motions;
        if(e>0&&active&&cmd!=0&&(norm(b-xy)>1e-10||arc)){
            ++positives;
            if(abs(zw-z/1000.)>.01001) ++mismatch;
            if(kind!=IGNORE&& (only<0 || (z<=only&&z>=only-window*1000-1))){
                double r=w/2;
                Pt c=xy+Pt{val('I',0),val('J',0)};
                double A=atan2(xy.y-c.y,xy.x-c.x),B=atan2(b.y-c.y,b.x-c.x), da=B-A;
                if(cmd==2&&da>=-1e-10) da-=2*M_PI;
                if(cmd==3&&da<=1e-10) da+=2*M_PI;
                double ar=norm(xy-c),L=arc?abs(da)*ar:norm(b-xy);
                if(flow&&L>0&&h>0) r=.5*(e*filament/L/h+(1-M_PI/4)*h);
                int n=arc?max(2,(int)ceil(L/.028)):1;
                if(arc){arcse++;if(norm(b-xy)<1e-10) arcfull++;}
                Pt a=xy;
                for(int i=1;i<=n;i++){
                    double phi=A+da*i/n;
                    Pt q=i==n?b:c+Pt{cos(phi),sin(phi)}*ar;
                    if(norm(q-a)>1e-9) layers[z].push_back({a,q,r,kind,obj,path,lineno,tool});
                    a=q;
                }
                counts[z]++;
            }
        } else if(norm(b-xy)>1e-10||e<0||arc||!isnan(words['Z'-'A'])) path++;
        xy=b;
    }
    size_t nskin=0,nrun=0,nfail=0,nexcept=0;
    set<pair<int,int>> courses;
    cout<<fixed<<setprecision(6);
    for(auto it=layers.begin();it!=layers.end();++it){
        int zz=it->first;
        if((only>=0&&zz!=only)||it==layers.begin()||(!first_only&&zz<=1000*window)) continue;
        Grid all,immediate;
        int prevZ=prev(it)->first;
        for(auto r=layers.lower_bound(zz-lround(window*1000));r!=it;r++){
            for(const Seg& s:r->second){
                if(s.type==SUPPORT&&drop) continue;
                if(prev_part&&s.type!=SUPPORT&&r->first!=prevZ) continue;
                all.insert(s);
                if(r->first==prevZ&&s.type!=SUPPORT&&s.type!=BRIM) immediate.insert(s);
            }
        }
        const Roads& cur=it->second;
        for(size_t i=0;i<cur.size();){
            if(!skin(cur[i].type)){i++;continue;}
            size_t j=i+1;
            while(j<cur.size()&&cur[j].path==cur[i].path&&cur[j].obj==cur[i].obj
                  &&cur[j].type==cur[i].type&&norm(cur[j-1].b-cur[j].a)<1e-5) j++;
            nskin+=j-i; nrun++;
            vector<Sample> s;double L=0;
            for(size_t k=i;k<j;k++){
                const auto& seg=cur[k];
                double l=norm(seg.b-seg.a);
                int n=max(1,(int)ceil(l/step));
                for(int qi=(k==i?0:1);qi<=n;qi++){
                    Pt p=seg.a+(seg.b-seg.a)*(double(qi)/n);
                    const double quick=2.4+(edge?seg.r:0.);
                    double d=all.distance(p,quick);
                    if(d>=quick && L+l>0) {
                        // Only failures need the exact long distance; the bounded read speeds ordinary wall checks.
                        for(double cap:{4.,8.,16.,32.,64.}){
                            d=all.distance(p,cap);
                            if(d<cap) break;
                        }
                    }
                    s.push_back({p,L+l*qi/n,d,seg.r,seg.line});
                }
                L+=l;
            }
            if(L>=4.){
                auto dd=spans(s,1.5,true,edge);
                for(auto D:dd) if(D.b-D.a>=4.){
                    auto ff=spans(s,0,true);
                    const auto F=*find_if(ff.begin(),ff.end(),[&](const Interval& f){return f.a<=D.a+1e-10&&f.b>=D.b-1e-10;});
                    const Sample& a=s[F.i],&b=s[F.j];
                    Pt v=b.p-a.p;
                    double chord=norm(v),bow=0,delta=0;
                    int maxi=D.i;
                    for(int k=F.i;k<=F.j;k++) {
                        bow=max(bow,abs(cross(v,s[k].p-a.p))/max(chord,1e-8));
                        if(k>D.i&&k<=D.j&&s[k].d>s[maxi].d) maxi=k;
                    }
                    delta=b.s-a.s-chord;
                    struct Bite{double best,continuous,near;};
                    auto bite=[&](int origin,int sign){
                        double best=-100.,continuous=0.,acc=0.,near=-1.,last=s[origin].s;
                        for(int k=origin;k>=0&&k<(int)s.size();k+=sign){
                            if(abs(s[k].s-s[origin].s)>1.0) break;
                            double d=immediate.distance(s[k].p,1.9,cur[i].obj);
                            double p=s[k].r-d;
                            best=max(best,p);
                            if(p>=.03){
                                if(near<0) near=abs(s[k].s-s[origin].s);
                                acc+=abs(s[k].s-last);continuous=max(continuous,acc);
                            }else acc=0.;
                            last=s[k].s;
                        }
                        return Bite{best,continuous,near};
                    };
                    Bite l=bite(F.i,-1),r=bite(F.j,1);
                    bool straight=bow<=(c34?.15:.10)&&delta<=.03;
                    double foot=c34?.40:.30;
                    bool exempt=cur[i].type==BRIDGE&&straight&&l.continuous>=foot&&r.continuous>=foot
                        &&(!c34||F.b-F.a<=12.60);
                    if(exempt)nexcept++;
                    else{nfail++;courses.insert({zz,cur[i].obj});}
                    cout<<(exempt?"EXEMPT":"FAIL")<<" z="<<zz/1000.<<" obj="<<cur[i].obj<<" tool="<<cur[i].tool+1<<" "<<name[cur[i].type]
                        <<" deep="<<D.b-D.a<<" free="<<F.b-F.a<<" max="<<s[maxi].d
                        <<" xy="<<s[(D.i+D.j)/2].p.x<<","<<s[(D.i+D.j)/2].p.y
                        <<" max_xy="<<s[maxi].p.x<<","<<s[maxi].p.y
                        <<" free_end_xy="<<a.p.x<<","<<a.p.y<<"/"<<b.p.x<<","<<b.p.y
                        <<" chord_bow="<<bow<<" excess="<<delta<<" straight="<<straight
                        <<" bite="<<l.best<<","<<r.best<<" bite_run="<<l.continuous<<","<<r.continuous
                        <<" close="<<l.near<<","<<r.near<<" lines="<<s[D.i].line<<","<<s[D.j].line<<"\n";
                }
            }
            i=j;
        }
    }
    cout<<"SUMMARY fail="<<nfail<<" courses="<<courses.size()<<" exemptions="<<nexcept<<" layers_covered="<<layers.size()
        <<" skin_segments="<<nskin<<" skin_paths="<<nrun<<" motions="<<motions<<" xy_deposits="<<positives
        <<" extruding_arcs_retained="<<arcse<<" full_extruding_arcs="<<arcfull<<" z_disagrees_gt_0p01="<<mismatch
        <<" window="<<window<<" step="<<step<<" drop_support="<<drop<<" only="<<only<<" flow="<<flow<<" immediate_parts="<<prev_part<<" upper_edge_dist="<<edge
        <<" c34_bridge="<<c34<<" first_bed_only="<<first_only<<"\n";
}
