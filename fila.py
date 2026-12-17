# Fila de carrosseis de noticia: publica o proximo C09x (numero >= 90) ainda nao publicado.
# So entra na pasta CARROSSEIS o que ja foi aprovado.
import json,os,re
import publicar as P
import publicar_carrossel as C
def main():
 s=P.drive_session()
 st=json.load(open(C.ST,encoding="utf-8")) if os.path.exists(C.ST) else {}
 cods=[]
 for f in C.listar(s,"mimeType = 'application/vnd.google-apps.folder' and name contains 'C0' and trashed = false"):
  m=C.RX.match(f["name"])
  if m and int(m.group(1)[1:])>=90 and m.group(1) not in st:cods.append(m.group(1))
 if not cods:print("Fila vazia. Nada a fazer.");return
 C.ALVO=sorted(cods)[0];print("Proximo da fila: "+C.ALVO)
 C.main()
if __name__=="__main__":main()
