# Password Strength Checker

A single-page web app that rates a password as **Weak**, **Medium** or **Strong** using two trained models:

- `models/password_model.h5`: Keras neural network (5 inputs, 32 and 16 hidden units, 3 outputs)
- `models/password_model.pkl`: scikit-learn decision tree

Both run entirely in the browser (`index.html`), so passwords never leave the device. The neural network's weights are embedded in the page, and the tree is re-implemented in JavaScript.

## Features used by the models

`length`, `uppercase`, `lowercase`, `digits`, `special` (character counts).

## Run locally

Open `index.html` in a browser. No build step.

## Deploy with GitHub Pages

Settings → Pages → Source: *Deploy from a branch* → `main` / `(root)`.

## Notes
ahan 
- Both models depend mostly on length, so repetitive or common passwords can score high. The page shows a separate advisory note for the obvious cases.
- `scripts/extract_h5_weights.py` shows how the weights were read from the `.h5` file without TensorFlow.
- Only load `.pkl` files you trust: pickle can execute code on load.
=======

