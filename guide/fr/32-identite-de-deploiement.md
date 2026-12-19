### L'identité de déploiement (étape F4)

GitHub déploie le back end à votre place, sans clé : chaque projet Firebase
reconnaît le dépôt `{{PROJECT}}-functions` sur une seule branche, `main` pour
staging, `preprod` pour preprod, `prod` pour prod. C'est l'étape la plus
technique du guide ; elle se fait en copiant des commandes.

1. Dans chaque projet, créez le compte de service `github-deploy` avec les
   quatre rôles que l'étape F4 liste.
2. Ouvrez Cloud Shell, le terminal intégré à la console Google Cloud.
3. Collez le bloc de commandes de l'étape F4 tel quel : c'est le tour de
   staging.
4. Notez la dernière ligne affichée, qui commence par `projects/`.
5. Refaites les points 3 et 4 pour preprod puis pour prod, en changeant la
   première ligne du bloc comme l'étape l'indique.
6. Dans le dépôt `{{PROJECT}}-functions` sur GitHub (Settings → Secrets and
   variables → Actions → Variables), créez les variables
   `GCP_WIF_PROVIDER_STAGING`, `GCP_WIF_PROVIDER_PREPROD` et
   `GCP_WIF_PROVIDER_PROD`, chacune avec la ligne notée pour son
   environnement. Ces lignes n'ouvrent rien : elles vont sous « Variables »,
   à côté de « Secrets ».
7. Dans l'onglet Actions de `{{PROJECT}}-functions`, relancez la dernière
   exécution de `Deploy` sur `main`.

Vous savez que c'est bon quand cette exécution est verte et se termine par
« all exported functions are deployed on staging ». Sur un projet neuf, la
première peut demander de relancer : relancez une fois. Preprod et prod se
déploient à votre premier go prod, la décision de mise en production que la
partie 6 explique. Les règles de sécurité et les méthodes de connexion ne se
règlent jamais à la main : chaque déploiement applique celles du dépôt.
