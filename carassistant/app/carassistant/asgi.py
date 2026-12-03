"""The application as the server runs it: the app, with the plugin-service proxy in front (proxy.py) and the request line of the log level debug around
both (logsetup.RequestLog), and the diagnosis around everything (diag.Watch)."""

from .diag import Watch
from .logsetup import RequestLog
from .proxy import PluginProxy
from .web import app as _app

app = Watch(RequestLog(PluginProxy(_app)))
