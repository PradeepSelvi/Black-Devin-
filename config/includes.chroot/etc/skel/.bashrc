# ~/.bashrc: executed by bash(1) for non-login shells.
# Default shell configuration for Black Devin users.

# If not running interactively, don't do anything
case $- in
    *i*) ;;
      *) return;;
esac

# History settings (privacy-conscious defaults; edit HISTSIZE if you want more)
HISTCONTROL=ignoreboth
HISTSIZE=2000
HISTFILESIZE=4000
shopt -s histappend

# Keep window size accurate
shopt -s checkwinsize

# Better less behavior
[ -x /usr/bin/lesspipe ] && eval "$(SHELL=/bin/sh lesspipe)"

# Colorized prompt
if [ -x /usr/bin/tput ] && tput setaf 1 >&/dev/null; then
    if [ "${EUID:-$(id -u)}" -eq 0 ]; then
        PS1='\[\033[01;31m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\]# '
    else
        PS1='\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\]\$ '
    fi
else
    PS1='\u@\h:\w\$ '
fi

# Set xterm title
case "$TERM" in
xterm*|rxvt*)
    PS1="\[\e]0;\u@\h: \w\a\]$PS1"
    ;;
*)
    ;;
esac

# Enable color support for ls/grep
if [ -x /usr/bin/dircolors ]; then
    test -r ~/.dircolors && eval "$(dircolors -b ~/.dircolors)" || eval "$(dircolors -b)"
    alias ls='ls --color=auto'
    alias grep='grep --color=auto'
    alias fgrep='fgrep --color=auto'
    alias egrep='egrep --color=auto'
fi

# Load user aliases
if [ -f ~/.bash_aliases ]; then
    . ~/.bash_aliases
fi

# Enable programmable bash completion
if ! shopt -oq posix; then
    if [ -f /usr/share/bash-completion/bash_completion ]; then
        . /usr/share/bash-completion/bash_completion
    elif [ -f /etc/bash_completion ]; then
        . /etc/bash_completion
    fi
fi

# Default editor
export EDITOR=vim
export VISUAL=vim

# Initialize Starship prompt if installed
if command -v starship >/dev/null 2>&1; then
    eval "$(starship init bash)"
fi
