# tp (tinyproof)

A small proof assistant for learning how proof assistants work.
Equational logic over constants, variables, and functions; five
rules (refl, symm, trans, cong, subst); user-defined axioms and
checked theorems; modules with qualified names.

## Use

```
./tp FILE...            check files; no FILE or - reads stdin
./tp -h                 usage
man ./man/tp.1          manual
scripts/fetch-etp       fetch ETP data into data/etp (pinned commit)
tests/run               test suite (needs the ETP data)
```

Exit status: 0 all proofs check, 1 a proof fails, 2 usage, input, or
syntax error. Requires Python 3.10 or later; no dependencies.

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

`editor/vim` is a Vim and Neovim package for `.tp` files: syntax
highlighting, where each citation is colored like its definition
(axioms `tpAxiomName`, theorems `tpTheoremName`, conjectures
`tpConjectureName`), and `:TpPanel`, a split that shows the state at the
cursor (facts in scope, the open theorem's steps, errors) as you
type. Errors also go to the location list (`:lnext`, `:lopen`).
`let g:tp_panel = 'bottom'` puts the panel below instead of to the
right; `g:tp_panel_size` sets its width or height.
The panel runs `tp --at LINE`, which works from any editor or shell.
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
