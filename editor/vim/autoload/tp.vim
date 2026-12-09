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

" Citations: each axiom and theorem name, in this buffer and, with
" its module's prefix, in the modules it imports, is highlighted
" like its definition. tp#refs rescans when the buffer changes.

let s:def = '^\(axiom\|theorem\)\s\+\(\h\w*''*\)'
let s:import = '^import\s\+"\([^"]*\)"\%(\s\+as\s\+\(\h\w*\)\)\='

function! tp#refs() abort
  let l:names = s:defs(getline(1, '$'), '')
  for [l:path, l:alias] in s:imports(getline(1, '$'))
    let l:more = s:defs(filereadable(l:path) ? readfile(l:path) : [],
          \ l:alias . '.')
    call extend(l:names.axiom, l:more.axiom)
    call extend(l:names.theorem, l:more.theorem)
  endfor
  call s:keywords('tpAxiomRef', l:names.axiom)
  call s:keywords('tpTheoremRef', l:names.theorem)
endfunction

function! s:defs(lines, prefix) abort
  let l:names = {'axiom': [], 'theorem': []}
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
