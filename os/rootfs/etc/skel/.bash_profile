[ -f ~/.bashrc ] && . ~/.bashrc
export DISPLAY=:99
[ "$TERM" = linux ] && /usr/local/lib/kriti/font 2>/dev/null
# The first screen starts Kriti. The others (Ctrl+Alt+F2…) stay plain shells, so
# there is always a way in if she doesn't start.
[ "$(tty)" = /dev/tty1 ] && kriti
