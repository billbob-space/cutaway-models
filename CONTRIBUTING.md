# Contributing

## What is accepted
1. **A license written by the author that covers the weights**, at a public address: the model card, the release, or a signed reply by the author. The license of the
   code is not enough. Neither is that of a site that copied the file.
2. **A license that allows commercial use.** Cutaway is a paid app. "Research only" and "non-commercial" are refused.
3. **A clear origin.** If the model comes from another one (extracted, fine-tuned, converted), that other model's license must allow it too: give its address. A model of
   unknown origin, or taken from software without its publisher's consent, is refused, whatever its card says.
4. **The author's own address**, in `https`, with the size and SHA-256 checksum of each file. Prefer a fixed address (version or commit number).
5. **A family and a recipe the app knows**: see [FORMAT.md](FORMAT.md).

No model, no code and no music in a proposal.

## How to do it
1. Edit `models.json`. Set `date` to today.
2. Run the check: `python3 check.py models.json`. There is nothing to install and it does not use the internet.
3. Open a pull request and fill in the template. The same check runs by itself and gives the reason for each refusal. Every code is explained in [FORMAT.md](FORMAT.md#refusals).

The check looks at the form. **A person then opens the proof and reads it** before accepting. A green check is therefore not an acceptance.

For the maintainer: first look at which files change. **If the proposal touches anything other than `models.json`, its green check proves nothing**: it may have changed
the check itself. Run it again on your own computer, with the `check.py` already in place. In the repository settings, require your approval before running
actions for any outside contributor.

An accepted model appears in the app among those to try. The order of the recommended models comes with the app, not from this list.

**An address no longer answers?** Change `url` only. `path`, `size` and `sha256` stay the same: it is the same file.

## Asking for a removal
Write to metalspace.dev+cutaway@gmail.com, or open a "Removal" issue. The author does not have to give a reason: the model is removed first. Anyone else says what the problem is.

For the maintainer: delete the weights **and** every separation that uses them, change `date`, run the check, publish. The app stops offering the model the next time
it reads the list; it deletes nothing on people's computers.
