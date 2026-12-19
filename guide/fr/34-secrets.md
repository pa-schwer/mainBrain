### Les secrets (étape F6)

Un secret du back end, la clé d'un service de paiement par exemple, vit dans
Secret Manager, un coffre par projet : il existe donc trois fois. Rien à faire
aujourd'hui, le projet de départ n'en lit aucun. Le jour où une fonctionnalité
en demande un, Claude nomme l'étape F6 et attend que vous l'ayez créé dans les
trois projets, sous le nom exact que donne l'étape. Le groupe S de
`HANDOFF.md`, s'il existe, dit quel compte du service sert quel environnement.

Vous savez que c'est bon quand le secret apparaît dans les trois projets et
que le déploiement qui le déclare est vert.
