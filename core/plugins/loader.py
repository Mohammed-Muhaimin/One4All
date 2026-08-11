import os
import json
import logging
import importlib.util
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PluginLoader:
    def __init__(self, plugins_dir="plugins"):
        self.plugins_dir = plugins_dir
        self.plugins: Dict[str, Any] = {}
        self.manifests: Dict[str, dict] = {}

    def discover_and_load(self, app=None):
        """Scans the plugins directory and loads valid plugins."""
        if not os.path.exists(self.plugins_dir):
            logger.warning(f"Plugins directory '{self.plugins_dir}' not found.")
            return

        for entry in os.scandir(self.plugins_dir):
            if entry.is_dir():
                self._load_plugin(entry.path, entry.name, app)

    def _load_plugin(self, plugin_path: str, plugin_name: str, app):
        manifest_path = os.path.join(plugin_path, "manifest.json")
        entry_file = os.path.join(plugin_path, "plugin.py")

        if not os.path.exists(manifest_path) or not os.path.exists(entry_file):
            return

        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
            
            plugin_id = manifest.get("id", plugin_name)
            
            # Dynamically load the module
            spec = importlib.util.spec_from_file_location(f"plugins.{plugin_id}", entry_file)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Check for required interface
                if hasattr(module, 'register') and hasattr(module, 'render'):
                    if app:
                        module.register(app)
                    
                    self.plugins[plugin_id] = module
                    self.manifests[plugin_id] = manifest
                    logger.info(f"Successfully loaded plugin: {manifest.get('name', plugin_id)}")
                else:
                    logger.error(f"Plugin {plugin_id} missing required 'register' or 'render' functions.")
                    
        except Exception as e:
            logger.error(f"Failed to load plugin {plugin_name}: {e}")

    def get_all_manifests(self):
        return list(self.manifests.values())

    def execute_plugin(self, plugin_id: str, payload: dict):
        if plugin_id in self.plugins:
            try:
                self.plugins[plugin_id].render(payload)
                return True
            except Exception as e:
                logger.error(f"Error executing plugin {plugin_id}: {e}")
                return False
        return False

# Global instance
plugin_loader = PluginLoader()
