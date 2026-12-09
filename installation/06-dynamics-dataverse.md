# 6. Dynamics 365 Customer Service et Dataverse (facultatif)

Le service client d'Amazing Zone travaille dans Dynamics 365 Customer Service. Le chapitre 4 relie ses données
Dataverse à Fabric par un lien Fabric (Link to Microsoft Fabric), qui expose les tables sous forme de raccourcis
dans un Lakehouse géré par Dataverse. Cette étape est facultative : aucun autre élément du lab n'en dépend.

| Élément | Lab de l'auteur |
|---|---|
| Environnement | Essai « CustomerService Trial », région France, langue de base français, données d'exemple de Microsoft |
| Lien Fabric | Mode faible latence, vers l'espace « AmazingZone - Mirroring » |
| Authentification | Principal de service `SP-Fabric-AmazingZone`, déclaré comme utilisateur d'application Dataverse avec le rôle Administrateur système |
| Connexion | « Dataverse - CustomerService » |
| Tables | `account`, `contact`, `incident`, `email`, `phonecall`, `knowledgearticle`, `subject`, `activitypointer` |

## 6.1 Environnement d'essai

1. Depuis la page de Dynamics 365 Customer Service, démarrez un essai gratuit avec un compte du locataire du lab.
2. Choisissez la région **France** et le français comme langue de base, et acceptez les données d'exemple.
3. Notez l'URL de l'organisation (`https://<org>.crm12.dynamics.com`) dans le centre d'administration Power Platform.

L'essai dure 30 jours et se prolonge une fois depuis le centre d'administration Power Platform.

## 6.2 Prérequis du lien Fabric

Le lien vit dans l'espace « AmazingZone - Mirroring », avec la base mirrorée, et non dans l'espace de
développement. Un environnement Dataverse ne se lie qu'à un seul espace, et délier l'environnement supprime le
Lakehouse : un espace stable, hors Git et hors déploiement, évite de le perdre à chaque réorganisation des espaces
de développement. Le chapitre 4 raconte ce choix.

- L'espace « AmazingZone - Mirroring » doit exister (guide 7, section 7.2). Sa capacité Fabric doit se trouver dans
  la même zone géographique que l'environnement Dataverse (France).
- Le principal de service `SP-Fabric-AmazingZone` doit être déclaré dans Dataverse. Dans le centre d'administration
  Power Platform > environnement > Paramètres > Utilisateurs et autorisations > **Utilisateurs d'application** >
  Nouvel utilisateur d'application : choisissez l'inscription d'application `SP-Fabric-AmazingZone`, la division
  racine et le rôle de sécurité **Administrateur système**. Le chapitre 4 discute ce niveau de droits, exigé par le
  lien. Le principal le garde tant qu'il porte le lien.

## 6.3 Créer le lien

1. Power Apps (make.powerapps.com) > environnement Customer Service > **Analyse** > **Azure Synapse Link** >
   **Lier à Microsoft Fabric**.
2. Choisissez l'espace « AmazingZone - Mirroring ». L'assistant présélectionne le premier espace de la liste :
   vérifiez-le avant de continuer.
3. Créez la connexion « Dataverse - CustomerService » avec l'authentification **Principal de service** (locataire,
   ID client et secret de `SP-Fabric-AmazingZone`). L'assistant peut ignorer le nom saisi et en générer un :
   renommez la connexion ensuite dans Fabric > Paramètres > **Gérer les connexions et les passerelles**.
4. Sélectionnez les huit tables du tableau ci-dessus, puis validez. La première synchronisation prend de quelques
   minutes à une heure.

Dataverse crée dans l'espace un Lakehouse nommé `dataverse_<environnement>_cds2_workspace_unq<identifiant>`, avec
un raccourci par table et son point de terminaison SQL. Ce Lakehouse est géré par le lien : ne le synchronisez
pas avec Git et ne le modifiez pas, il serait recréé ou désynchronisé au prochain changement du lien.

## 6.4 Lire les tables depuis le Bronze

Le Warehouse ne lit pas un Lakehouse d'un autre espace. Pour utiliser ces tables dans la plateforme, créez des
raccourcis OneLake dans un schéma `dataverse` du Lakehouse `AmazingZoneLK`, vers le Lakehouse du lien. Ils visent
l'espace Mirroring, qui n'est pas déployé : ils restent valables dans tous les environnements, comme les raccourcis
`ecommerce` vers la base mirrorée.

Si vous supprimez puis recréez le lien, Dataverse recrée le Lakehouse sous le même nom, avec un nouvel
identifiant. Supprimez les raccourcis `dataverse` avant de délier l'environnement, puis recréez-les vers le nouveau
Lakehouse.
