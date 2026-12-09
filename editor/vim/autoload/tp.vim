" tinyproof state panel. A split beside a .tp buffer shows the state
" at the cursor (tp --at); it follows edits and cursor moves, and the
" file's errors go to the window's location list (:lnext, :lopen).
" g:tp_command overrides the tp beside this package.

let s:tp = fnamemodify(resolve(expand('<sfile>:p')), ':h:h:h:h') . '/tp'

function! tp#toggle() abort
  if exists('b:tp_panel') && bufwinnr(b:tp_panel) > 0
    execute bufwinnr(b:tp_panel) . 'close'
    return
  endif
  let l:src = win_getid()
  let l:panel = s:open_panel()
  call win_gotoid(l:src)
  let b:tp_panel = l:panel
  augroup tp
    autocmd! * <buffer>
    autocmd TextChanged,TextChangedI,CursorMoved,CursorMovedI <buffer>
          \ call s:schedule()
  augroup END
  call tp#update()
endfunction

function! s:open_panel() abort
  execute 'botright ' . get(g:, 'tp_panel_width', 64) . 'vnew'
  setlocal buftype=nofile bufhidden=wipe noswapfile nobuflisted
  setlocal nonumber norelativenumber nomodifiable winfixwidth
  syntax match Title /^\S.*/
  syntax match ErrorMsg /^  error .*/
  return bufnr('%')
endfunction

function! s:schedule() abort
  if exists('b:tp_timer')
    call timer_stop(b:tp_timer)
  endif
  let b:tp_timer = timer_start(150, {_ -> tp#update()})
endfunction

function! tp#update() abort
  if &filetype !=# 'tp' || !exists('b:tp_panel')
        \ || bufwinnr(b:tp_panel) < 0
    return
  endif
  let l:out = systemlist(s:command(), getline(1, '$'))
  call s:show(b:tp_panel, l:out)
  call setloclist(0, [], 'r', {'title': 'tp', 'efm': '%f:%l:%c: %m',
        \ 'lines': s:errors(l:out)})
endfunction

function! s:command() abort
  let l:name = expand('%:p')
  let l:args = ['--at', line('.')]
        \ + (empty(l:name) ? [] : ['--name', l:name]) + ['-']
  let l:tp = get(g:, 'tp_command', s:tp)
  return join(map([l:tp] + l:args, 'shellescape(v:val)'))
endfunction

function! s:errors(out) abort
  let l:at = index(a:out, 'errors')
  let l:rows = l:at < 0 ? [] : a:out[l:at + 1 :]
  return map(filter(l:rows, 'v:val !=# "  (none)"'),
        \ 'substitute(v:val, "^  ", "", "")')
endfunction

function! s:show(buf, lines) abort
  call setbufvar(a:buf, '&modifiable', 1)
  silent call deletebufline(a:buf, 1, '$')
  call setbufline(a:buf, 1, a:lines)
  call setbufvar(a:buf, '&modifiable', 0)
endfunction
