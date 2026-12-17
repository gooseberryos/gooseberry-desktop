# Gooseberry OS: colours in the terminal. Debian's ~/.bashrc already gives
# the coloured prompt and `ls`; this adds the other everyday tools. It is
# read by ~/.bashrc; add your own aliases below.

if [ -x /usr/bin/dircolors ]; then
    alias grep='grep --color=auto'
    alias fgrep='fgrep --color=auto'
    alias egrep='egrep --color=auto'
    alias diff='diff --color=auto'
    alias ip='ip -color=auto'
fi
# compiler errors and warnings in colour
export GCC_COLORS='error=01;31:warning=01;35:note=01;36:caret=01;32:locus=01:quote=01'
