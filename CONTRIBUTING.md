# Proposer un modèle, ou corriger la liste

*[English](#english)*

## Ce qui est accepté
1. **Une licence écrite par l'auteur, qui porte sur les poids**, à une adresse publique : la fiche du modèle, la publication, ou une réponse signée de l'auteur. La
   licence du code ne suffit pas. Celle d'un site qui a recopié le fichier non plus.
2. **Une licence qui permet l'usage commercial.** Cutaway est une app payante. « Recherche seulement » et « non commercial » sont refusés.
3. **Une origine claire.** Si le modèle est tiré d'un autre (extrait, affiné, converti), la licence de cet autre doit le permettre aussi : donne son adresse. Un modèle
   d'origine inconnue, ou sorti d'un logiciel sans l'accord de son éditeur, est refusé, quoi que dise sa fiche.
4. **L'adresse de l'auteur**, en `https`, avec la taille et l'empreinte SHA-256 de chaque fichier. Préfère une adresse figée (numéro de version ou de commit).
5. **Une famille et une recette que l'app connaît** : voir [FORMAT.md](FORMAT.md).

Aucun modèle, aucun code et aucun morceau de musique dans une proposition.

## Comment faire
1. Modifie `liste.json`. Mets la date du jour dans `date`.
2. Lance le contrôle : `python3 controle.py liste.json`. Il ne demande rien à installer et n'utilise pas Internet.
3. Ouvre une proposition et remplis le modèle de texte. Le même contrôle passe tout seul ; il dit la raison de chaque refus.

Le contrôle vérifie la forme. **Une personne ouvre ensuite la preuve et la lit** avant d'accepter. Un contrôle vert n'est donc pas une acceptation.

Pour qui tient la liste : regarde d'abord quels fichiers changent. **Si la proposition touche autre chose que `liste.json`, son contrôle vert ne prouve rien** : elle a pu
modifier le contrôle lui-même. Relance-le alors sur ton Mac, avec le `controle.py` en place. Dans les réglages du dépôt, exige ton accord avant de lancer les actions
de toute personne extérieure.

Un modèle accepté arrive dans l'app parmi les essais. L'ordre des modèles conseillés vient avec l'app, pas de cette liste.

**Une adresse ne répond plus ?** Change `url` seulement. `chemin`, `taille` et `sha256` ne changent pas : c'est le même fichier.

## Demander un retrait
Écris à metalspace.dev+cutaway@gmail.com, ou ouvre une demande « Retrait ». L'auteur n'a pas à se justifier : le modèle est retiré d'abord. Les autres personnes disent ce qui pose problème.

Pour qui tient la liste : supprimer le poids **et** chaque séparation qui l'emploie, changer `date`, lancer le contrôle, publier. L'app cesse de proposer le modèle
à sa prochaine lecture de la liste ; elle ne supprime rien chez les gens.

---

# English

## What is accepted
1. **A licence written by the author that covers the weights**, at a public address: the model card, the release, or a signed reply by the author. The licence of the
   code is not enough. Neither is that of a site that copied the file.
2. **A licence that allows commercial use.** Cutaway is a paid app. "Research only" and "non-commercial" are refused.
3. **A clear origin.** If the model comes from another one (extracted, fine-tuned, converted), that other model's licence must allow it too: give its address. A model of
   unknown origin, or taken from software without its publisher's consent, is refused, whatever its card says.
4. **The author's own address**, in `https`, with the size and SHA-256 checksum of each file. Prefer a fixed address (version or commit number).
5. **A family and a recipe the app knows**: see [FORMAT.en.md](FORMAT.en.md).

No model, no code and no music in a proposal.

## How to do it
1. Edit `liste.json`. Set `date` to today.
2. Run the check: `python3 controle.py liste.json`. There is nothing to install and it does not use the internet.
3. Open a pull request and fill in the template. The same check runs by itself and gives the reason for each refusal. Its messages are in French; every code is explained
   in [FORMAT.en.md](FORMAT.en.md#refusals).

The check looks at the form. **A person then opens the proof and reads it** before accepting. A green check is therefore not an acceptance.

For the maintainer: first look at which files change. **If the proposal touches anything other than `liste.json`, its green check proves nothing**: it may have changed
the check itself. Run it again on your own computer, with the `controle.py` already in place. In the repository settings, require your approval before running
actions for any outside contributor.

An accepted model appears in the app among those to try. The order of the recommended models comes with the app, not from this list.

**An address no longer answers?** Change `url` only. `chemin`, `taille` and `sha256` stay the same: it is the same file.

## Asking for a removal
Write to metalspace.dev+cutaway@gmail.com, or open a "Removal" issue. The author does not have to give a reason: the model is removed first. Anyone else says what the problem is.

For the maintainer: delete the weights **and** every separation that uses them, change `date`, run the check, publish. The app stops offering the model the next time
it reads the list; it deletes nothing on people's computers.
