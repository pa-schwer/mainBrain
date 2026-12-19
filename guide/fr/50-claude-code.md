## 5. Claude Code

Vous travaillez avec Claude dans Claude Code sur le web (claude.ai/code). Une
session est une conversation où Claude a vos dépôts sous la main, dans un
ordinateur temporaire : seul ce qu'il enregistre dans GitHub lui survit.
L'environnement règle cet ordinateur : ses dépôts, ce qu'il installe au
démarrage, ses secrets. Cette partie suit le groupe E de `HANDOFF.md`.

### Régler l'environnement

1. Si les réglages de votre environnement montrent une liste
   « Repositories », ajoutez-y chaque dépôt du projet (étape E1). Sinon passez
   ce point : Claude ajoute les dépôts lui-même dans la première session.
   L'étape G2 doit être faite, sans quoi l'ajout est refusé.
2. Collez dans le script de démarrage de l'environnement le bloc de
   l'étape E2, tel quel. Il remet les outils et les extensions (« plugins »)
   du projet dans l'ordinateur de chaque session, ce qui règle aussi
   l'étape E3.
3. Reliez Notion à Claude (étape E4) : le tableau produit, où vivent les
   specs, c'est-à-dire les descriptions de fonctionnalités, est dans Notion,
   sous une page « Product Dev ». Si votre Notion n'a pas encore cette page,
   Claude la crée plus bas.

Vous savez que c'est bon quand l'environnement contient le bloc et que Notion
figure parmi vos connecteurs. La preuve de l'étape E1 se lit dans la première
session.

### Ouvrir la première session

1. Ouvrez une nouvelle session sur le dépôt `{{PROJECT}}-ops`, et sur lui
   seul. Vous commencez toujours par lui : il porte les règles, la mémoire et
   les compétences, et Claude ajoute lui-même les autres dépôts. Une session
   ouverte sur plusieurs dépôts ne charge pas les compétences permanentes.
2. Tapez : « Objectif de cette session : vérifier l'installation. Parcours
   HANDOFF.md, vérifie chaque étape dont la preuve se lit dans une session, et
   donne-moi le résultat étape par étape. »
3. Refaites dans `HANDOFF.md` chaque étape que Claude annonce rouge, puis
   demandez-lui de la revérifier.
4. Dites-lui quelles étapes vous avez faites de votre côté, pour qu'il les
   note dans le `HANDOFF.md` du dépôt : cet exemplaire devient la référence.

Vous savez que c'est bon quand Claude annonce vertes les preuves des étapes G2
et E1 (il voit chaque dépôt et peut y écrire), E2 et E3 (outils et plugins
installés). Restent ouvertes l'étape E4, jusqu'au tableau produit ci-dessous,
et celles que ce guide a reportées, s'il y en a.

Une session lit ses connexions à l'ouverture : après avoir relié Notion ou
changé l'environnement, ouvrez-en une nouvelle. Ce qu'une partie précédente
vous a demandé de remettre à Claude se donne dans une session à part.

### Construire le tableau produit

Le tableau produit se construit une fois, dans votre Notion. Sa recette voyage
avec le kit : le fichier `docs/board.md` du dépôt `{{PROJECT}}-ops`. Si votre
Notion a déjà une page « Product Dev », Claude y inscrit seulement ce projet.

1. Ouvrez une nouvelle session sur `{{PROJECT}}-ops` et tapez : « Objectif de
   cette session : construire le tableau produit dans mon Notion à partir de
   docs/board.md, puis y inscrire ce projet. »
2. Créez dans la base « Specs » le modèle « App Spec » : « New ▾ », « New
   template », nommez-le « App Spec », collez les sections que Claude vous
   dicte, puis « Set as default ». Ce modèle est le vôtre : Claude le lit et
   ne le modifie jamais.

Vous savez que c'est bon quand le `CLAUDE.md` de `{{PROJECT}}-ops` porte les
liens du tableau, section « Product board ». Une nouvelle session doit aussi
ouvrir le tableau et lister ses cartes : c'est la preuve de l'étape E4.

### Ce que la session lit toute seule

- `CLAUDE.md`, à la racine du dépôt : ce qu'est le projet, comment les dépôts
  s'articulent, les règles de travail.
- Les compétences permanentes (« standing directives »), chargées par un script du
  dépôt : écrire sans remplissage, tenir la mémoire, suivre le tableau
  produit, finir un travail contre des critères écrits.
- La mémoire du projet, dans `.claude/memory/` : l'acquis des sessions
  passées.

D'autres compétences se déclenchent selon le travail, par exemple écrire une
spec ; `CLAUDE.md` les liste, section « Skills ». Vous n'activez rien et vous
ne répétez aucune règle. Pour le vérifier, demandez : « Quels dépôts vois-tu,
quelles compétences permanentes as-tu chargées, et vois-tu le tableau
produit ? » Claude doit citer `{{PROJECT}}-ops`, les compétences que
`CLAUDE.md` nomme sous « Standing directives », et le tableau.
