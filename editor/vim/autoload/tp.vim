" tinyproof state panel. A split beside a .tp buffer shows the state
" at the cursor (tp --at); it follows edits and cursor moves, and the
" file's errors go to the window's location list (:lnext, :lopen).
" g:tp_command overrides the tp beside this package. g:tp_panel is
" 'right' (default) or 'bottom'; g:tp_panel_size is its width or height.
" :TpPanel [right|bottom] [SIZE] opens it there, replacing an open one.

let s:tp = fnamemodify(resolve(expand('<sfile>:p')), ':h:h:h:h') . '/tp'

function! tp#toggle(args) abort
  let l:open = exists('b:tp_panel') && bufwinnr(b:tp_panel) > 0
  if l:open
    execute bufwinnr(b:tp_panel) . 'close'
  endif
  if l:open && empty(a:args)
    return
  endif
  let l:src = win_getid()
  let l:panel = s:open_panel(split(a:args))
  call win_gotoid(l:src)
  let b:tp_panel = l:panel
  augroup tp
    autocmd! * <buffer>
    autocmd TextChanged,TextChangedI,CursorMoved,CursorMovedI <buffer>
          \ call s:schedule()
  augroup END
  call tp#update()
endfunction

function! tp#complete(...) abort
  return ['right', 'bottom']
endfunction

function! s:open_panel(args) abort
  let l:where = filter(copy(a:args), 'v:val =~# "^\\a"')
  let l:sizes = filter(copy(a:args), 'v:val =~# "^\\d\\+$"')
  let l:bottom = get(l:where, 0, get(g:, 'tp_panel', 'right')) ==# 'bottom'
  let l:size = get(l:sizes, 0, get(g:, 'tp_panel_size', l:bottom ? 12 : 64))
  execute 'botright ' . l:size . (l:bottom ? 'new' : 'vnew')
  setlocal buftype=nofile bufhidden=wipe noswapfile nobuflisted
  setlocal nonumber norelativenumber nomodifiable winfixwidth winfixheight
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
  let l:end = index(l:rows, '')
  let l:rows = l:end < 0 ? l:rows : l:rows[: l:end - 1]
  return map(filter(l:rows, 'v:val !=# "  (none)"'),
        \ 'substitute(v:val, "^  ", "", "")')
endfunction

function! s:show(buf, lines) abort
  call setbufvar(a:buf, '&modifiable', 1)
  silent call deletebufline(a:buf, 1, '$')
  call setbufline(a:buf, 1, a:lines)
  call setbufvar(a:buf, '&modifiable', 0)
endfunction

" Citations: each axiom, theorem, and conjecture name, in this buffer and, with
" its module's prefix, in the modules it imports, is highlighted
" like its definition. tp#refs rescans when the buffer changes.

let s:def = '^\(axiom\|theorem\|conjecture\)\s\+\(\h\w*''*\)'
let s:import = '^import\s\+"\([^"]*\)"\%(\s\+as\s\+\(\h\w*\)\)\='

function! tp#refs() abort
  let l:names = s:defs(getline(1, '$'), '')
  for [l:path, l:alias] in s:imports(getline(1, '$'))
    let l:more = s:defs(filereadable(l:path) ? readfile(l:path) : [],
          \ l:alias . '.')
    call extend(l:names.axiom, l:more.axiom)
    call extend(l:names.theorem, l:more.theorem)
    call extend(l:names.conjecture, l:more.conjecture)
  endfor
  call s:keywords('tpAxiomRef', l:names.axiom)
  call s:keywords('tpTheoremRef', l:names.theorem)
  call s:keywords('tpConjectureRef', l:names.conjecture)
endfunction

function! s:defs(lines, prefix) abort
  let l:names = {'axiom': [], 'theorem': [], 'conjecture': []}
  for l:m in map(copy(a:lines), 'matchlist(v:val, s:def)')
    if !empty(l:m)
      call add(l:names[l:m[1]], a:prefix . l:m[2])
    endif
  endfor
  return l:names
endfunction

function! s:imports(lines) abort
  let l:dir = expand('%:p:h')
  let l:ms = filter(map(copy(a:lines), 'matchlist(v:val, s:import)'),
        \ '!empty(v:val)')
  return map(l:ms, '[l:dir . "/" . v:val[1],'
        \ . ' empty(v:val[2]) ? fnamemodify(v:val[1], ":t:r") : v:val[2]]')
endfunction

function! s:keywords(group, names) abort
  execute 'silent! syntax clear' a:group
  if !empty(a:names)
    execute 'syntax keyword' a:group join(a:names)
  endif
endfunction
