// AM4: vertical crossings per closed colour volume, then union and priority flood.
#include <algorithm>
#include <cmath>
#include <queue>
#include <utility>
#include <vector>
using namespace std;
constexpr int nx=2201, ny=721, n=nx*ny;
using Pair=pair<double,int>;
extern "C" void scan(const double *tri,const int *ids,int count,double *z,double *gap,double *pocket) {
    vector<vector<Pair>> rays(n);
    for (int t=0;t<count;t++,tri+=9) {
        const double *a=tri,*b=a+3,*c=a+6;
        const double u=b[0]-a[0],v=b[1]-a[1],w=c[0]-a[0],r=c[1]-a[1],det=u*r-v*w;
        if (abs(det)<1e-14) continue;
        int x0=max(0,int(ceil((min({a[0],b[0],c[0]})-126)*20)));
        int x1=min(nx-1,int(floor((max({a[0],b[0],c[0]})-126)*20)));
        int y0=max(0,int(ceil(min({a[1],b[1],c[1]})*20)));
        int y1=min(ny-1,int(floor(max({a[1],b[1],c[1]})*20)));
        for(int i=x0;i<=x1;i++) for(int j=y0;j<=y1;j++) {
            double dx=126+i*.05-a[0],dy=j*.05-a[1];
            double p=(dx*r-dy*w)/det,q=(dy*u-dx*v)/det;
            if(min({p,q,1-p-q}) < -1e-12) continue;
            double h=a[2]+p*(b[2]-a[2])+q*(c[2]-a[2]);
            rays[i*ny+j].emplace_back(nearbyint(h*1.e7)*1.e-7,ids[t]);
        }
    }
    priority_queue<Pair,vector<Pair>,greater<Pair>> flood;
    vector<bool> seen(n);
    vector<pair<double,double>> intervals;
    for(int k=0;k<n;k++) {
        auto &row=rays[k];
        sort(row.begin(),row.end(),[](Pair a,Pair b){return a.second!=b.second?a.second<b.second:a.first<b.first;});
        row.erase(unique(row.begin(),row.end()),row.end());
        intervals.clear();
        for(size_t j=1;j<row.size();j++)
            if(row[j-1].second==row[j].second) {
                intervals.emplace_back(row[j-1].first,row[j].first);
                j++;
            }
        if(!intervals.empty()) {
            sort(intervals.begin(),intervals.end());
            z[k]=intervals[0].first;
            double top=intervals[0].second;
            for(auto [a,b]:intervals) {
                if(a>top+.0001) {
                    if(a<z[k]+4.) gap[k]=a-top;
                    break;
                }
                top=max(top,b);
            }
        }
        if(intervals.empty() || k<ny || k>=n-ny || k%ny==ny-1) {
            seen[k]=true;
            flood.emplace(intervals.empty()?-INFINITY:-z[k],k);
        }
    }
    while(!flood.empty()) {
        auto [level,i]=flood.top(); flood.pop();
        for(int j:{i-ny,i+ny,i-1,i+1}) {
            if(j<0 || j>=n || seen[j] || (abs(j-i)==1 && i/ny!=j/ny)) continue;
            seen[j]=true;
            double h=max(level,-z[j]);
            pocket[j]=h+z[j];
            flood.emplace(h,j);
        }
    }
}
