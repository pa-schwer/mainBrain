## 2. GitHub

GitHub héberge les dépôts : Claude y lit et y écrit le code, et les
vérifications automatiques y tournent. Cette partie suit le groupe G de
`HANDOFF.md`, par le chemin manuel. La personne qui vous a remis le kit l'a
préparé pour le compte GitHub `{{OWNER}}`, déjà inscrit dans les dossiers. Si
`{{OWNER}}` n'est ni votre
compte ni une organisation où vous pouvez créer des dépôts, arrêtez-vous et
demandez un kit préparé pour votre compte.

### Créer les dépôts (étape G1)

1. Connectez-vous à GitHub avec le compte `{{OWNER}}`.
2. Créez chaque dépôt de la liste de l'étape G1, sous le même nom, privé
   (« Private ») et vide : sans README, sans .gitignore, sans licence.

Vous savez que c'est bon quand chaque adresse de la liste G1 s'ouvre et ne
montre aucun fichier : GitHub y affiche sa page « Quick setup ».

### Donner à Claude l'accès aux dépôts (étape G2)

1. Ouvrez l'adresse que donne l'étape G2. Elle installe l'application GitHub
   nommée Claude, sans laquelle aucune session n'atteint vos dépôts.
2. Choisissez le compte `{{OWNER}}`.
3. Choisissez « All repositories », ou sélectionnez les dépôts de l'étape G1.

Vous savez que c'est bon quand GitHub confirme l'installation sur `{{OWNER}}`.
La preuve de l'étape G2 se lit dans une session, à la partie 5.

### Envoyer les dépôts sur GitHub (étape G3)

1. Ouvrez un terminal dans le dossier qui contient `{{PROJECT}}/`, puis
   entrez-y avec `cd {{PROJECT}}`.
2. Lancez `bash push-all.sh`. Le script se relance sans risque.
3. Identifiez-vous comme `{{OWNER}}` quand Git le demande. Le plus simple :
   installez l'outil GitHub CLI et lancez `gh auth login` avant le script ; il
   vous connecte par le navigateur. Sans cet outil, GitHub refuse le mot de
   passe du compte et attend un jeton d'accès personnel. Créez un jeton
   classique avec les permissions `repo` et `workflow`, et tapez-le dans le
   terminal, nulle part ailleurs.

Si le script affiche `push failed`, lisez la ligne au-dessus.

- Elle parle d'authentification ou de permission (`Authentication failed`,
  `403`, `workflow`) : refaites le point 3.
- Elle dit que le dépôt distant contient des fichiers (`rejected`,
  `fetch first`) : le dépôt a été créé avec un README. Supprimez-le,
  recréez-le vide, relancez.

Le script parle aussi de « adopted » et de « re-spawn » : cette phrase
s'adresse à la personne qui a préparé le kit, ignorez-la.

Vous savez que c'est bon quand le script se termine par `All repos pushed.` et
que chaque dépôt sur GitHub montre ses fichiers sur la branche `main`. Une
branche est une ligne de versions ; `main` est celle de départ.
