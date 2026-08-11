import logging
import threading
import time
import os
import platform

logger = logging.getLogger(__name__)

class BluetoothMonitor:
    def __init__(self):
        self.current_track = {
            "title": "",
            "artist": "",
            "album": "",
            "player": "",
            "status": "Stopped"
        }
        self.callbacks = []
        self._running = False
        self._thread = None
        self.is_mock = platform.system() == "Windows" or platform.system() == "Darwin"
        self.current_player_path = None

    def register_callback(self, callback):
        """Register a function to be called when media changes."""
        self.callbacks.append(callback)

    def _notify_callbacks(self):
        for cb in self.callbacks:
            try:
                cb(self.current_track)
            except Exception as e:
                logger.error(f"Error in bluetooth callback: {e}")

    def start(self):
        if self._running:
            return
        self._running = True
        
        if self.is_mock:
            logger.info("Starting Mock Bluetooth Monitor...")
            self._thread = threading.Thread(target=self._mock_monitor_loop, daemon=True)
        else:
            logger.info("Starting DBus Bluetooth Monitor...")
            self._thread = threading.Thread(target=self._dbus_monitor_loop, daemon=True)
            
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def _mock_monitor_loop(self):
        """Simulates song changes for development on Windows/Mac."""
        mock_songs = [
            {"title": "Bohemian Rhapsody", "artist": "Queen", "album": "A Night at the Opera", "player": "Spotify", "status": "Playing"},
            {"title": "Blinding Lights", "artist": "The Weeknd", "album": "After Hours", "player": "YouTube Music", "status": "Playing"},
            {"title": "Hotel California", "artist": "Eagles", "album": "Hotel California", "player": "Apple Music", "status": "Playing"}
        ]
        
        idx = 0
        while self._running:
            # Simulate a song change every 30 seconds
            self.current_track = mock_songs[idx]
            self._notify_callbacks()
            
            idx = (idx + 1) % len(mock_songs)
            
            # Wait in small increments to allow quick shutdown
            for _ in range(30):
                if not self._running:
                    break
                time.sleep(1)

    def _dbus_monitor_loop(self):
        """Listens to MPRIS DBus events on Linux (Raspberry Pi)."""
        try:
            import dbus
            from dbus.mainloop.glib import DBusGMainLoop
            from gi.repository import GLib
        except ImportError:
            logger.error("dbus-python or PyGObject not installed. Cannot monitor Bluetooth media.")
            return

        DBusGMainLoop(set_as_default=True)
        bus = dbus.SystemBus()

        def properties_changed(interface, changed, invalidated, path):
            if interface != "org.bluez.MediaPlayer1":
                return
            
            self.current_player_path = str(path)

            updated = False
            
            if "Status" in changed:
                self.current_track["status"] = str(changed["Status"])
                updated = True
                
            if "Track" in changed:
                track = changed["Track"]
                self.current_track["title"] = str(track.get("Title", ""))
                self.current_track["artist"] = str(track.get("Artist", ""))
                self.current_track["album"] = str(track.get("Album", ""))
                updated = True
                
            if updated:
                self._notify_callbacks()

        # Listen for any properties changed on BlueZ Media Player
        bus.add_signal_receiver(
            properties_changed,
            bus_name="org.bluez",
            dbus_interface="org.freedesktop.DBus.Properties",
            signal_name="PropertiesChanged",
            path_keyword="path"
        )

        loop = GLib.MainLoop()
        
        # We need a way to stop the GLib loop when self._running becomes False.
        # A simple GLib timeout can check the flag.
        def check_running():
            if not self._running:
                loop.quit()
                return False
            return True
            
        GLib.timeout_add(1000, check_running)
        
        logger.info("DBus Monitor listening for Bluetooth media events...")
        try:
            loop.run()
        except Exception as e:
            logger.error(f"DBus Monitor loop crashed: {e}")

    def send_command(self, command: str):
        """Sends a media control command to the active Bluetooth player."""
        if self.is_mock:
            logger.info(f"Mock Mode: Sending command '{command}' to phone")
            if command == "Play":
                self.current_track["status"] = "Playing"
            elif command == "Pause":
                self.current_track["status"] = "Paused"
            self._notify_callbacks()
            return
            
        if not hasattr(self, 'current_player_path') or not self.current_player_path:
            logger.error("No active Bluetooth player connected.")
            return
            
        try:
            import dbus
            bus = dbus.SystemBus()
            player = bus.get_object("org.bluez", self.current_player_path)
            
            # DBus MediaPlayer1 methods: Play, Pause, Next, Previous
            cmd = command.capitalize()
            if cmd in ["Play", "Pause", "Next", "Previous"]:
                method = getattr(player, cmd)
                method(dbus_interface="org.bluez.MediaPlayer1")
                logger.info(f"Sent {cmd} command to {self.current_player_path}")
        except Exception as e:
            logger.error(f"Failed to send DBus command {command}: {e}")

# Global instance
bluetooth_monitor = BluetoothMonitor()
