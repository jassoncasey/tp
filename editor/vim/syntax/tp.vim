" Vim syntax file for tinyproof (.tp); see man/tp.1.

if exists('b:current_syntax')
  finish
endif

syntax keyword tpStatement const fun axiom theorem conjecture import
syntax keyword tpBlock     proof qed
syntax keyword tpKeyword   by as hiding
syntax keyword tpFixity    infix infixl infixr prefix
syntax keyword tpRule      refl symm trans cong subst

syntax match  tpComment /#.*/ contains=@Spell
syntax region tpString  start=/"/ end=/"/ oneline
syntax match  tpStep    /^\s*\d\+\./
syntax match  tpNumber  /\<\d\+\>/
syntax match  tpAssign  /:=/
syntax match  tpName
      \ /\%(\<\%(axiom\|theorem\|conjecture\)\s\+\)\@<=\h\w*'*/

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
highlight default link tpName      Identifier

let b:current_syntax = 'tp'
