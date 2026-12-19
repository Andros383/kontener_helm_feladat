A repo egy kubernetes konfigurációs házi feladathoz tartozik. Két szintű tesztalkalmazást valósít meg egy helm csomagban.

A dokumentáció a `documentation.pdf`-ben olvasható.

A `deploy.sh` elindítja az alkalmazást az a2pt9j névtérben.
# Applikáció felülnézete
Az applikáció három részből áll.

- A `python-backend` backendet szimulál, információt ad vissza magáról, és számításigényes műveletet valósít meg.
- Az `nginx-frontend` szolgálja ki a böngészőből elérhető HTLM oldalt, amivel a backend meghívható.
- A `load-generator` szimulálja a `python-backend` terhelését.

# Architectúra
A program architectúráját a következő kép is magyarázza.

<img width="401" height="336" alt="Névtelen diagram drawio" src="https://github.com/user-attachments/assets/49474799-9138-4229-a413-b5115f3ff5da" />

# Docker image létrehozása
A docker képfájlt építeni a `python-app` mappából, a következő paranncsal lehet:
```
docker build -t <image-name> .
```

# Kubernetes deployment
Az alkalmazás egyes részeit el lehet indítani kubernetes yaml fájlokkal is. Ehhez a helmmel le kell generáltatni a yaml fájlokat, majd azokat a megszokott módon lehet futtatni. Ez a generálás felhasználja a helmben megadott konfigurációs értékeket.
Például ha csak az alkalamzást szeretnénk futtatni terhelés nélkül:
```
helm template myrelease ./helm/webapp/ -n a2pt9j --output-dir ./rendered

cd rendered/a2pt9j/templates

kubectl create -n a2pt9j -f python-deployment.yaml
kubectl create -n a2pt9j -f python-service.yaml
kubectl create -n a2pt9j -f python-hpa.yaml
kubectl create -n a2pt9j -f nginx-configmap.yaml
kubectl create -n a2pt9j -f nginx-deployment.yaml
kubectl create -n a2pt9j -f nginx-service.yaml
```

# Fontosabb konfigurálható értékek

Az alkalmazást a helmen keresztül, a `./helm/webapp/values.yaml`-ben lehet konfigurálni. Fontosabb beállítások:

`python.port`: A python-backend által használt portszám.

`python.image.repository`, `python.image.tag`: A python-backend által használt container image.

`nginx.service.nodePort`: Az nginx-frontend által használt portszám.

A weboldal forráskódját a `helm/webapp/nginx-files/index.html`-ben lehet szerkeszteni.

### Load generator beállításai

`load-generator.config.requestInterval`: A kérések közötti idő másodpercben. 

`load-generator.config.computeDuration`: Egy számítás ideje másodpercben.

`load-generator.config.concurrentRequests`: Egyszerre történő kérések száma.

# Futtatás, frissítés, törlés helm-en keresztül
Az applikációt a `./deploy.sh` futtatásával lehet telepíteni, és frissíteni is. Ehhez lehet futtatóvá kell tenni a fájlt:
```
chmod +x ./deploy.sh
```
Ugyan ez elérhető a benne lévő parancs futtatásával:
```
helm upgrade --install webapp ./helm/webapp --namespace a2pt9j --create-namespace
```
Az applikáció törlése:
```
helm uninstall webapp -n a2pt9j
```

# Weboldal elérése saját böngészőből
Az eléréshez ssh tunnellel kell átirányítani a forgalmat. Ehhez tudni kell egy tetszőleges node belső címét, `nginx.service.nodePort` értékét, és a cluster címét.

Egy node belső címe a következő paranncsal lekérhető (`INTERNAL-IP` oszlop):
```
kubectl get nodes -owide
```

SSH tunnel létrehozása a 8080-as portra, kulcs használatával:
```
ssh -i ./kulcs.pem -L 8080:<node-internal-address>:<nginx.service.nodePort> <cluster-user>@<cluster-ip>
```
Így a böngészőben a `localhost:8080`-as címen elérhető lesz az oldal.


