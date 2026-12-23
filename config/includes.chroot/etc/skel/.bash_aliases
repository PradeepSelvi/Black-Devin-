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
