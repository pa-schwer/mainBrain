## 3. Les bases de données

Votre projet a trois environnements, et chacun a sa propre base de données.

| Environnement | À quoi il sert | Projet Firebase |
|---|---|---|
| staging | vous y testez chaque nouveauté | `{{FIREBASE_STAGING}}` |
| preprod | la mise en production s'y répète, sans vous | `{{FIREBASE_PREPROD}}` |
| prod | vos clients | `{{FIREBASE_PROD}}` |

Chaque projet Firebase a sa base Firestore, ses utilisateurs, ses fichiers et
ses secrets. Rien ne copie les données d'une base vers une autre : ce que vous
cassez sur staging reste sur staging. Presque tout ce qui suit se fait donc
trois fois, par le chemin manuel (« Manual path ») du groupe F de
`HANDOFF.md`.

### Créer les trois projets (étape F1)

1. Créez le projet `{{FIREBASE_STAGING}}`, puis `{{FIREBASE_PREPROD}}`, puis
   `{{FIREBASE_PROD}}`. Avant de valider, lisez l'identifiant que Firebase
   affiche sous le nom et corrigez-le : il doit être celui-ci, sans suffixe,
   et ne se change plus ensuite. Si Firebase le refuse, arrêtez-vous et
   écrivez à la personne qui vous a remis le kit.
2. Si votre compte Google appartient à une organisation créée depuis mai
   2024, faites maintenant le réglage que l'étape F1 décrit à sa fin
   (« Organization Policies »). Un compte Google personnel n'en a pas besoin.
3. Dans chaque projet, créez la base Firestore avec les réglages de
   l'étape F1, dans la région `{{REGION}}`.

Vous savez que c'est bon quand les trois projets s'ouvrent dans la console
Firebase et que chacun montre sa base sous Firestore Database.

### Facturation, fichiers, budget et API (étapes F2 et F3)

1. Passez chaque projet au forfait Blaze, le forfait à l'usage : sans lui,
   Firebase refuse une partie de ce que le projet déploie.
2. Dans chaque projet, créez l'espace de fichiers (Storage), dans la région
   `{{REGION}}`. Firebase le crée seulement sur le forfait Blaze.
3. Créez un budget par projet, avec des alertes par e-mail. Un budget vous
   écrit quand la dépense monte et n'arrête rien tout seul.
4. Ouvrez les six liens de l'étape F3, deux par projet, et activez chaque API.

Vous savez que c'est bon quand chaque projet affiche « Plan: Blaze », montre
un espace de fichiers (« bucket ») sous Storage et a son budget, et que les
six pages affichent « API enabled ».
