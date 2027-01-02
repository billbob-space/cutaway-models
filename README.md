# Cutaway's list of separation models

Cutaway is a Mac app that removes an instrument from a song so you can play it yourself. It uses separation models made by other people.
This repository **describes** them: for each one, [`models.json`](models.json) gives its name, its authors, the instrument it separates, its license and where
to read it, the address of its files, their size and their checksum.

- **No model is stored here.** The app downloads each file from the address given, then verifies its checksum.
- **Additional models**: [`models-additional.json`](models-additional.json) lists other models with a license from their author. The app does not install them by default.
- **Data only**: the app reads nothing but these lists and runs nothing from this repository.
- **A "safe" model** has a license written by its author that covers the weights. **A "gray" model** has an incomplete license: it only covers the
  code, or the original model. The list says why. No new gray model is accepted.
- A license is what the author declares. It is not a guarantee about the data the model was trained on.

**Suggest or correct**: [CONTRIBUTING.md](CONTRIBUTING.md). **Write your own list** in the same format: [FORMAT.md](FORMAT.md).

**You are the author of a model and want it removed or corrected?** Write to metalspace.dev+cutaway@gmail.com, or open a "Removal" issue. You do not have to give a reason.
The model is removed first; discussion comes after.
