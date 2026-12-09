# tp (tinyproof)

A small proof assistant for learning how proof assistants work.
Equational logic over constants, variables, and functions; five
rules (refl, symm, trans, cong, subst); user-defined axioms and
checked theorems; modules with qualified names; an editor panel
that shows the state of a proof as you write it.

## Use

```
./tp FILE...            check files; no FILE or - reads stdin
./tp --at LINE FILE     state at LINE: goal, proof so far, errors
./tp --tree NAME FILE   derivation of theorem NAME as a tree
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

A conjecture is proved by name, so its statement is not copied:

```
conjecture t (x): x = e * x
proof t
  1. e * x = x  by left_id
  2. x = e * x  by symm 1
qed
```

A file that imports the conjecture's module writes `proof m.t`;
`theories/etp/eq14_eq29_proof.tp` is an example.

## Editor

`editor/vim` is a Vim and Neovim package for `.tp` files. Each
citation is highlighted like its definition: axioms `tpAxiomName`,
theorems `tpTheoremName`, conjectures `tpConjectureName`.

### The state panel

`:TpPanel` in a `.tp` buffer opens a split that follows the cursor
and your edits, unsaved ones included. It shows:

- `goal`: the theorem being proved and the proof built so far, as
  trees. Each step is a node labeled with its number and rule; cited
  axioms and theorems are leaves. Steps no later step uses yet are
  separate trees; when the proof is done they join into one.
- `errors`: every error in the file, also in the location list
  (`:lnext`, `:lopen`).
- `in scope`: axioms, proved theorems, and open conjectures above
  the cursor; `imported`: modules by alias.

For example, with the cursor on step 2 of `left_0` in
`theories/abelian.tp`:

```
goal left_0 (x): 0 + x = x
  0 + x = x + 0      1. subst [x := 0, y := x]
  +-- x + y = y + x  axiom comm
  x + 0 = x          2. axiom right_0
```

Commands and settings:

```
:TpPanel                toggle the panel
:TpPanel bottom         open it below (or move it there)
:TpPanel right 80       open it to the right, 80 columns wide
:resize 25              resize it from inside it (bottom)
:vertical resize 80     resize it from inside it (right)
```

`CTRL-W +`, `CTRL-W -`, `CTRL-W <`, `CTRL-W >`, and the mouse also
resize it. Defaults go in your `vimrc` (`let g:tp_panel = 'bottom'`)
or `init.lua` (`vim.g.tp_panel = 'bottom'`): `g:tp_panel` is
`'right'` (default) or `'bottom'`, and `g:tp_panel_size` is the
width or height (64 or 12). The panel runs `tp --at LINE`, so any
editor can show the same view.

### Install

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
- `theories/`: algebra library and problems, from semigroups and
  quasigroups to rings, lattices, and Boolean and Heyting algebras;
  `theories/README.md` describes each and how they relate.
  `theories/etp/`: problems from the Equational Theories Project.

## License

Apache-2.0 (`LICENSE`).
