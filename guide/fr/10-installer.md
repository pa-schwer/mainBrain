## 1. Le dossier que vous venez d'installer

Le dossier `{{PROJECT}}/` se trouve là où vous avez lancé l'installateur, ou là
où vous avez décompressé le zip.

| Élément | Ce que c'est |
|---|---|
| `DEMARRAGE.md` | ce guide |
| `HANDOFF.md` | les étapes exactes, en anglais, avec la preuve de chacune |
| `push-all.sh` | le script qui envoie les dépôts sur GitHub, à la partie 2 |
| `{{PROJECT}}-ops/` | le dépôt d'orchestration |
| les autres dossiers `{{PROJECT}}-…/` | un dépôt par brique du produit, si votre projet en a |

- Rien n'est en ligne. Les parties 2 à 5 créent ce dont votre projet a
  besoin, une brique à la fois.
- Chaque dépôt est complet : vous ne modifiez rien dans ces dossiers.
- Les dépôts de ce dossier servent jusqu'à la fin de la partie 2. Ensuite la
  référence est sur GitHub et Claude y travaille ; votre copie ne se met pas à
  jour toute seule.

Ouvrez `HANDOFF.md` dans un éditeur de texte et gardez-le à côté de ce guide.
Dès la fin de la partie 2, lisez-le sur GitHub, dans `{{PROJECT}}-ops` : il
s'y affiche mis en forme. Ce dépôt porte une copie des deux fichiers, et c'est
elle que Claude lira. Vous savez que c'est bon quand le
dossier montre `DEMARRAGE.md`, `HANDOFF.md`, `push-all.sh` et au moins
`{{PROJECT}}-ops/`.
