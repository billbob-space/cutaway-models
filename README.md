# Liste des modèles de séparation de Cutaway

*[English below](#cutaways-list-of-separation-models)*

Cutaway est une app Mac qui retire un instrument d'une chanson pour jouer à sa place. Elle emploie des modèles de séparation, faits par d'autres.
Ce dépôt les **décrit** : [`liste.json`](liste.json) dit, pour chacun, son nom, ses auteurs, l'instrument qu'il sépare, sa licence et où la lire,
l'adresse de ses fichiers, leur taille et leur empreinte.

- **Aucun modèle n'est déposé ici.** L'app télécharge chaque fichier à l'adresse indiquée, puis vérifie son empreinte.
- **Des données seulement** : l'app ne lit que `liste.json`, et n'exécute rien de ce dépôt.
- **Un modèle « sûr »** a une licence écrite par son auteur, qui porte sur les poids. **Un modèle « gris »** a une licence incomplète : elle ne parle que du
  code, ou du modèle d'origine. La liste dit pourquoi. Aucun nouveau modèle gris n'est accepté.
- Une licence est ce que l'auteur déclare. Ce n'est pas une garantie sur les données qui ont servi à entraîner le modèle.

**Proposer ou corriger** : [CONTRIBUTING.md](CONTRIBUTING.md). **Écrire sa propre liste**, au même format : [FORMAT.md](FORMAT.md).

**Tu es l'auteur d'un modèle et tu veux qu'il soit retiré ou corrigé ?** Écris à metalspace.dev+cutaway@gmail.com, ou ouvre une demande « Retrait ». Tu n'as pas à te justifier.
Le modèle est retiré d'abord, on discute ensuite.

---

# Cutaway's list of separation models

Cutaway is a Mac app that removes an instrument from a song so you can play it yourself. It uses separation models made by other people.
This repository **describes** them: for each one, [`liste.json`](liste.json) gives its name, its authors, the instrument it separates, its licence and where
to read it, the address of its files, their size and their checksum.

- **No model is stored here.** The app downloads each file from the address given, then verifies its checksum.
- **Data only**: the app reads nothing but `liste.json` and runs nothing from this repository.
- **A "sur" (safe) model** has a licence written by its author that covers the weights. **A "gris" (grey) model** has an incomplete licence: it only covers the
  code, or the original model. The list says why. No new grey model is accepted.
- A licence is what the author declares. It is not a guarantee about the data the model was trained on.

**Suggest or correct**: [CONTRIBUTING.md](CONTRIBUTING.md#english). **Write your own list** in the same format: [FORMAT.en.md](FORMAT.en.md).

**You are the author of a model and want it removed or corrected?** Write to metalspace.dev+cutaway@gmail.com, or open a "Removal" issue. You do not have to give a reason.
The model is removed first; discussion comes after.
