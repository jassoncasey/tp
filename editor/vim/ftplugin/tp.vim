" tinyproof: :TpPanel [right|bottom] [SIZE] toggles the state panel.

if exists('b:did_ftplugin')
  finish
endif
let b:did_ftplugin = 1

command! -buffer -nargs=* -complete=customlist,tp#complete TpPanel
      \ call tp#toggle(<q-args>)
let b:undo_ftplugin = 'delcommand TpPanel | autocmd! tp_refs * <buffer>'

augroup tp_refs
  autocmd! * <buffer>
  autocmd TextChanged,InsertLeave,BufWritePost <buffer> call tp#refs()
augroup END
