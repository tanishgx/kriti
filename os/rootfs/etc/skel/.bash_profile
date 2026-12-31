[ -f ~/.bashrc ] && . ~/.bashrc
export DISPLAY=:99
# On a sharp screen the usual letters are tiny, so take ones twice the size.
if [ "$TERM" = linux ] && [ "$(tput lines)" -gt 80 ]; then setfont Uni2-Terminus32x16 2>/dev/null; fi
# The first screen starts Kriti. The others (Ctrl+Alt+F2…) stay plain shells, so
# there is always a way in if she doesn't start.
[ "$(tty)" = /dev/tty1 ] && kriti
