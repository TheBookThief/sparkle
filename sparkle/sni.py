"""Minimal StatusNotifierItem (tray icon) over D-Bus; no libappindicator needed.
Left/right click -> on_activate(). Shown by the ubuntu-appindicators extension in the top bar."""
from gi.repository import Gio, GLib

XML = """<node><interface name="org.kde.StatusNotifierItem">
<property name="Category" type="s" access="read"/><property name="Id" type="s" access="read"/>
<property name="Title" type="s" access="read"/><property name="Status" type="s" access="read"/>
<property name="IconName" type="s" access="read"/><property name="ItemIsMenu" type="b" access="read"/>
<property name="Menu" type="o" access="read"/><property name="WindowId" type="i" access="read"/>
<method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
<method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
<method name="ContextMenu"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
<method name="Scroll"><arg type="i" direction="in"/><arg type="s" direction="in"/></method>
<signal name="NewIcon"/><signal name="NewStatus"><arg type="s"/></signal></interface></node>"""


class TrayIcon:
    def __init__(self, on_activate, icon="weather-clear-night-symbolic", title="Sparkle"):
        self.on_activate, self.icon, self.title = on_activate, icon, title
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.name = f"org.kde.StatusNotifierItem-{__import__('os').getpid()}-1"
        Gio.bus_own_name_on_connection(self.bus, self.name, Gio.BusNameOwnerFlags.NONE, None, None)
        node = Gio.DBusNodeInfo.new_for_xml(XML)
        self.bus.register_object("/StatusNotifierItem", node.interfaces[0], self._call, self._get, None)
        self.bus.call_sync("org.kde.StatusNotifierWatcher", "/StatusNotifierWatcher", "org.kde.StatusNotifierWatcher",
                           "RegisterStatusNotifierItem", GLib.Variant("(s)", (self.name,)), None,
                           Gio.DBusCallFlags.NONE, -1, None)

    def _get(self, conn, sender, path, iface, prop):
        vals = {"Category": GLib.Variant("s", "ApplicationStatus"), "Id": GLib.Variant("s", "sparkle"),
                "Title": GLib.Variant("s", self.title), "Status": GLib.Variant("s", "Active"),
                "IconName": GLib.Variant("s", self.icon), "ItemIsMenu": GLib.Variant("b", False),
                "Menu": GLib.Variant("o", "/NO_DBUSMENU"), "WindowId": GLib.Variant("i", 0)}
        return vals.get(prop)

    def _call(self, conn, sender, path, iface, method, params, invocation):
        if method in ("Activate", "SecondaryActivate", "ContextMenu"):
            GLib.idle_add(self.on_activate)
        invocation.return_value(None)

    def set_icon(self, name):
        self.icon = name
        self.bus.emit_signal(None, "/StatusNotifierItem", "org.kde.StatusNotifierItem", "NewIcon", None)
