// Deterministic two-signal-layer path search. Fabdesk applies and verifies these paths.
#include <iostream>
#include <queue>
#include <cmath>
#include <vector>
#include <algorithm>
#include <string>
using namespace std;
const int S=8,W=140*S+1,H=106*S+1,L=W*H,N=2*L;
int owner[N],vr[L],cost[N],prevpos[N],seen[N],id,netcount,turn;
bool forbid[L];
int X(int a){return a%W;} int Y(int a){return a%L/W;}
int pos(double x,double y,int z){return lround(x*S)+W*lround(y*S)+L*z;}
void mark(int &v,int n){if(!v||v==n)v=n;else v=-1;}
void stamp(int n,int side,double x,double y,double w,double h,double rad,bool hard){
 double rx=w*.5-rad,ry=h*.5-rad;
 for(int j=max(0,int((y-h/2-.8)*S));j<=min(H-1,int((y+h/2+.8)*S));j++)
 for(int i=max(0,int((x-w/2-.8)*S));i<=min(W-1,int((x+w/2+.8)*S));i++){
  double dx=max(0.,abs(double(i)/S-x)-rx),dy=max(0.,abs(double(j)/S-y)-ry);
  double d=sqrt(dx*dx+dy*dy)-rad;
  int k=j*W+i;
  if(d<.375){if(side!=1)mark(owner[k],n);if(side!=0)mark(owner[k+L],n);}
  if(d<.63){mark(vr[k],n);if(hard)forbid[k]=true;}
 }
}
void track(int n,int side,double a,double b,double x,double y,double w){
 int m=max(1,int(ceil(hypot(x-a,y-b)*10)));
 for(int j=0;j<=m;j++)stamp(n,side,a+(x-a)*j/m,b+(y-b)*j/m,w,w,w/2,false);
 cout<<"T "<<n<<" "<<side<<" "<<a<<" "<<b<<" "<<x<<" "<<y<<" "<<w<<"\n";
}
void via(int n,double x,double y,double size){
 stamp(n,2,x,y,size,size,size/2,true);
 cout<<"V "<<n<<" "<<x<<" "<<y<<" "<<size<<"\n";
}
struct Q{int est,g,p;bool operator<(Q const& b)const{return est!=b.est?est>b.est:g!=b.g?g<b.g:p>b.p;}};
bool search(int n,int st,int ss,int goal,int gs,bool plane){
 turn++; priority_queue<Q> q;
 auto add=[&](int p,int g,int src){
  if(seen[p]==-turn || (seen[p]==turn&&cost[p]<=g))return;
  int dx=abs(X(p)-X(goal)),dy=abs(Y(p)-Y(goal));
  int heur=plane?0:10*max(dx,dy)+4*min(dx,dy)+((gs!=2&&gs!=p/L)?270:0);
  seen[p]=turn;cost[p]=g;prevpos[p]=src;q.push({g+heur*13/10,g,p});
 };
 for(int z=0;z<2;z++)if(ss==z||ss==2)add(st%L+z*L,0,-1);
 int dest=-1;
 int budget=360000; while(!q.empty() && --budget>0){
  auto a=q.top();q.pop();int p=a.p,k=p%L;
  if(cost[p]!=a.g || seen[p]==-turn)continue;seen[p]=-turn;
  bool v=!forbid[k]&&(!vr[k]||vr[k]==n);
  if(plane?v:(k==goal%L&&(gs==2||p/L==gs))){dest=p;break;}
  if(v&&!plane)add(p>=L?k:p+L,a.g+310,p);
  int dr=prevpos[p]<0?0:p-prevpos[p];
  for(int t:{1,-1,W,-W,1+W,1-W,-1+W,-1-W}){
   int u=p+t;if(owner[u]&&owner[u]!=n)continue;
   int bend=dr&&dr!=t&&abs(dr)!=L?37:0;
   add(u,a.g+((abs(t)==1||abs(t)==W)?10:14)+bend,p);
  }
 }
 if(dest<0)return false;
 auto x=[](int a){return X(a)/double(S);};auto y=[](int a){return Y(a)/double(S);};
 if(plane)via(n,x(dest),y(dest),.7);
 for(int r=dest;prevpos[r]>=0;){
  int u=prevpos[r],d=r-u;
  if(abs(d)==L)via(n,x(r),y(r),.7);
  else{
   while(prevpos[u]>=0&&u-prevpos[u]==d)u=prevpos[u];
   track(n,r/L,x(r),y(r),x(u),y(u),.22);
  }
  r=u;
 }
 return true;
}
int main(){
 for(int i=0;i<L;i++){
 int d=min({X(i),Y(i),W-1-X(i),H-1-Y(i)});
 if(d<7)owner[i]=owner[i+L]=-1;
 if(d<9)forbid[i]=true;
 }
 int step=0;char op;int n,z,l;double a,b,x,y,w;
 while(cin>>op>>n>>z>>a>>b>>x>>y>>w){
  if(op=='H')for(int k=0;k<L;k++){
   if(abs(X(k)/double(S)-a)<x/2&&abs(Y(k)/double(S)-b)<y/2)forbid[k]=true;
  }
  if(op=='O')stamp(n,z,a,b,x,y,w,true);
  if(op=='T')track(n,z,a,b,x,y,w);
  if(op=='V')via(n,a,b,w);
  if(op=='R'||op=='P')if(++step>0)if(!search(n,pos(a,b,0),z,pos(x,y,0),int(w),op=='P'))cerr<<"FAILED "<<n<<" "<<step-1<<" "<<a<<","<<b<<" -> "<<x<<","<<y<<"\n";
 }
}
