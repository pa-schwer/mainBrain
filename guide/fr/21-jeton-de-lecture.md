### Le jeton de lecture (étape G4)

Depuis l'envoi, chaque dépôt de produit lance ses vérifications, que vous
voyez dans son onglet Actions sur GitHub. Du rouge y est attendu : elles
attendent des étapes à venir, et la première se règle ici. Chaque dépôt de
produit compare sa copie du modèle de données à celle de `{{PROJECT}}-ops`,
et il lui faut un jeton pour lire ce dépôt privé.

1. Créez le jeton comme l'étape G4 le décrit, et notez sa date d'expiration.
2. Collez sa valeur comme secret `OPS_READ_TOKEN` dans chaque dépôt que
   l'étape liste, et nulle part ailleurs.
3. Relancez l'exécution rouge depuis l'onglet Actions de chacun de ces dépôts.

Vous savez que c'est bon quand la vérification
`schema matches {{PROJECT}}-ops` y est verte.
