[ -f ~/.bashrc ] && . ~/.bashrc
export DISPLAY=:99
# The first screen starts Kriti. The others (Ctrl+Alt+F2…) stay plain shells, so
# there is always a way in if she doesn't start.
[ "$(tty)" = /dev/tty1 ] && kriti
