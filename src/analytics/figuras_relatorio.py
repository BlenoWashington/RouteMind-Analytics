"""
Figuras do relatório executivo (Etapa 11) a partir de data/processed/.

Gera em images/:
  fig10_pareto_ocorrencias.png, fig11_curva_abc.png,
  fig12_otd_cd_posicao.png, fig13_ishikawa_atrasos.png

Uso (na raiz do projeto):  python src/analytics/figuras_relatorio.py
Dados fictícios e simulados.
"""
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[2]
D = str(RAIZ / "data" / "processed") + "/"
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
TEAL="#13827A"; CINZA="#B8BEC7"; TXT="#2B2B3F"; SUAVE="#6B7280"; GRID="#E5E7EB"; AMB="#E0A100"; VERM="#D64545"
plt.rcParams.update({"font.family":"DejaVu Sans","axes.edgecolor":GRID,"axes.labelcolor":SUAVE,"xtick.color":SUAVE,"ytick.color":SUAVE,
 "axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.color":GRID,"axes.axisbelow":True,"font.size":11})
OUT = str(RAIZ / "images") + "/"
pct=matplotlib.ticker.PercentFormatter(1,decimals=0)
def rodape(fig): fig.text(0.99,0.01,"RouteMind Analytics · dados fictícios e simulados",ha="right",color=SUAVE,fontsize=9)
def titulo(ax,t,s=None):
    ax.set_title(t,loc="left",fontsize=15,fontweight="bold",color=TXT,pad=26 if s else 10)
    if s: ax.text(0,1.02,s,transform=ax.transAxes,color=SUAVE,fontsize=11)


# ---- dados (mesmas regras da view vw_entregas e do filtro do painel)

r=lambda f: pd.read_csv(D+f+".csv",sep=";",encoding="utf-8-sig")
e,p,v,c,reg,cd,oc,it=[r(x) for x in "entregas pedidos viagens clientes regioes centros_distribuicao ocorrencias itens_pedido".split()]
df=(e.merge(p,on="id_pedido").merge(v[["id_viagem","id_cd","data_viagem","saida_realizada"]],on="id_viagem",suffixes=("_ped",""))
     .merge(c[["id_cliente","id_regiao","segmento","nome_fantasia","cidade","uf"]],on="id_cliente")
     .merge(reg[["id_regiao","nome_regiao"]],on="id_regiao").merge(cd[["id_cd","nome_cd"]],on="id_cd"))
df["dp"]=pd.to_datetime(df.data_prometida)
df=df[(df.dp>="2024-12-01")&(df.dp<="2026-11-30")]
cheg=pd.to_datetime(df.data_hora_chegada); prom=pd.to_datetime(df.data_prometida)
df["otd"]=((df.status_entrega.isin(["Entregue","Parcial"]))&(cheg.dt.normalize()<=prom)).astype(int)
df["pos"]=pd.cut(df.sequencia_parada,[0,2,4,99],labels=["1ª-2ª","3ª-4ª","5ª+"])
df["dist"]=pd.cut(df.distancia_cd_km,[0,50,100,200,500,5000],labels=["<50","50-100","100-200","200-500",">500"])
# ocorrencias
o=oc[oc.id_entrega.isin(df.id_entrega)]
t=o.tipo_ocorrencia.value_counts(); print(len(o)); print(pd.DataFrame({"n":t,"pct":(t/t.sum()).round(3),"acum":(t.cumsum()/t.sum()).round(3)}))
# ABC
cx=it.groupby("id_pedido").quantidade.sum().rename("cx")
dd=df.merge(cx,on="id_pedido")
cl=dd.groupby(["id_cliente","nome_fantasia","segmento","uf"]).agg(cx=("cx","sum"),otd=("otd","mean"),n=("otd","size")).reset_index().sort_values("cx",ascending=False)
cl["acum"]=cl.cx.cumsum()/cl.cx.sum(); cl["prev"]=cl.acum-cl.cx/cl.cx.sum()
cl["classe"]=np.where(cl.prev<0.8,"A",np.where(cl.prev<0.95,"B","C"))
# otd weighted by deliveries per class
dd2=dd.merge(cl[["id_cliente","classe"]]); print(dd2.groupby("classe").otd.mean().round(3))


# ---- 10 Pareto

nomes=[x.replace("Fora da janela de recebimento","Fora da janela\nde recebimento").replace("Endereço incorreto","Endereço\nincorreto").replace("Cliente ausente","Cliente\nausente").replace("Quebra do veículo","Quebra do\nveículo") for x in t.index]
ac=t.cumsum()/t.sum()
fig,ax=plt.subplots(figsize=(11,6)); cores=[TEAL if a<=0.75 or i==0 else CINZA for i,a in enumerate(ac)]
cores=[TEAL,TEAL]+[CINZA]*(len(t)-2)
ax.bar(nomes,t.values,color=cores,width=0.65)
for i,vv in enumerate(t.values): ax.text(i,vv+60,f"{vv:,}".replace(",","."),ha="center",color=TXT,fontsize=10)
ax.set_ylabel("Ocorrências"); ax2=ax.twinx(); ax2.plot(nomes,ac.values,color=TXT,marker="o",lw=2)
ax2.set_ylim(0,1.05); ax2.yaxis.set_major_formatter(pct); ax2.grid(False); ax2.spines["right"].set_visible(True)
ax2.axhline(0.8,ls="--",color=SUAVE,lw=1); 
for i,a in enumerate(ac.values): ax2.text(i,a+0.035,f"{a:.0%}",ha="center",color=TXT,fontsize=9)
titulo(ax,"Pareto das ocorrências","Dois tipos respondem por 73% de todas as ocorrências (linha = % acumulado; tracejado = 80%)")
fig.tight_layout(rect=(0,0.03,1,1)); rodape(fig); fig.savefig(OUT+"fig10_pareto_ocorrencias.png",dpi=130); plt.close()

# 11 Curva ABC
n=len(cl); x=np.arange(1,n+1)/n; y=cl.acum.values
fig,ax=plt.subplots(figsize=(11,6))
nA=(cl.classe=="A").sum(); nB=(cl.classe=="B").sum()
ax.fill_between(x[:nA],0,y[:nA],color=TEAL,alpha=.25,step=None); ax.fill_between(x[nA-1:nA+nB],0,y[nA-1:nA+nB],color=AMB,alpha=.2); ax.fill_between(x[nA+nB-1:],0,y[nA+nB-1:],color=CINZA,alpha=.35)
ax.plot(np.r_[0,x],np.r_[0,y],color=TEAL,lw=2.5); ax.plot([0,1],[0,1],ls=":",color=SUAVE,lw=1)
ax.plot([nA/n,nA/n],[0,y[nA-1]],ls="--",color=TXT,lw=1); ax.plot([0,nA/n],[y[nA-1]]*2,ls="--",color=TXT,lw=1)
ax.annotate(f"{nA} clientes ({nA/n:.0%} da carteira)\nconcentram {y[nA-1]:.0%} do volume",xy=(nA/n,y[nA-1]),xytext=(nA/n+0.08,0.55),color=TXT,fontsize=11,arrowprops=dict(arrowstyle="->",color=TXT))
for lbl,xm,cor in [("A",nA/2/n,TEAL),("B",(nA+nB/2)/n,"#9A7400"),("C",(nA+nB+(n-nA-nB)/2)/n,SUAVE)]: ax.text(xm,0.06,f"Classe {lbl}",ha="center",color=cor,fontweight="bold")
ax.set_xlim(0,1); ax.set_ylim(0,1.02); ax.xaxis.set_major_formatter(pct); ax.yaxis.set_major_formatter(pct)
ax.set_xlabel("% dos clientes (do maior para o menor volume)"); ax.set_ylabel("% acumulado do volume (caixas)")
titulo(ax,"Curva ABC dos clientes","A: até 80% do volume · B: de 80% a 95% · C: os 5% finais")
fig.tight_layout(rect=(0,0.03,1,1)); rodape(fig); fig.savefig(OUT+"fig11_curva_abc.png",dpi=130); plt.close()

# 12 OTD por CD e posição
tb=pd.crosstab(df.nome_cd,df.pos,values=df.otd,aggfunc="mean").loc[["CD Cajamar","CD São José dos Pinhais","CD Contagem"]]
fig,ax=plt.subplots(figsize=(11,6)); w=0.26; xs=np.arange(len(tb))
for j,(col,cor) in enumerate(zip(tb.columns,["#7FC4BD",TEAL,"#0B4F4A"])):
    b=ax.bar(xs+(j-1)*w,tb[col],w*0.92,color=cor,label=f"Parada {col}")
    for xi,vv in zip(xs+(j-1)*w,tb[col]): ax.text(xi,vv+0.015,f"{vv:.0%}",ha="center",fontsize=10,color=TXT)
ax.axhline(0.9,ls="--",color=VERM,lw=1.2); ax.text(2.45,0.91,"meta 90%",color=VERM,ha="right",fontsize=10)
ax.set_xticks(xs,tb.index); ax.yaxis.set_major_formatter(pct); ax.set_ylim(0,1.08); ax.legend(frameon=False,loc="upper right",ncol=3,bbox_to_anchor=(1,1.0))
titulo(ax,"OTD por CD e posição da parada na rota","Quanto mais tarde a parada, menor o OTD, em todos os CDs; em Contagem nem as primeiras paradas batem a meta")
fig.tight_layout(rect=(0,0.03,1,1)); rodape(fig); fig.savefig(OUT+"fig12_otd_cd_posicao.png",dpi=130); plt.close()

# ---- 13 Ishikawa
fig,ax=plt.subplots(figsize=(14,7.6)); fig.subplots_adjust(0.01,0.04,0.99,0.9); ax.set_xlim(-0.3,14); ax.set_ylim(0,7.2); ax.axis("off"); ax.grid(False)
ax.annotate("",xy=(11.2,3.6),xytext=(0.6,3.6),arrowprops=dict(arrowstyle="-|>",lw=3,color=TXT,mutation_scale=25))
ax.add_patch(FancyBboxPatch((11.3,2.85),2.5,1.5,boxstyle="round,pad=0.05,rounding_size=0.15",fc=VERM,ec="none"))
ax.text(12.55,3.6,"OTD de 77,7%\n(meta: 90%)\n8.539 entregas\natrasadas",ha="center",va="center",color="white",fontsize=11.5,fontweight="bold")
cats=[("Método",["Rotas longas: da 5ª parada em\ndiante o OTD cai para 56%","Fora da janela de recebimento:\n57% das ocorrências"],2.0,"top"),
      ("Meio ambiente",["Trânsito: 16% das ocorrências","Distâncias acima de 200 km:\nOTD de 66% a 68%"],5.2,"top"),
      ("Medida",["Prazo prometido não acompanha\na distância de Contagem","Meta de OTD sem\nacompanhamento por CD"],8.4,"top"),
      ("Mão de obra",["Saída do CD com mais de\n60 min de atraso: OTD 72%","Sem confirmação prévia com o\ncliente: ausente em 7% dos casos"],2.0,"bot"),
      ("Máquina",["Quebra de veículo: 99 casos","Veículos com 3 a 4 anos:\ntaxa de atraso de 27% a 29%"],5.2,"bot"),
      ("Material",["Avaria da carga: 11%\ndas ocorrências","Endereço incorreto\nno cadastro: 232 casos"],8.4,"bot")]
for nome,causas,x,pos in cats:
    ytop=6.7 if pos=="top" else 0.5; dx=1.3
    ax.plot([x,x+dx],[ytop,3.6],color=TEAL,lw=2.2)
    ax.text(x-0.05,ytop+(0.18 if pos=="top" else -0.18),nome,ha="center",va="bottom" if pos=="top" else "top",fontsize=13,fontweight="bold",color=TEAL)
    for k,c in enumerate(causas):
        f=0.3+0.37*k; yy=ytop+(3.6-ytop)*f; xx=x+dx*f
        ax.plot([xx-0.35,xx],[yy,yy],color=SUAVE,lw=1)
        ax.text(xx-0.4,yy,c,ha="right",va="center",fontsize=9.6,color=TXT)
fig.text(0.02,0.965,"Diagrama de Ishikawa: por que as entregas atrasam?",fontsize=15,fontweight="bold",color=TXT,va="top"); fig.text(0.02,0.925,"Causas agrupadas nos 6M, cada uma com a evidência encontrada nos dados",fontsize=11,color=SUAVE,va="top")
rodape(fig); fig.savefig(OUT+"fig13_ishikawa_atrasos.png",dpi=130); plt.close()
