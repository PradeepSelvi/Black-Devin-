# Black Devin default shell aliases

# Navigation & listing
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'
alias ..='cd ..'
alias ...='cd ../..'

# Safety & convenience
alias rm='rm -i'
alias cp='cp -i'
alias mv='mv -i'
alias df='df -h'
alias du='du -h'
alias free='free -h'

# Networking & privacy helpers
alias myip='curl -s https://api.ipify.org; echo'
alias torip='torsocks curl -s https://check.torproject.org/api/ip; echo'
alias ports='sudo ss -tulpn'

# System / kernel quick checks
alias sysinfo='fastfetch'
alias klog='sudo dmesg -T | tail -n 50'

# Modern CLI & lab helpers (guarded for core/minimal builds)
command -v batcat >/dev/null 2>&1 && alias bat='batcat'
command -v fdfind >/dev/null 2>&1 && alias fd='fdfind'
command -v eza >/dev/null 2>&1 && alias ll='eza -la --group-directories-first'
command -v nvim >/dev/null 2>&1 && alias v='nvim'
command -v firefox-lab >/dev/null 2>&1 && alias lab-browser='firefox-lab &'
