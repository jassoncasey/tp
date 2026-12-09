# tp (tinyproof)

A small proof assistant for learning how proof assistants work.
Equational logic over constants, variables, and functions; five
rules (refl, symm, trans, cong, subst); user-defined axioms and
checked theorems; modules with qualified names; an editor panel
that shows the state of a proof as you write it.

## Use

```
./tp FILE...            check files; no FILE or - reads stdin
./tp --at LINE FILE     state at LINE: goal, steps, errors, scope
./tp --name PATH -      check stdin as the file PATH (for editors)
./tp -h                 usage
man ./man/tp.1          manual
scripts/fetch-etp       fetch ETP data into data/etp (pinned commit)
tests/run               test suite (needs the ETP data)
```

Exit status: 0 all proofs check, 1 a proof fails, 2 usage, input, or
syntax error. Requires Python 3.10 or later; no dependencies.
Imports read only `.tp` files, so a file you check cannot make `tp`
quote other files in its messages.

## Example

```
fun mul/2 infixl 70 "*"
const e

axiom left_id (x): e * x = x

theorem t (x): x = e * x
proof
  1. e * x = x  by left_id
  2. x = e * x  by symm 1
qed
```

```
$ ./tp t.tp
t.tp:6: proved t
```

## Editor

`editor/vim` is a Vim and Neovim package for `.tp` files:

- Highlighting. Each citation is colored like its definition: axioms
  `tpAxiomName`, theorems `tpTheoremName`, conjectures
  `tpConjectureName`.
- `:TpPanel` toggles a split showing the state at the cursor as you
  type: the open theorem and its steps, errors, facts in scope,
  imports. Errors also go to the location list (`:lnext`, `:lopen`).
  The panel runs `tp --at LINE`, which works from any editor.
- `g:tp_panel` is `'right'` (default) or `'bottom'`;
  `g:tp_panel_size` is its width or height. In Neovim,
  `vim.g.tp_panel = 'bottom'`.

Link the package into a package directory:

```
mkdir -p ~/.vim/pack/tp/start
ln -s "$PWD/editor/vim" ~/.vim/pack/tp/start/tp      # Vim
mkdir -p ~/.local/share/nvim/site/pack/tp/start
ln -s "$PWD/editor/vim" ~/.local/share/nvim/site/pack/tp/start/tp
```

## More

- `DESIGN.md`: goals, principles, architecture, milestones.
- `INDEX.md`: every file and directory.
- `theories/`: algebra library and problems; `theories/etp/`:
  problems from the Equational Theories Project.

## License

Apache-2.0 (`LICENSE`).
