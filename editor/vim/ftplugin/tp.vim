" tinyproof: :TpPanel toggles the state panel for this buffer.

if exists('b:did_ftplugin')
  finish
endif
let b:did_ftplugin = 1

command! -buffer TpPanel call tp#toggle()
let b:undo_ftplugin = 'delcommand TpPanel'
