# 7. Espaces et éléments Fabric

Ce guide met en place la partie Fabric : capacité, espaces de travail, identités, connexions et mirroring, puis
déploie les éléments du dossier `workspaces/amazingzone` dans votre espace. L'ordre compte : les connexions et la
base mirrorée doivent exister avant le déploiement, car les éléments y font référence par leur identifiant.

## 7.1 Capacité

| Option | Quand la choisir |
|---|---|
| Capacité d'évaluation (Trial) | Si votre locataire y a droit : 60 jours, équivalent F64, gratuite. Activez-la depuis le portail Fabric (Gestionnaire de compte > Démarrer l'essai). |
| Capacité F2 ou plus | Ressource Azure `Microsoft.Fabric/capacities`, dans la région du lab (France Central). La F2 suffit pour les volumes du lab, au prix de temps d'exécution plus longs quand le job dbt et un notebook Spark tournent en même temps. Suspendez-la en dehors des séances (guide 9). |

Dans le lab de l'auteur, l'espace de développement est sur une capacité d'évaluation et l'espace du mirroring sur
une F2. La capacité de l'espace du mirroring, qui reçoit aussi le lien Dataverse, doit être dans la même zone
géographique que l'environnement Dataverse (guide 6).

## 7.2 Espaces de travail

| Espace | Rôle | Git |
|---|---|---|
| `AmazingZone - Dev - <prénom>` | Espace de développement de la plateforme : tous les éléments du dépôt | Oui, dossier `workspaces/amazingzone` |
| `AmazingZone - Mirroring` | Base mirrorée `amazingdb` et lien Fabric Dataverse (guide 6), isolés dans un espace stable pour que leurs droits et leur consommation se lisent à part (chapitre 4) | Non |

Pour chacun des deux espaces :

1. Créez l'espace et affectez-le à la capacité.
2. **Gérer l'accès** : ajoutez `dp-equipedata` avec le rôle Membre, et `SP-Fabric-AmazingZone` avec le rôle
   Membre ou Administrateur (le déploiement par fabric-cicd l'exige).
3. Paramètres de l'espace > **Identité de l'espace de travail** > + Identité de l'espace de travail. Notez son ID
   d'application : il sert au mirroring (espace Mirroring). Le lien Dataverse passe, lui, par le principal de
   service (guide 6).

Pour l'espace de développement seulement :

4. Donnez à son identité le rôle **Contributeur** sur l'espace lui-même : l'activité dbt du pipeline
   « Orchestration - Transformation » l'utilise.
5. Paramètres de l'espace > Ingénierie des données/science > Spark : le profil `writeHeavy` (V-Order désactivé)
   est celui des nouveaux espaces ; le lab le conserve, le chapitre 5 explique pourquoi.

Facultatif, pour la gouvernance (chapitre 3) : Portail d'administration > **Domaines** > créez le domaine
`Commerce`, administré par `dp-equipedata`, et rattachez-y les deux espaces.

## 7.3 Connexions

Fabric > Paramètres > **Gérer les connexions et les passerelles** > Nouveau. Créez les connexions ci-dessous, puis,
pour chacune, **Gérer les utilisateurs** : ajoutez `SP-Fabric-AmazingZone` et `dp-equipedata` avec le rôle
Utilisateur. Une connexion non partagée avec le principal de service fait échouer les exécutions qu'il porte et
les mises à jour de définition par API.

Relevez l'identifiant de chaque connexion (Paramètres de la connexion > ID de connexion) et reportez-le dans `.env`.

| Connexion | Type | Paramètres | Authentification | Utilisée par | Variable `.env` |
|---|---|---|---|---|---|
| `PostgreSQL - WMS` | Passerelle locale `WMSgateway`, PostgreSQL | Serveur `10.0.0.4`, base `postgres`, chiffrement non requis (trafic interne au réseau virtuel) | Basique : utilisateur `fabric_ingestion`, mot de passe lu par la référence `kv-amazingzone-lab`, secret `wms-postgresql-fabric-ingestion` | Copy Job « Ingestion - WMS » | `CONNEXION_POSTGRESQL_WMS` |
| `Copy job - SP AmazingZone` | Copy job | | Principal de service (ID locataire, ID client, secret) | Activité Copy job d'« Orchestration - Ingestion » | `CONNEXION_COPYJOB_SP` |
| `Pipeline - SP AmazingZone` | Pipelines de données Fabric | | Principal de service | Activité Invoke pipeline (Ingestion → Transformation) | `CONNEXION_PIPELINE_SP` |
| `dbt job - SP AmazingZone` | Job dbt | | Principal de service | Activité dbt d'« Orchestration - Transformation » | `CONNEXION_DBT_SP` |
| `Modèle sémantique - SP AmazingZone` | Modèles sémantiques Power BI | | Principal de service | Activité d'actualisation du modèle « Ventes et logistique » | `CONNEXION_MODELE_SEMANTIQUE_SP` |
| `Key Vault - SP AmazingZone` | Web v2 | URL de base `https://<coffre>.vault.azure.net/`, audience `https://vault.azure.net` | Principal de service avec certificat, lu par la référence `kv-amazingzone-lab` (certificat `cert-sp-fabric-sharepoint`) | Activité Web « Cle API meteo » | `CONNEXION_KEYVAULT_SP` |
| `SharePoint - Finance (SP AmazingZone)` | Web | URL du site `https://<locataire>.sharepoint.com/sites/Finance` | Principal de service avec certificat, par la référence `kv-amazingzone-lab`. Créez-la avec **Ignorer le test de connexion** : le test échoue alors que la connexion fonctionne | Dataflow « Ingestion - Referentiels Excel », table `Budget` du modèle « Ventes et logistique » | liée à la main (section 7.6) ; `CONNEXION_SHAREPOINT_FINANCE` pour le déploiement continu (guide 11) |
| `Event Hub - Journaux du site (fabric-listen)` | Azure Event Hubs | Espace de noms `<espace de noms>.servicebus.windows.net`, Event Hub `weblogs` | Clé d'accès partagé : stratégie `fabric-listen` et sa clé primaire | Eventstream « Flux - Journaux du site » | `CONNEXION_EVENTHUB_JOURNAUX` |
| `SQL - NopCommerce (identité AmazingZone - Mirroring)` | Azure SQL Database | Serveur `<serveur>.database.windows.net`, base `amazingdb` | Identité de l'espace de travail | Mirroring (section 7.4) | |
| `SQL - NopCommerce` (facultatif) | Azure SQL Database | Même serveur et base | Principal de service | Copy Job archivé « Ingestion - NopCommerce » | `CONNEXION_SQL_NOPCOMMERCE_SP` |

La clé primaire de `fabric-listen` se lit dans le portail Azure (Event Hub `weblogs` > Stratégies d'accès partagé)
ou par `az eventhubs eventhub authorization-rule keys list -g RG_AmazingZone --namespace-name <espace de noms> --eventhub-name weblogs -n fabric-listen --query primaryKey -o tsv`.

Si vous ne déployez pas les éléments archivés, donnez à `CONNEXION_SQL_NOPCOMMERCE_SP` la valeur
`00000000-0000-0000-0000-000000000000` : le fichier de paramètres exige que la variable existe.

## 7.4 Mirroring de la base du site

### Utilisateur de l'identité de l'espace dans amazingdb

Connecté à `amazingdb` avec un compte membre de `dp-equipedata`, créez l'utilisateur de l'identité de l'espace
« AmazingZone - Mirroring » à partir de son ID d'application (section 7.2), puis accordez les droits que le
mirroring exige :

```sql
DECLARE @sid NVARCHAR(100) = CONVERT(NVARCHAR(100),
        CONVERT(VARBINARY(16), CAST('<ID d''application de l''identité de l''espace>' AS UNIQUEIDENTIFIER)), 1);
EXEC ('CREATE USER [AmazingZone - Mirroring] WITH SID = ' + @sid + ', TYPE = E');

GRANT SELECT, ALTER ANY EXTERNAL MIRROR, VIEW DATABASE PERFORMANCE STATE, VIEW DATABASE SECURITY STATE
   TO [AmazingZone - Mirroring];
```

Si l'identité du serveur SQL a le rôle *Directory Readers*, `CREATE USER [AmazingZone - Mirroring] FROM EXTERNAL
PROVIDER` suffit.

### Base mirrorée

Dans l'espace « AmazingZone - Mirroring » : Nouvel élément > **Base de données Azure SQL mise en miroir** :

1. Connexion : `SQL - NopCommerce (identité AmazingZone - Mirroring)`.
2. Désactivez **Mettre en miroir toutes les données** et la mise en miroir automatique des futures tables, puis
   sélectionnez : `Customer`, `Order`, `OrderItem`, `Product`, `Category`, `ProductWarehouseInventory` et
   `Product_Category_Mapping`. Une base nopCommerce compte plus d'une centaine de tables techniques sans intérêt
   analytique ; le chapitre 4 justifie la sélection.
3. Nommez la base mirrorée `amazingdb`, créez-la et attendez l'état **En cours d'exécution** pour les sept tables
   (cinq minutes environ).

Relevez dans l'URL de la base mirrorée (`/groups/<espace>/mirroreddatabases/<id>`) les deux identifiants et
reportez-les dans `.env` : `FABRIC_ESPACE_MIRRORING_ID` et `MIRRORING_AMAZINGDB_ID`. Ils servent aux raccourcis
`ecommerce` du Lakehouse.

À ce stade, la base ne contient que les données d'exemple de nopCommerce ; les commandes générées au guide 8
seront répliquées au fil de l'eau.

## 7.5 Déployer les éléments

Le script `installation/deployer_fabric.py` publie les éléments du dépôt dans votre espace avec
[fabric-cicd](https://microsoft.github.io/fabric-cicd/), la bibliothèque de déploiement de Microsoft. Le fichier
`workspaces/amazingzone/parameter.yml` y remplace les identifiants de l'environnement de l'auteur :

- les références entre éléments du dépôt (Lakehouse par défaut des notebooks, Warehouse du modèle sémantique,
  base KQL, point de terminaison SQL, tableau de bord surveillé par l'alerte) sont résolues vers les éléments
  déployés dans votre espace ;
- les connexions, la base mirrorée et l'hôte SharePoint sont lus dans vos variables d'environnement.

Avant de déployer, renseignez le périmètre de sécurité des entrepôts dans
`workspaces/amazingzone/3 - Transformation/Silver et Gold - Nettoyage et modèle en étoile.DataBuildToolJob/Code/dbt/seeds/securite_entrepot.csv` :
une ligne par utilisateur et par entrepôt autorisé (`WH1` à `WH4`, `?` pour le membre inconnu), avec des UPN qui
existent dans votre locataire ; à défaut de mieux, votre propre compte sur les cinq codes. Le job dbt ajoute ces
utilisateurs au rôle `lecteurs_gold` du Warehouse en fin d'exécution : un UPN inconnu du locataire le fait échouer
(*Principal '…' not found during implicit user creation*, erreur 37580), et avec lui le pipeline de transformation.
Le guide 10 détaille cette sécurité.

```bash
pip install fabric-cicd azure-identity
set -a; . ./.env; set +a
python installation/deployer_fabric.py --espace <ID de l'espace AmazingZone - Dev - prénom>
```

Le script publie les éléments dans l'ordre des dépendances (stockage, puis ingestion, transformation, restitution
et temps réel) et recrée les dossiers de l'espace. Les éléments du dossier « 9 - Archives » ne sont publiés
qu'avec `--avec-archives`.

| Dossier | Éléments déployés |
|---|---|
| 1 - Ingestion | Copy Job `Ingestion - WMS`, Dataflow `Ingestion - Referentiels Excel`, notebooks `Ingestion - Météo` et `Ingestion - Météo historique`, pipeline `Orchestration - Ingestion` |
| 2 - Stockage | Lakehouse `AmazingZoneLK` (schémas activés, raccourcis `ecommerce`), Warehouse `AmazingZoneWH` (projet SQL : schémas, tables, procédure `tech.ingestWMS`, objets de sécurité du schéma `securite`), Eventhouse `AmazingZoneEH` et sa base KQL (tables brutes `logsweb` et `wms_events`, tables typées `wms_evenements`, `journaux_http` et `requetes_visiteurs` alimentées par des stratégies de mise à jour, vues matérialisées, fonctions, stratégies de rétention et de cache) |
| 3 - Transformation | Job dbt `Silver et Gold - Nettoyage et modèle en étoile`, notebooks `Bronze - Synchronisation SQL` et `Variante - Silver en vues matérialisées`, pipeline `Orchestration - Transformation` |
| 4 - Restitution | Modèles sémantiques `Ventes et logistique` et `Analyse des journaux du site`, rapport `Pilotage des ventes et de la logistique`, API GraphQL `API_Stock_disponible`, fonctions de données `Saisie - Objectifs de vente` et `Service - Stock disponible` |
| 5 - Temps réel | Eventstreams `Flux - Journaux du site` et `Flux - Événements WMS`, ensemble de requêtes `Requêtes - Exploration KQL` (six onglets), tableaux de bord `Tableau de bord - Journaux du site` et `Tableau de bord - Suivi des entrepôts`, Activator `Alerte - Disponibilité du site` et `Alerte - Activité des entrepôts` |
| 6 - Gouvernance | Notebook `Contrôle - Tenant settings`, planifié chaque lundi (guide 10) |
| 9 - Archives (`--avec-archives`) | Modèle sémantique et rapport `Analyse des journaux du site`, remplacés au chapitre 8 par le tableau de bord temps réel |

Le déploiement continu vers des espaces d'intégration, de test et de production (chapitre 10) passe par un autre
script, `deploiement/deployer.py`, avec le même `parameter.yml` : il fait l'objet du guide 11.

Si une publication échoue, le message de fabric-cicd nomme l'élément. Les causes les plus fréquentes : une variable
de `.env` vide ou erronée, une connexion non partagée avec le principal de service, une base mirrorée absente pour
les raccourcis. Corrigez et relancez : le script met à jour les éléments déjà publiés.

### Synchroniser ensuite l'espace avec votre dépôt (facultatif)

Pour travailler comme l'auteur, avec un espace synchronisé avec Git, créez une branche vide dans votre copie du
dépôt (ou un dossier vide), connectez-y l'espace déjà déployé (Paramètres de l'espace > Intégration Git, dossier
de votre choix), puis validez depuis l'espace. Ne connectez pas l'espace au dossier `workspaces/amazingzone`
d'origine : il contient les identifiants de l'auteur, que seul le déploiement par fabric-cicd remplace.

## 7.6 Configuration après déploiement

Certains réglages ne passent pas par les définitions d'éléments et se font à la main, une fois :

| Élément | À faire |
|---|---|
| Dataflow `Ingestion - Referentiels Excel` | Ouvrir l'élément, **Configurer la connexion** : les sources SharePoint vers `SharePoint - Finance (SP AmazingZone)`, la destination Lakehouse vers votre compte (OAuth). Enregistrer et publier. Un nom de Dataflow ne peut pas contenir d'accent, d'où « Referentiels ». |
| Copy Job `Ingestion - WMS` | Ouvrir l'élément et vérifier que la source utilise `PostgreSQL - WMS` et que les 8 tables apparaissent (VM démarrées). |
| Modèle sémantique `Ventes et logistique` | Paramètres > Informations d'identification de la source : OneLake (Direct Lake) et SharePoint (table `Budget`, OAuth2). Paramètres > Actualisation : désactiver **Maintenir vos données Direct Lake à jour** ; c'est le pipeline de transformation qui recadre le modèle (chapitre 5). |
| Modèle sémantique `Analyse des journaux du site` (archives) | Seulement avec `--avec-archives` : informations d'identification de la source Kusto (OAuth2). |
| Eventstream `Flux - Journaux du site` | Ouvrir, vérifier la source Event Hub (connexion `Event Hub - Journaux du site (fabric-listen)`, groupe de consommateurs `fabric`) et la destination Eventhouse (table `logsweb`, traitement des événements avant ingestion), puis **Publier**. |
| Eventstream `Flux - Événements WMS` | Ouvrir, vérifier la destination (table `wms_events`), **Publier**. Relever l'identifiant de l'Eventstream (URL) et celui de sa source personnalisée `WMSEvent`, pour le simulateur (guide 8). |
| Base KQL `AmazingZoneEH` | La définition Git de la base omet les tables externes `stock_disponible_lot` et `dim_entrepot` et la disponibilité de `wms_evenements` dans OneLake : exécutez `eventhouse/amazingzoneeh.kql` dans un ensemble de requêtes, après y avoir remplacé `<ID_ESPACE>` et `<ID_WAREHOUSE_AMAZINGZONEWH>`. Créez ensuite dans `AmazingZoneLK` le raccourci `wms.evenements` vers la table `wms_evenements` (chapitre 8, Fabric App). |
| Tableaux de bord temps réel | Ouvrir chacun et vérifier que sa source pointe vers la base `AmazingZoneEH` de votre espace. |
| Activator `Alerte - Disponibilité du site` et `Alerte - Activité des entrepôts` | Le destinataire vient de la variable `DESTINATAIRE_ALERTES` ; ouvrez chaque Activator et vérifiez que ses règles sont démarrées. |
| Détecteur `Anomalies - Temps de réponse du site`, agent `Agent_Surveillance_Entrepots` | Facultatifs, hors fabric-cicd : le détecteur demande le tenant setting de sa préversion, l'agent une capacité payante (chapitre 8). |
| Fonctions de données utilisateur | Ouvrir chaque élément et **Publier** : la publication installe les bibliothèques et active les points de terminaison. |
| Application d'organisation `Pilotage Amazing Zone` | Non prise en charge par fabric-cicd : créez-la dans l'espace (Nouvel élément > Application d'organisation), ajoutez le rapport `Pilotage des ventes et de la logistique` et trois audiences, `Direction`, `Logistique` et `Finance`, dans cet ordre (chapitre 6). Ajoutez-y les deux tableaux de bord temps réel (Add > Workspace content), `Tableau de bord - Journaux du site` pour les audiences Direction et Logistique, `Tableau de bord - Suivi des entrepôts` pour Logistique, et donnez aux groupes de ces audiences la lecture sur la base `AmazingZoneEH`. |
| Fabric App `Suivi_retards_expedition` | Facultatif, section 7.8 : elle ne passe ni par fabric-cicd ni par l'intégration Git. |
| Sécurité du modèle `Ventes et logistique`, contrôle des tenant settings | Guide 10, une fois la première exécution du guide 8 réussie. |

Lancez enfin une fois la procédure stockée `tech.ingestWMS` dans le Warehouse si vous utilisez le pipeline archivé
« Ingestion - WMS par métadonnées » : elle régénère sa table de configuration `tech.ingestWMS_config`.

```sql
EXEC tech.ingestWMS;
```

## 7.7 Valeurs à reporter

Dans `.env` : `FABRIC_ESPACE_ID` (espace de développement), `AMAZINGZONE_POINT_SQL_FABRIC` (Lakehouse >
point de terminaison SQL > chaîne de connexion SQL, sans `https://`), `WMS_EVENTSTREAM_ID` et
`WMS_EVENTSTREAM_SOURCE_ID`. L'identifiant de la source personnalisée se lit par l'API Fabric :

```bash
curl -s -H "Authorization: Bearer $(az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv)" \
  "https://api.fabric.microsoft.com/v1/workspaces/$FABRIC_ESPACE_ID/eventstreams/$WMS_EVENTSTREAM_ID/topology" \
  | python3 -c 'import sys,json; [print(s["id"], s["name"]) for s in json.load(sys.stdin)["sources"]]'
```

## 7.8 Fabric App « Suivi des retards d'expédition » (facultatif)

L'application du chapitre 6 liste, pour chaque chef d'entrepôt, les commandes expédiées au-delà de 24 heures sur
les quatorze derniers jours de données, et lui fait saisir la cause du retard. Elle lit le modèle sémantique
`Ventes et logistique` par une requête DAX (`apps/retards-expedition/rayfin/retards.dax`) et enregistre les causes
dans sa propre base, une SQL Database créée avec l'application. L'intégration Git de Fabric ne prend pas en charge
les Fabric Apps : le dossier `apps/retards-expedition` est la seule source du code, et l'application se déploie
avec la CLI Rayfin.

Prérequis :

- Node.js 20 ou plus (guide 1) et le paramètre de locataire des Fabric Apps activé (guide 1, préversions) ;
- le modèle `Ventes et logistique` déployé, ses informations d'identification renseignées (section 7.6) et la
  chaîne exécutée au moins une fois (guide 8), sans quoi la liste reste vide ;
- le paramètre de locataire **API REST d'exécution de requêtes sur les modèles sémantiques** (Dataset Execute
  Queries REST API) activé ; il l'est par défaut.

### Pointer le connecteur sur votre modèle

Le connecteur `venteslogistique` de `rayfin/rayfin.yml` référence l'espace et le modèle sémantique par leurs
identifiants. La CLI Rayfin exige des valeurs littérales à cet endroit, pas des variables : remplacez celles du
lab de l'auteur par les vôtres.

```bash
set -a; . ./.env; set +a
cd apps/retards-expedition
TOKEN=$(az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv)
MODELE_VENTES_ID=$(curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.fabric.microsoft.com/v1/workspaces/$FABRIC_ESPACE_ID/semanticModels" \
  | python3 -c 'import sys,json; print([m["id"] for m in json.load(sys.stdin)["value"] if m["displayName"] == "Ventes et logistique"][0])')
sed -i "s/workspaceId: .*/workspaceId: $FABRIC_ESPACE_ID/; s/itemId: .*/itemId: $MODELE_VENTES_ID/" rayfin/rayfin.yml
grep -A3 "config:" rayfin/rayfin.yml          # vérifier les deux identifiants
```

### Déployer

```bash
npm ci                                         # versions exactes du package-lock.json
npx rayfin login --tenant $AZURE_TENANT_ID     # avec votre compte, pas le principal de service
npx rayfin up --workspace-id $FABRIC_ESPACE_ID --item-name Suivi_retards_expedition
npx rayfin up status                           # santé des points de terminaison
```

`rayfin up` construit le site, le publie et applique le schéma de données. Au premier déploiement, il crée dans
l'espace l'élément Fabric App `Suivi_retards_expedition`, sa base SQL Database du même nom (table
`dbo.CauseRetards`, issue de l'entité `rayfin/data/CauseRetard.ts`) et la fonction de données utilisateur
`Suivi_retards_expedition_connector`, par laquelle passe la requête DAX. Il ajoute aussi l'adresse publique de
l'application à `allowedRedirectUris` dans `rayfin.yml` et écrit `rayfin/.deployments.json` (non versionné). Les
éléments sont créés à la racine de l'espace : rangez-les dans le dossier « 4 - Restitution » et laissez-les hors
de la synchronisation Git, puisque `rayfin up` les recrée.

Pour un changement ultérieur du code ou de l'entité, relancez simplement `npx rayfin up`.

### Accès et vérification

La requête DAX s'exécute sous l'identité de la personne connectée (authentification déléguée) : chaque utilisateur
de l'application doit pouvoir lire le modèle `Ventes et logistique` et en avoir l'autorisation **Générer** (Build).
Les membres de l'espace de travail l'ont déjà ; pour les autres, partagez le modèle avec ces deux droits.

Ouvrez l'application depuis l'espace de travail : la liste affiche les expéditions en retard des quatorze derniers
jours de données, par entrepôt. Saisissez une cause pour une commande, puis contrôlez la ligne dans la base :

```sql
-- Base SQL Database Suivi_retards_expedition, éditeur de requêtes
SELECT TOP 10 * FROM dbo.CauseRetards ORDER BY saisiLe DESC;
```

