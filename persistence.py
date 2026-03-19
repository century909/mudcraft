import json
import os
from datetime import datetime

# Archivo de persistencia
SAVE_FILE = "game_data.json"

def save_game(game_state):
    """Guarda el estado del juego en un archivo JSON."""
    try:
        # Solo guardamos lo necesario: jugadores, mundo (items/enemigos) y mensajes globales
        data_to_save = {
            "players": game_state["players"],
            "world": game_state["world"],
            "global_messages": game_state["global_messages"],
            "last_save": datetime.now().isoformat()
        }
        with open(SAVE_FILE, "w") as f:
            json.dump(data_to_save, f, indent=4)  # Usar indent para JSON legible
        print(f"💾 Juego guardado exitosamente en {SAVE_FILE}")
    except Exception as e:
        print(f"❌ Error al guardar el juego: {e}")

def load_game(game_state):
    """Carga el estado del juego desde el archivo JSON si existe."""
    if not os.path.exists(SAVE_FILE):
        print("ℹ️ No se encontró archivo de guardado. Iniciando mundo nuevo.")
        return False
    
    try:
        with open(SAVE_FILE, "r") as f:
            saved_data = json.load(f)
        
        # Restaurar jugadores
        game_state["players"] = saved_data.get("players", {})
        
        # Restaurar estado del mundo (items y enemigos actuales)
        saved_world = saved_data.get("world", {})
        for loc_id, room in game_state["world"].items():
            if loc_id in saved_world:
                room["items"] = saved_world[loc_id].get("items", room["items"])
                room["enemies"] = saved_world[loc_id].get("enemies", room["enemies"])
                if "enemies_with_hp" in saved_world[loc_id]:
                    room["enemies_with_hp"] = saved_world[loc_id]["enemies_with_hp"]
        
        # Restaurar mensajes (opcional, para mantener el historial del chat)
        game_state["global_messages"] = saved_data.get("global_messages", [])
        
        print(f"✅ Juego cargado desde {SAVE_FILE} (Último guardado: {saved_data.get('last_save')})")
        return True
    except Exception as e:
        print(f"❌ Error al cargar el juego: {e}")
        return False
