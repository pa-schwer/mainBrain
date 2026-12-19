## 6. La méthode

Vous êtes responsable du produit : vous dites ce qu'il doit faire et vous le
testez. Claude est le directeur technique : il construit, vérifie et livre.
Vous ne lisez jamais de code. Des machines contrôlent tout ce qu'un relecteur
aurait contrôlé, et une seule décision reste la vôtre : la mise en production,
le « go prod ». La référence, en anglais, est `docs/workflow.md` dans
`{{PROJECT}}-ops`. Tant que votre projet n'a que ce dépôt, rien ne se déploie,
et la boucle ci-dessous commence avec le premier dépôt de produit.

### Une fonctionnalité, du début à la fin

1. **La carte.** Toute fonctionnalité commence par une carte sur le tableau
   produit, dans Notion : ce qu'elle apporte à l'utilisateur, et sa maquette
   (un lien vers une maquette faite avec Claude Design, une capture d'écran,
   un dessin). Demandez-la : « Fais la spec
   de : un client télécharge ses factures en PDF. Voici la maquette. »
2. **Les questions.** Avant de construire, Claude pose toutes ses questions en
   une seule fois, sur la carte, et seulement celles dont la réponse
   changerait ce qu'il construit. Répondez sur la carte et remettez-la à
   « Ready », ou répondez dans la conversation.
3. **La construction.** Claude construit, ouvre les pull requests (des
   changements proposés, soumis aux vérifications automatiques), attend le
   vert et fusionne. Vous ne lisez rien, vous n'approuvez rien, vous ne
   fusionnez rien. Une vérification rouge bloque la fusion, sans dérogation.
4. **Le journal.** Quand la nouveauté tourne sur staging, Claude écrit un
   journal de recette : ce que vous devez vérifier, pas à pas, en mots de
   produit, avec les pannes à provoquer exprès. Il vous donne son lien et
   celui de staging.
5. **Votre test.** Suivez le journal sur staging et donnez un résultat par
   ligne : `ok`, `ko`, ou `skip` (non testé) avec un mot d'explication.
   Dictez-les à Claude, qui les reporte tels quels dans la colonne Results :
   ce sont vos résultats, jamais les siens. Un `ko` qui bloque repart chez
   Claude ; un `ko` qui ne bloque pas va dans `docs/bugs.md`.
6. **Le go prod.** Quand chaque ligne du journal est remplie et que le
   résultat vous convient, tapez « Go prod pour SPEC-12 », avec le numéro de
   la carte. Un journal incomplet ne part pas en prod.

Vous savez que c'est bon quand la carte est à « Live », avec sa date.

### Ce qui se passe après votre go

Vous n'avez plus rien à faire, sauf la première fois, si votre projet a un
site ou une app. Au premier go prod, Claude nomme les étapes de `HANDOFF.md`
qui se font ce jour-là, celles que la partie 4 annonce, puis attend que vous
les ayez faites.

Claude envoie sur preprod la version exacte que vous avez testée ; un
changement arrivé sur staging depuis y reste. Les
machines répètent la mise en production sur preprod : tout ce que le projet
déploie s'y déploie, une éventuelle migration de données s'y exécute, un
contrôle de santé répond.

- Répétition verte : Claude envoie la même version en prod, vous dit ce qui
  est parti et passe la carte à « Live ».
- Répétition rouge : la mise en production s'arrête et la prod n'a pas bougé.
  La correction repasse par staging, et vous retestez.

Un retour en arrière est une nouvelle mise en production : Claude annule le
changement, le livre sur staging, et le chemin recommence, votre go compris.

### Une session, un objectif

- Nommez l'objectif dans le premier message. Une autre idée, une autre
  session.
- Ce que Claude trouve en chemin et qui ne bloque pas l'objectif va dans
  `docs/bugs.md`, en une ligne, jusqu'à une session dont c'est l'objectif.
- Une session se termine par trois lignes : ce qui est livré, ce qui est sur
  staging avec son journal, ce qui est bloqué et par qui.
- Le tableau suffit pour suivre le projet : sur chaque carte, Stage dit où
  elle en est et Last update qui doit agir.
- Une session de design (maquette, système de design, logo, critique visuelle)
  porte 🫟 au début de son titre. Claude la renomme lui-même.

### La mémoire

Une session ne se souvient pas de la précédente. Claude écrit ce qui doit
durer dans la mémoire du dépôt, la relit à chaque ouverture et la tient à jour
seul. Pour y ajouter une décision, dites « Retiens que nous facturons en
euros, TVA incluse. » `/mem show` affiche ce qu'elle contient,
`/mem forget facturation` efface un sujet. Claude l'enregistre dans GitHub :
n'y mettez aucun secret, aucune information privée.

### Des phrases pour chaque moment

| Moment | Ce que vous tapez |
|---|---|
| Lancer une carte prête | « Objectif de cette session : construire la carte SPEC-12. » |
| Faire le point | « Où en sont les cartes du tableau, et qu'attends-tu de moi ? » |
| Rendre vos résultats | « Journal SPEC-12 : 1 ok, 2 ok, 3 ko, j'attendais 120 € et je vois 100 €. Pannes : toutes ok. » |
| Annuler une mise en production | « La dernière mise en production a cassé la facturation. Prépare le retour en arrière. » |
| Claude demande s'il peut fusionner | « Tu as tout ce qu'il faut : ouvre, fusionne, livre. Je ne valide que le passage de staging à prod. » |

### Ce que vous ne faites jamais

- Lire ou corriger du code, approuver ou fusionner une pull request.
- Modifier un fichier ou une branche dans GitHub : tout passe par Claude.
- Coller un secret dans une conversation, une carte, un fichier ou un ticket
  GitHub.
- Dire go prod sur un journal incomplet.
- Demander à Claude de contourner une vérification rouge.

### Ce que Claude ne fait jamais sans vous

- Mettre en production : il attend votre go, à chaque fois.
- Toucher à un secret : il nomme l'étape de `HANDOFF.md` et attend que vous
  ayez collé la valeur au bon endroit.
- Ouvrir un compte chez un service tiers, créer un projet cloud ou régler un
  DNS : vous les apportez, il attend.
- Faire une étape de `HANDOFF.md` à votre place : il la nomme par son numéro
  et attend, sans inventer de valeur ni sauter la preuve.
- Copier des données entre environnements, ou abandonner une carte.
