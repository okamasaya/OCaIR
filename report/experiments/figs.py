import io,contextlib,numpy as np,matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
with contextlib.redirect_stdout(io.StringIO()):from boundary import *
B1,B2,B3='#257de0','#00a888','#f47230';INK='#222';MUT='#777'
plt.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','font.size':7.5,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#999','axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,'axes.linewidth':.6,'legend.frameon':False})
def save(n):plt.savefig(Path(__file__).resolve().parent.parent/'figs'/f'{n}.pdf',bbox_inches='tight',pad_inches=.03);plt.close()
O=np.array([any(c=='O' for c in R[i]['truth']) for i in pi]);tr=[c for r in R if len(r['parts'])==len(r['truth']) for c in r['truth']];isO=np.array([c=='O' for c in tr])
# 1 distance histogram
fig,a=plt.subplots(figsize=(3.35,2.25));b=np.arange(0,.32,.0075)
a.hist(d[good],b,density=True,color=B1,alpha=.85,label='correct candidate (n=%d)'%good.sum(),rwidth=.88);a.hist(d[isO],b,density=True,histtype='step',color=B3,lw=1.6,label='letter O read as a digit (n=%d)'%isO.sum())
mu,s=d[good].mean(),d[good].std();x_=np.linspace(0,.31,300);a.plot(x_,np.exp(-.5*((x_-mu)/s)**2)/s/np.sqrt(2*np.pi),color=INK,lw=.9,ls=':',label='normal, mean %.3f, SD %.3f'%(mu,s))
ym=a.get_ylim()[1]
for v,t,h in((.14,'fixed 0.14',.70),(mu+1.5*s,'1.5σ',.98),(mu+2*s,'2σ',.91),(mu+2.5*s,'2.5σ',.84)):a.plot([v,v],[0,ym*h],color=INK if t[0]!='f' else MUT,lw=.9,ls='-' if t[0]!='f' else '--');a.text(v+(-.003 if t[0]=='f' else .003),ym*h,t,ha='right' if t[0]=='f' else 'left',va='top',fontsize=6.5)
a.set_ylim(0,ym*1.42);a.legend(loc='upper left',fontsize=6,handlelength=1.4,borderaxespad=0);a.set_xlabel('distance to the best template');a.set_ylabel('density');save('dist')
# 2 trade-off
fig,a=plt.subplots(figsize=(3.35,2.35));G=np.arange(.08,.2101,.002)
for msk,c,l in((np.ones(len(R),bool),B1,'distance + margin'),(~rej,B2,'+ rule for letter O')):
    q=[(has&msk&(mg>=.035)&(dm<=t)) for t in G];a.plot([(z&~ok).sum() for z in q],[(z&ok).sum()/15 for z in q],color=c,lw=1.8,label=l)
    z=fixed&msk;a.plot((z&~ok).sum(),(z&ok).sum()/15,'o',mfc='white',mec=c,ms=6,mew=1.5,clip_on=False,zorder=5)
    for k in(1.5,2,2.5):
        A,_u=rule(k);A&=msk;X,Y=(A&~ok).sum(),(A&ok).sum()/15;a.plot(X,Y,'o',color=c,mec='white',ms=7,clip_on=False,zorder=6)
        if c==B1:a.annotate(f'{k}σ',(X,Y),(6,-9),textcoords='offset points',fontsize=6.5)
        else:a.annotate(f'{k}σ',(X,Y),(7,-3) if k==1.5 else (-4,7),textcoords='offset points',fontsize=6.5)
a.plot([],[],'o',mfc='white',mec=MUT,mew=1.5,ms=6,label='fixed limit 0.14')
a.set_xlim(-3,150);a.set_ylim(45,100);a.set_xlabel('wrongly confirmed items (of 2,400)');a.set_ylabel('correctly confirmed (% of 1,500)');a.grid(axis='y',color='#ddd',lw=.5);a.legend(loc='lower right',fontsize=6.5);save('trade')
# 3 per font
A,_u=rule(1.5);c1=per(A&~rej)[0]/nd*100;c0=per(fixed&~rej)[0]/nd*100;o=np.argsort(c1);fig,a=plt.subplots(figsize=(3.35,2.3))
for y,i in enumerate(o):a.plot([c0[i],c1[i]],[y,y],color='#bbb',lw=1.6,zorder=1);a.plot(c0[i],y,'o',mfc='white',mec=B2,mew=1.5,ms=5.5);a.plot(c1[i],y,'o',color=B2,ms=5.5,zorder=3)
a.set_yticks(range(N),[F[i] for i in o]);a.set_xlim(30,102);a.set_xlabel('correctly confirmed (% of 150 items per font)');a.grid(axis='x',color='#ddd',lw=.5)
a.plot([],[],'o',mfc='white',mec=B2,mew=1.5,ms=5.5,label='fixed 0.14');a.plot([],[],'o',color=B2,ms=5.5,label='1.5σ from the other fonts');a.legend(loc='lower center',bbox_to_anchor=(.4,1),ncol=2,fontsize=6.5);save('fonts')
print(F,nd,c0.round(1),c1.round(1))
# 4 speed
fig,a=plt.subplots(figsize=(3.35,1.35));L=['Python reference','NumPy, packed + batched','Rust, 640 bytes/glyph','Rust, 80 bytes/glyph'];V=[5.137,1.537,.182,.105]
a.barh(range(4),V,color=[MUT,MUT,B1,B1],height=.6);a.set_yticks(range(4),L);a.invert_yaxis();a.set_xlim(0,6.1);a.set_xlabel('median time for 273 decisions (ms)')
for i,v in enumerate(V):a.text(v+.07,i,f'{v:.2f}' if v>1 else f'{v:.3f}',va='center',fontsize=7)
save('speed')
