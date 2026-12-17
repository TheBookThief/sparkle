"""Minimal StatusNotifierItem (tray icon) + com.canonical.dbusmenu over D-Bus; no libappindicator needed.

The ubuntu-appindicators extension only shows an item once it has a real menu (Menu != /NO_DBUSMENU),
and a left click opens that menu, so the menu is the primary interaction surface."""
import os
from gi.repository import Gio, GLib

ITEM_XML = """<node><interface name="org.kde.StatusNotifierItem">
<property name="Category" type="s" access="read"/><property name="Id" type="s" access="read"/>
<property name="Title" type="s" access="read"/><property name="Status" type="s" access="read"/>
<property name="IconName" type="s" access="read"/><property name="IconThemePath" type="s" access="read"/><property name="ItemIsMenu" type="b" access="read"/>
<property name="Menu" type="o" access="read"/><property name="WindowId" type="i" access="read"/>
<method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
<method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
<method name="ContextMenu"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
<method name="Scroll"><arg type="i" direction="in"/><arg type="s" direction="in"/></method>
<signal name="NewIcon"/><signal name="NewStatus"><arg type="s"/></signal></interface></node>"""

MENU_XML = """<node><interface name="com.canonical.dbusmenu">
<property name="Version" type="u" access="read"/><property name="TextDirection" type="s" access="read"/>
<property name="Status" type="s" access="read"/><property name="IconThemePath" type="as" access="read"/>
<method name="GetLayout"><arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/>
<arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/></method>
<method name="GetGroupProperties"><arg type="ai" direction="in"/><arg type="as" direction="in"/>
<arg type="a(ia{sv})" direction="out"/></method>
<method name="GetProperty"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/></method>
<method name="Event"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/><arg type="u" direction="in"/></method>
<method name="EventGroup"><arg type="a(isvu)" direction="in"/><arg type="ai" direction="out"/></method>
<method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
<method name="AboutToShowGroup"><arg type="ai" direction="in"/><arg type="ai" direction="out"/><arg type="ai" direction="out"/></method>
<signal name="ItemsPropertiesUpdated"><arg type="a(ia{sv})"/><arg type="a(ia{sv}as)"/></signal>
<signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
<signal name="ItemActivationRequested"><arg type="i"/><arg type="u"/></signal></interface></node>"""

ITEM_PATH, MENU_PATH = "/StatusNotifierItem", "/MenuBar"
ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")


class TrayIcon:
    """`menu_items()` returns a list of (label, callback); label None = separator. Re-read on every menu open."""

    def __init__(self, menu_items, on_activate=None, icon="sparkle-on-symbolic", title="Sparkle"):
        self.menu_items, self.on_activate, self.icon, self.title = menu_items, on_activate, icon, title
        self.revision = 1
        self._items = []
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.name = f"org.kde.StatusNotifierItem-{os.getpid()}-1"
        Gio.bus_own_name_on_connection(self.bus, self.name, Gio.BusNameOwnerFlags.NONE, None, None)
        self.bus.register_object(ITEM_PATH, Gio.DBusNodeInfo.new_for_xml(ITEM_XML).interfaces[0],
                                 self._item_call, self._item_get, None)
        self.bus.register_object(MENU_PATH, Gio.DBusNodeInfo.new_for_xml(MENU_XML).interfaces[0],
                                 self._menu_call, self._menu_get, None)
        self._refresh()
        # register with the path form: the extension then uses our unique bus name, avoiding any
        # race with well-known-name acquisition
        self.bus.call_sync("org.kde.StatusNotifierWatcher", "/StatusNotifierWatcher", "org.kde.StatusNotifierWatcher",
                           "RegisterStatusNotifierItem", GLib.Variant("(s)", (ITEM_PATH,)), None,
                           Gio.DBusCallFlags.NONE, -1, None)

    # -- item ------------------------------------------------------------
    def _item_get(self, conn, sender, path, iface, prop):
        vals = {"Category": GLib.Variant("s", "ApplicationStatus"), "Id": GLib.Variant("s", "sparkle"),
                "Title": GLib.Variant("s", self.title), "Status": GLib.Variant("s", "Active"),
                "IconName": GLib.Variant("s", self._icon_path()), "IconThemePath": GLib.Variant("s", ICON_DIR), "ItemIsMenu": GLib.Variant("b", True),
                "Menu": GLib.Variant("o", MENU_PATH), "WindowId": GLib.Variant("i", 0)}
        return vals.get(prop)

    def _item_call(self, conn, sender, path, iface, method, params, invocation):
        if method in ("Activate", "SecondaryActivate") and self.on_activate:   # e.g. second launch from app search
            GLib.idle_add(self.on_activate)
        invocation.return_value(None)

    def _icon_path(self):
        # absolute path: the extension supports it and it avoids theme-lookup quirks for out-of-theme icons
        return os.path.join(ICON_DIR, "hicolor/scalable/status", self.icon + ".svg")

    def set_icon(self, name):
        self.icon = name
        self.bus.emit_signal(None, ITEM_PATH, "org.kde.StatusNotifierItem", "NewIcon", None)
        self.bus.emit_signal(None, ITEM_PATH, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                             GLib.Variant("(sa{sv}as)", ("org.kde.StatusNotifierItem", {"IconName": GLib.Variant("s", self._icon_path())}, [])))

    # -- menu ------------------------------------------------------------
    def _refresh(self):
        self._items = self.menu_items()

    def refresh_menu(self):
        self._refresh()
        self.revision += 1
        self.bus.emit_signal(None, MENU_PATH, "com.canonical.dbusmenu", "LayoutUpdated",
                             GLib.Variant("(ui)", (self.revision, 0)))

    def _props(self, i):
        label, _cb = self._items[i]
        if label is None:
            return {"type": GLib.Variant("s", "separator")}
        return {"label": GLib.Variant("s", label), "enabled": GLib.Variant("b", True),
                "visible": GLib.Variant("b", True)}

    def _menu_get(self, conn, sender, path, iface, prop):
        return {"Version": GLib.Variant("u", 3), "TextDirection": GLib.Variant("s", "ltr"),
                "Status": GLib.Variant("s", "normal"), "IconThemePath": GLib.Variant("as", [])}.get(prop)

    def _menu_call(self, conn, sender, path, iface, method, params, invocation):
        a = params.unpack()
        if method == "GetLayout":
            self._refresh()
            kids = [GLib.Variant("(ia{sv}av)", (i + 1, self._props(i), [])) for i in range(len(self._items))]
            root = (0, {"children-display": GLib.Variant("s", "submenu")}, kids)
            invocation.return_value(GLib.Variant("(u(ia{sv}av))", (self.revision, root)))
        elif method == "GetGroupProperties":
            ids = a[0] or [i + 1 for i in range(len(self._items))]
            invocation.return_value(GLib.Variant("(a(ia{sv}))", ([(i, self._props(i - 1)) for i in ids if 0 < i <= len(self._items)],)))
        elif method == "GetProperty":
            invocation.return_value(GLib.Variant("(v)", (GLib.Variant("s", ""),)))
        elif method == "Event":
            if a[1] == "clicked" and 0 < a[0] <= len(self._items) and self._items[a[0] - 1][1]:
                GLib.idle_add(self._items[a[0] - 1][1])
            invocation.return_value(None)
        elif method == "EventGroup":
            invocation.return_value(GLib.Variant("(ai)", ([],)))
        elif method == "AboutToShow":
            invocation.return_value(GLib.Variant("(b)", (True,)))
        elif method == "AboutToShowGroup":
            invocation.return_value(GLib.Variant("(aiai)", ([], [])))
        else:
            invocation.return_value(None)
