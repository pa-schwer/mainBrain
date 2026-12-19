# Démarrer {{TITLE}}

## Avant de commencer

Vous avez reçu le projet {{TITLE}} sous forme de kit, et vous avez maintenant
un dossier `{{PROJECT}}/` sur votre ordinateur. Ce guide vous mène de ce
dossier à un projet en ligne, puis vous apprend à travailler avec Claude Code
selon la méthode du projet. Vous n'avez pas besoin de savoir coder. Il vous
faut un navigateur et un terminal : l'application Terminal sur macOS, Git Bash
sous Windows. Suivez les parties dans l'ordre.

### Ce que vous avez reçu

Un dépôt est un dossier dont Git garde tout l'historique. Selon votre projet,
le dossier en contient un ou plusieurs :

- `{{PROJECT}}-ops`, toujours présent : les règles de travail, le modèle de
  données, la mémoire et les compétences de Claude. Aucun code du produit.
- `{{PROJECT}}-site` : le site public, celui que voient vos visiteurs.
- `{{PROJECT}}-app` : l'application où vos utilisateurs se connectent.
- `{{PROJECT}}-functions` : le back end et les règles de la base de données.
- `{{PROJECT}}-lib` : de la logique partagée, qui ne se déploie nulle part.

### Ce que vous aurez à la fin

Vos dépôts sur GitHub, privés, sous le compte `{{OWNER}}`, et Claude capable
d'y travailler seul. Trois bases de données, une par environnement, si votre
projet a un back end ou une app. Chaque interface web, le site comme l'app,
servie par Cloudflare si votre projet en a une. Et une façon de travailler :
vous décrivez,
Claude construit, vous testez, vous décidez de la mise en production.

### Le parcours, les comptes et le temps

| Partie | Ce que vous faites | Compte nécessaire | Temps |
|---|---|---|---|
| 1 | faire le tour du dossier | aucun | 5 min |
| 2 | mettre les dépôts sur GitHub et y relier Claude | GitHub (`{{OWNER}}`), Claude | 30 min |
| 3 | créer les trois bases de données | Google, avec un compte de facturation | 2 h |
| 4 | brancher Cloudflare | Cloudflare | 45 min |
| 5 | régler Claude Code et ouvrir la première session | Claude avec Claude Code sur le web, Notion | 30 min |
| 6 | apprendre la méthode | aucun | 15 min de lecture |
| 7 | vous débloquer | aucun | au besoin |

Les temps sont des ordres de grandeur. Les parties 3 et 4 ne demandent un
compte que si votre projet a un back end, une app ou un site.

Il vous faut aussi `git` sur votre ordinateur (sous Windows, Git for Windows,
qui apporte Git Bash) et un abonnement Claude qui donne accès à Claude Code
sur le web.

### La règle unique

Un secret est un mot de passe, une clé ou un jeton. Il ne va jamais dans une
conversation avec Claude, ni dans un fichier, ni dans un ticket GitHub
(« issue »). Il va
au seul endroit que l'étape nomme, et vous l'y collez vous-même. Quand Claude
a besoin d'un secret, il nomme l'étape et attend. Un secret collé par erreur
dans une conversation est compromis : révoquez-le et créez-en un autre.

### Ce guide et `HANDOFF.md`

Ce guide est le chemin : l'ordre, la raison de chaque étape, ce que vous devez
voir à la fin. `HANDOFF.md`, dans le même dossier, est en anglais et donne
pour chaque étape les clics, les valeurs et la preuve (« Proof »), la
vérification qui passe au vert quand l'étape est faite. Ce guide nomme chaque
étape par son numéro, par exemple (`HANDOFF.md`, étape G1) : ouvrez-la, faites
ce qu'elle dit, et tenez-la pour faite quand sa preuve est verte, jamais
avant. Notez les étapes faites : vous les donnerez à Claude à la partie 5.

Les consoles de GitHub, Google et Cloudflare s'affichent parfois en français :
cherchez alors l'équivalent du libellé anglais que l'étape cite.

Un chemin automatique de `HANDOFF.md` (« automatic path », « Path A ») passe
par mainBrain, l'outil qui a généré ce kit : vous n'y avez pas accès. Suivez
toujours le chemin manuel (« by hand », « Manual path »).
