// Black Devin Cyber Lab Profile - Auto-proxy for local intercepting proxy (127.0.0.1:8080)
// Managed dynamically by /usr/local/bin/firefox-lab (0=direct when no proxy is listening, 1=manual when :8080 is active).
user_pref("network.proxy.type", 0);
user_pref("network.proxy.http", "127.0.0.1");
user_pref("network.proxy.http_port", 8080);
user_pref("network.proxy.ssl", "127.0.0.1");
user_pref("network.proxy.ssl_port", 8080);
user_pref("network.proxy.no_proxies_on", "");
user_pref("network.proxy.allow_hijacking_localhost", true);
user_pref("dom.security.https_only_mode", false);
user_pref("security.enterprise_roots.enabled", true);
user_pref("browser.startup.homepage", "about:blank");
