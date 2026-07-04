import os
import json
import pathlib
from fastapi import APIRouter, HTTPException

from app.websocket_manager import manager

router = APIRouter()

@router.get("/manifests")
async def get_plugin_manifests():
    plugins_dir = os.path.expanduser("~/.hermes/plugins")

    if not os.path.exists(plugins_dir):
        return []

    manifests = []
    try:
        for entry in os.scandir(plugins_dir):
            if entry.is_dir():
                manifest_path = pathlib.Path(entry.path) / "manifest.json"
                if manifest_path.exists():
                    try:
                        with open(manifest_path, "r") as f:
                            data = json.load(f)
                        data["entry_path"] = f"/api/plugins-static/{entry.name}/dashboard/bundle.js"
                        data["dir_name"] = entry.name
                        manifests.append(data)
                    except Exception:
                        continue
        return manifests
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{name}/toggle")
async def toggle_plugin(name: str):
    plugins_dir = os.path.expanduser("~/.hermes/plugins")
    plugin_dir = pathlib.Path(plugins_dir) / name
    manifest_path = plugin_dir / "manifest.json"

    if not manifest_path.exists():
        raise HTTPException(status_code=404, detail=f"Plugin '{name}' not found")

    try:
        with open(manifest_path, "r") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        raise HTTPException(status_code=500, detail=f"Failed to read manifest: {str(e)}")

    current = data.get("enabled", True)
    data["enabled"] = not current

    try:
        with open(manifest_path, "w") as f:
            json.dump(data, f, indent=2)
    except OSError as e:
        raise HTTPException(status_code=500, detail=f"Failed to write manifest: {str(e)}")

    await manager.broadcast({
        "type": "plugin_toggled",
        "data": {"name": name, "enabled": data["enabled"]}
    })

    return {
        "status": "success",
        "name": name,
        "enabled": data["enabled"],
        "message": f"Plugin {name} {'enabled' if data['enabled'] else 'disabled'}"
    }
