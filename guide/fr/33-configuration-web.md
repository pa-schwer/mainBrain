### La configuration web de l'app (étape F5)

1. Dans chacun des trois projets, ajoutez une application web nommée
   `{{PROJECT}}-app`, comme l'étape F5 le décrit.
2. Notez pour chacune les valeurs `apiKey` et `appId`, par environnement.
3. Dans une session à part, après la vérification de la partie 5, donnez-les
   à Claude : « Objectif : la configuration web Firebase de l'étape F5 de
   HANDOFF.md. Voici apiKey et appId pour staging, preprod et prod. Écris-les
   dans les fichiers d'environnement de l'app et livre. »

Malgré son nom, `apiKey` est un identifiant public, envoyé au navigateur de
chaque visiteur : l'étape F5 le dit. Ce sont les seules valeurs de ce guide
que vous donnez à Claude dans une conversation.

Vous savez que c'est bon quand Claude confirme que `.env.staging`,
`.env.preprod` et `.env.production` n'ont plus de valeur vide. La seconde
moitié de l'étape F5, les domaines autorisés, se fait à la fin de la partie 4.
