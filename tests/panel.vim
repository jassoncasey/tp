" Vim panel smoke test, run by tests/run: writes the panel to $TP_OUT.
edit theories/abelian.tp
call cursor(15, 1)
TpPanel
call writefile(getbufline(b:tp_panel, 1, '$'), $TP_OUT)
qa!
