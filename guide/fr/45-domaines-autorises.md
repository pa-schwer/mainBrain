### Les domaines autorisés de l'app (étape F5, fin)

1. Dans le projet staging, ajoutez aux domaines autorisés (« Authorized
   domains ») l'adresse `workers.dev` qui sert l'app, sans `https://` ni
   chemin.
2. Revenez à l'étape F5 au premier go prod, puis au lancement : elle dit
   quelle adresse s'ajoute alors, et dans quel projet.

Vous savez que c'est bon quand le projet staging liste cette adresse. Sans
elle, une connexion par un fournisseur comme Google échoue avec
`auth/unauthorized-domain`.
