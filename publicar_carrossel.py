# Publica no Instagram um carrossel do Drive (03 REELS PRONTOS > CARROSSEIS > C0xx_AAAA-MM-DD_cor_tema/ com 01.jpg... e legenda.txt). Usa a config do publicar.py.
import json,os,re,time
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
import publicar as P
DRY=os.environ.get("DRY_RUN","") in ("1","true","True")
ALVO=os.environ.get("CARROSSEL","").strip().upper()
SEM_MUSICA=os.environ.get("SEM_MUSICA","")=="1"
ST="carrosseis_publicados.json"
RX=re.compile(r"^(C\d{3})_(\d{4}-\d{2}-\d{2})_")
D=P.DRIVE
def listar(s,q):
 out,t=[],None
 while 1:
  p={"q":q,"fields":"nextPageToken,files(id,name,mimeType)","pageSize":200,"supportsAllDrives":"true","includeItemsFromAllDrives":"true"}
  if t:p["pageToken"]=t
  j=P.check(s.get(D+"/files",params=p,timeout=60),"Listar Drive").json()
  out+=j.get("files",[]);t=j.get("nextPageToken")
  if not t:return out
def baixar(s,fid):
 return P.check(s.get("%s/files/%s"%(D,fid),params={"alt":"media"},timeout=120),"Baixar arquivo").content
def esperar(cid,nome):
 for _ in range(60):
  r=P.check(requests.get("%s/%s"%(P.GRAPH,cid),headers=P.AUTH,params={"fields":"status_code,status"},timeout=60),"Consultar status")
  st=r.json().get("status_code","")
  if st=="FINISHED":return
  if st in("ERROR","EXPIRED"):P.fail("Instagram recusou %s: %s"%(nome,r.text[:400]))
  time.sleep(5)
 P.fail("Instagram nao terminou de processar %s."%nome)
def main():
 s=P.drive_session()
 c=[]
 for f in listar(s,"mimeType = 'application/vnd.google-apps.folder' and name contains 'C0' and trashed = false"):
  m=RX.match(f["name"])
  if m:c.append((m.group(1),m.group(2),f))
 if ALVO:e=[x for x in c if x[0]==ALVO];rot=ALVO
 else:
  # Por data: so a serie do calendario (C001-C089). Noticias (C090+) saem pela fila.py.
  h=datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d");e=[x for x in c if x[1]==h and int(x[0][1:])<90];rot="hoje "+h
 if not e:print("Nenhum carrossel para %s."%rot);return
 if len(e)>1:P.fail("Mais de um carrossel para %s: %s"%(rot,[x[2]["name"] for x in e]))
 code,_,pasta=e[0];print("Carrossel: "+pasta["name"])
 state=json.load(open(ST,encoding="utf-8")) if os.path.exists(ST) else {}
 if code in state and not DRY:print("%s ja publicado (%s)."%(code,state[code].get("permalink","")));return
 arq=listar(s,"'%s' in parents and trashed = false"%pasta["id"])
 imgs=sorted([a for a in arq if re.match(r"^\d{2}\.jpe?g$",a["name"],re.I)],key=lambda a:a["name"])
 leg=[a for a in arq if a["name"].lower()=="legenda.txt"]
 if not 2<=len(imgs)<=10:P.fail("Precisa de 2 a 10 imagens; achei %d."%len(imgs))
 if not leg:P.fail("Falta legenda.txt.")
 cap=baixar(s,leg[0]["id"]).decode("utf-8").strip()
 print("%d imagens, legenda %d caracteres."%(len(imgs),len(cap)))
 tag="tmp-%s-%d"%(code.lower(),int(time.time()))
 rel=P.check(requests.post(P.GH_API+"/releases",headers=P.GH_AUTH,json={"tag_name":tag,"name":tag,"prerelease":True,"body":"Temporario do carrossel."},timeout=60),"Criar anexo temporario").json()
 try:
  urls=[]
  for a in imgs:
   x=P.check(requests.post("https://uploads.github.com/repos/%s/releases/%s/assets"%(P.GH_REPO,rel["id"]),headers=dict(P.GH_AUTH,**{"Content-Type":"image/jpeg"}),params={"name":"%s-%s"%(code,a["name"])},data=baixar(s,a["id"]),timeout=300),"Enviar imagem").json()
   urls.append(x["browser_download_url"])
  fil=[]
  for i,u in enumerate(urls,1):
   fil.append(P.check(requests.post("%s/%s/media"%(P.GRAPH,P.IG_USER_ID),headers=P.AUTH,data={"image_url":u,"is_carousel_item":"true"},timeout=60),"Criar item %d"%i).json()["id"])
  for i,cid in enumerate(fil,1):esperar(cid,"o slide %d"%i)
  print("Slides prontos.")
  base={"media_type":"CAROUSEL","children":",".join(fil),"caption":cap}
  cont=None
  if not SEM_MUSICA and hasattr(P,"escolher_musica"):
   try:
    mu=P.escolher_musica("R%03d"%int(code[1:]))
    r=requests.post("%s/%s/media"%(P.GRAPH,P.IG_USER_ID),headers=P.AUTH,data=dict(base,audio_configuration=json.dumps({"audio_id":mu["audio_id"]})),timeout=60)
    if r.ok:cont=r.json()["id"];print("Com musica: "+mu.get("nome",""))
    else:print("Meta recusou musica no carrossel; sigo sem.")
   except Exception as ex:print("Musica nao usada (%s)."%ex)
  if not cont:cont=P.check(requests.post("%s/%s/media"%(P.GRAPH,P.IG_USER_ID),headers=P.AUTH,data=base,timeout=60),"Criar carrossel").json()["id"]
  esperar(cont,"o carrossel")
  if DRY:print("TESTE OK (dry-run): nada publicado.");return
  mid=P.check(requests.post("%s/%s/media_publish"%(P.GRAPH,P.IG_USER_ID),headers=P.AUTH,data={"creation_id":cont},timeout=120),"Publicar").json()["id"]
  pr=requests.get("%s/%s"%(P.GRAPH,mid),headers=P.AUTH,params={"fields":"permalink"},timeout=60)
  link=pr.json().get("permalink","") if pr.ok else ""
  state[code]={"media_id":mid,"permalink":link,"pasta":pasta["name"],"publicado_em":datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(timespec="seconds")}
  json.dump(state,open(ST,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
  print("PUBLICADO: %s %s"%(code,link))
 finally:
  requests.delete("%s/releases/%s"%(P.GH_API,rel["id"]),headers=P.GH_AUTH,timeout=60)
  requests.delete("%s/git/refs/tags/%s"%(P.GH_API,tag),headers=P.GH_AUTH,timeout=60)
if __name__=="__main__":main()
