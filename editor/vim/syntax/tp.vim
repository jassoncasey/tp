" Vim syntax file for tinyproof (.tp); see man/tp.1.

if exists('b:current_syntax')
  finish
endif

" Names may hold '.' (qualified) and "'"; see tp#refs for citations.
syntax iskeyword @,48-57,_,192-255,.,39

syntax keyword tpStatement const fun axiom theorem conjecture import
syntax keyword tpBlock     proof qed
syntax keyword tpKeyword   by as hiding
syntax keyword tpFixity    infix infixl infixr prefix
syntax keyword tpRule      refl symm trans cong

syntax match  tpComment /#.*/ contains=@Spell
syntax region tpString  start=/"/ end=/"/ oneline
syntax match  tpStep    /^\s*\d\+\./
syntax match  tpNumber  /\<\d\+\>/
syntax match  tpAssign  /:=/
syntax match  tpAxiomName      /\%(\<axiom\s\+\)\@<=\h\w*'*/
syntax match  tpTheoremName    /\%(\<theorem\s\+\)\@<=\h\w*'*/
syntax match  tpConjectureName /\%(\<conjecture\s\+\)\@<=\h\w*'*/
syntax match  tpProofTarget    /\%(\<proof\s\+\)\@<=\h[[:alnum:]_.]*'*/

highlight default link tpStatement Statement
highlight default link tpBlock     Keyword
highlight default link tpKeyword   Keyword
highlight default link tpFixity    StorageClass
highlight default link tpRule      Function
highlight default link tpComment   Comment
highlight default link tpString    String
highlight default link tpStep      Label
highlight default link tpNumber    Number
highlight default link tpAssign    Operator
highlight default link tpAxiomName      Type
highlight default link tpAxiomRef       tpAxiomName
highlight default link tpTheoremName    Identifier
highlight default link tpTheoremRef     tpTheoremName
highlight default link tpConjectureName Todo
highlight default link tpConjectureRef  tpConjectureName
highlight default link tpProofTarget    tpConjectureName

call tp#refs()

let b:current_syntax = 'tp'
