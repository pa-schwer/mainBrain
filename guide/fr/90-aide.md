## 7. Quand vous êtes bloqué

1. Lisez la ligne rouge. Sur GitHub, ouvrez l'onglet Actions du dépôt,
   l'exécution rouge, puis l'étape rouge : le message nomme ce qui manque, et
   souvent l'étape à refaire (`HANDOFF.md, step` suivi d'un numéro).
2. Refaites la preuve de l'étape (« Proof »). Tant qu'elle n'est pas verte,
   l'étape n'est pas faite, même si vous avez tout cliqué.
3. Demandez à Claude, dans une session sur `{{PROJECT}}-ops`, avec le message
   exact, copié sans le résumer et sans clé ni jeton : « Objectif : débloquer
   l'installation. Dans le dépôt (nom), la vérification (nom) est rouge. Voici
   la ligne exacte : (copie). Quelle étape de HANDOFF.md la répare ? »
4. Si rien ne débloque, écrivez à la personne qui vous a remis le kit, avec le
   numéro de l'étape et la ligne rouge, sans clé ni jeton.

Vous savez que c'est bon quand la preuve de l'étape est verte et que la
vérification, relancée, repasse au vert.

### Les blocages fréquents

| Ce que vous voyez | Où regarder |
|---|---|
| `push-all.sh` affiche `push failed` | étape G3 : Git doit être connecté comme `{{OWNER}}` ; étape G1 : un dépôt créé avec un README se recrée vide |
| Claude ne peut pas accéder à un dépôt | étape G2, puis étape E1 |
| Une session n'a pas ses plugins | étape E2, puis une nouvelle session |
| Une session n'a pas ses compétences permanentes | ouvrez la session sur `{{PROJECT}}-ops` seul |
| Claude n'a pas d'outil Notion ou ne trouve pas le tableau | étape E4, puis une nouvelle session |
| Claude nomme une étape et attend | faites l'étape, puis dites-lui que la preuve est verte |

### Réinstaller le kit

Un kit arrivé avec un fichier `installer.sh` porte un verrou : il s'installe
une première fois sans code, et toute nouvelle installation, sur un autre
ordinateur ou après avoir supprimé le dossier, demande un code. Une
installation interrompue compte pour une installation. Seule la personne qui
vous a remis le kit peut émettre un code, et un code sert une fois :
demandez-le-lui avant de relancer l'installateur. Un kit arrivé sans
`installer.sh` se décompresse
autant de fois que vous voulez. Vous en aurez rarement besoin : dès la fin de
la partie 2, vos dépôts vivent sur GitHub.
