## 4. Cloudflare

Cloudflare sert vos interfaces web, que ce guide appelle des fronts : le site,
l'app, ou les deux. Chaque front est un Worker que Cloudflare reconstruit
depuis GitHub à chaque changement. Vous ne déployez rien à la main, sauf une
fois, au premier go prod. Cette partie suit le groupe C de `HANDOFF.md`.

### Importer chaque dépôt (étape C1)

1. Dans Cloudflare, ouvrez Workers & Pages et lancez l'import d'un dépôt
   GitHub, par le chemin de l'étape C1.
2. Reliez le compte GitHub `{{OWNER}}` quand Cloudflare le demande : c'est une
   autorisation distincte de celle de Claude.
3. Importez le premier dépôt de la liste C1, avec tous les réglages de
   l'étape.
4. Refaites le point 3 pour chaque dépôt de la liste.

Vous savez que c'est bon quand la première construction (« build ») de `main`
est verte et que
`https://<worker>.<subdomain>.workers.dev` affiche la page de départ.
`<worker>` est le nom du Worker, celui du dépôt ; `<subdomain>` est le
sous-domaine de votre compte Cloudflare.

### Quelle adresse pour quel environnement

Ce projet utilise trois branches, c'est-à-dire trois lignes de versions :
`main`, `preprod` et `prod`. Cloudflare sert la branche de production du
Worker à l'adresse principale, et toute autre branche comme une Preview, à une
adresse préfixée par son nom. Au départ seule `main` existe ; `preprod` et
`prod` naissent à votre premier go prod (partie 6), et les adresses changent
alors.

| Environnement | Avant le premier go prod | Après |
|---|---|---|
| staging, où vous testez | `<worker>.<subdomain>.workers.dev` | `main-<worker>.<subdomain>.workers.dev` |
| preprod, la répétition | pas encore | `preprod-<worker>.<subdomain>.workers.dev` |
| prod, vos clients | pas encore | `<worker>.<subdomain>.workers.dev`, puis votre domaine |

### Le jour du premier go prod (étape C1, suite)

Cloudflare construit d'abord la nouvelle branche `prod` comme une Preview, car
la branche de production du Worker est encore `main`. La bascule se fait une
fois par Worker. Claude nomme l'étape le moment venu ; avec le jeton de
l'étape C3, une session peut faire le point 1 elle-même.

1. Passez la branche de production du Worker à `prod`.
2. Créez un Deploy Hook pour `prod`, comme l'étape C1 le décrit.
3. Lancez le build de production depuis votre terminal :
   `curl -X POST "<adresse du hook>"`.
4. Supprimez le hook. Son adresse déclenche un déploiement pour qui la
   détient : traitez-la comme un secret.

Vous savez que c'est bon quand le dernier build de `prod` se termine par un
déploiement, sans ligne `Preview URL:`, et que l'adresse principale sert cette
version. `main` devient une Preview à son prochain changement : votre staging.

### Vos domaines, au lancement (étape C2)

1. Attendez le lancement : d'ici là, les adresses `workers.dev` suffisent.
2. Vérifiez que `{{DOMAIN}}` est géré par Cloudflare DNS.
3. Attachez à chaque Worker le domaine que la liste C2 lui donne.

Vous savez que c'est bon quand chaque domaine sert son Worker en HTTPS.

### Le jeton Cloudflare des sessions Claude (étape C3)

Une session lit un build ou règle un Worker par l'API de Cloudflare, avec un
jeton. C'est un secret que la session ne voit jamais : votre environnement
Claude Code, le réglage de l'ordinateur où tournent vos sessions, le détient
et l'ajoute aux requêtes qui sortent.

1. Ouvrez claude.ai/code, puis les réglages de votre environnement (menu des
   environnements, « Edit »), section « Network secrets ». Gardez cet onglet
   ouvert.
2. Dans Cloudflare, créez le jeton avec le modèle et les permissions de
   l'étape C3. Le jeton désigne le domaine `{{DOMAIN}}` : s'il n'est pas
   encore dans votre compte Cloudflare, ajoutez-le d'abord au compte. Tant
   que vous ne changez pas ses serveurs de noms, rien ne bouge pour vos
   visiteurs.
3. Copiez la valeur du jeton, que Cloudflare affiche une seule fois, et
   collez-la aussitôt dans l'onglet resté ouvert, avec le nom, les sites
   autorisés et l'en-tête que l'étape donne.

Vous savez que c'est bon quand, dans une nouvelle session, la vérification de
l'étape C3 répond `"status":"active"`. Claude la fera à la partie 5.
