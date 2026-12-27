// lost.html: "Hub" leads to the hub's page — the same host, its own port (files.js HUB)
document.getElementById("hub").href = `${location.protocol}//${location.hostname}:${document.documentElement.dataset.hubPort}/`;
