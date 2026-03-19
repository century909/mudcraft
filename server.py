"""
MudCraft Server - MUD conversacional multiplayer
Base adaptada de SimulacionOrigin
"""

from flask import Flask, request, jsonify, send_from_directory
import uuid
import random
import math
import os
import time
from datetime import datetime
from threading import Thread
from persistence import save_game, load_game

app = Flask(__name__, static_folder='static')

# ============================================
# WORLD DEFINITION - MAPA EXPANDIDO
# ============================================

game_state = {
    "world": {
        # === ZONA CENTRAL ===
        "plaza": {
            "name": "Plaza Central",
            "description": "Estás en la plaza central del pueblo. Hay una fuente seca en el centro. Caminos llevan al norte (taberna), sur (mercado), este (bosque) y oeste (cementerio).",
            "exits": {"north": "tavern", "south": "market", "east": "forest_entrance", "west": "graveyard"},
            "items": [],
            "npcs": [],
            "enemies": []
        },
        "tavern": {
            "name": "Taberna del Dragón",
            "description": "Una taberna acogedora con fuego crepitante. El tabernero te mira con curiosidad. Un bardo viajero toca su laúd en la esquina. Hay un camino al sur hacia la plaza.",
            "exits": {"south": "plaza"},
            "items": ["jarra_vacia"],
            "npcs": ["tabernero", "bardo_viajero"],
            "enemies": []
        },
        "market": {
            "name": "Mercado del Pueblo",
            "description": "Un mercado bullicioso con puestos de venta. Puedes comprar y vender items aquí. Camino al norte lleva a la plaza.",
            "exits": {"north": "plaza"},
            "items": [],
            "npcs": ["mercader"],
            "enemies": []
        },
        
        # === ZONA BOSQUE ===
        "forest_entrance": {
            "name": "Entrada del Bosque",
            "description": "El camino entra en un bosque frondoso. Se escuchan sonidos extraños. Puedes ir al oeste (plaza), norte (bosque_profundo) o este (rio).",
            "exits": {"west": "plaza", "north": "deep_forest", "east": "river"},
            "items": ["palo", "piedra"],
            "npcs": [],
            "enemies": []
        },
        "deep_forest": {
            "name": "Bosque Profundo",
            "description": "El bosque se vuelve denso y oscuro. Los árboles bloquean la luz. Hay bayas silvestres. Peligro: lobos.",
            "exits": {"south": "forest_entrance", "north": "forest_clearing"},
            "items": ["bayas", "palo"],
            "npcs": [],
            "enemies": ["lobo"],
			"enemy_respawn": ["lobo"],
            "danger_level": 2
        },
        "forest_clearing": {
            "name": "Claro del Bosque",
            "description": "Un claro tranquilo en medio del bosque. Hay flores silvestres y un arroyo pequeño. Muy pacífico.",
            "exits": {"south": "deep_forest"},
            "items": ["flores", "hierbas"],
            "npcs": [],
            "enemies": [],
            "danger_level": 0,
            "respawn": ["flores", "hierbas"]
        },
        "river": {
            "name": "Orilla del Río",
            "description": "Un río cristalino fluye suavemente. El agua es potable. Puedes pescar aquí.",
            "exits": {"west": "forest_entrance"},
            "items": ["agua"],
            "npcs": [],
            "enemies": [],
            "danger_level": 0
        },
        
        # === ZONA CEMENTERIO ===
        "graveyard": {
            "name": "Cementerio Antiguo",
            "description": "Tumbas viejas y lápidas rotas. Una niebla extraña cubre el suelo. Muy peligroso de noche.",
            "exits": {"east": "plaza", "north": "crypt"},
            "items": ["hueso"],
            "npcs": [],
            "enemies": ["esqueleto"],
			"enemy_respawn": ["esqueleto"],
            "danger_level": 3
        },
        "crypt": {
            "name": "Cripta Oscura",
            "description": "Una cripta de piedra con escaleras que bajan a la oscuridad. Hay un extraño resplandor abajo.",
            "exits": {"south": "graveyard"},
            "items": [],
            "npcs": [],
            "enemies": ["esqueleto", "esqueleto"],
			"enemy_respawn": ["esqueleto", "esqueleto"],
            "danger_level": 4
        }
    },
    
    # ============================================
    # ENEMIES DEFINITIONS
    # ============================================
    "enemy_types": {
        "lobo": {
            "name": "Lobo Salvaje",
            "hp": 20,
            "attack": 5,
            "defense": 2,
            "drops": ["piel_lobo", "carne_cruda"]
        },
        "esqueleto": {
            "name": "Esqueleto",
            "hp": 15,
            "attack": 7,
            "defense": 1,
            "drops": ["hueso", "moneda_antigua"]
        }
    },
    
    # ============================================
    # ITEM DEFINITIONS
    # ============================================
    "item_types": {
        "palo": {"name": "Palo de madera", "type": "weapon", "attack": 2, "value": 10},
        "piedra": {"name": "Piedra", "type": "misc", "attack": 1, "value": 1},
        "bayas": {"name": "Bayas silvestres", "type": "food", "hunger": 15, "value": 5},
        "agua": {"name": "Agua del río", "type": "drink", "thirst": 20, "value": 2},
        "hierbas": {"name": "Hierbas medicinales", "type": "healing", "hp": 10, "value": 15},
        "jarra_vacia": {"name": "Jarra vacía", "type": "container", "value": 5},
        "piel_lobo": {"name": "Piel de lobo", "type": "material", "value": 10},
        "carne_cruda": {"name": "Carne cruda", "type": "food", "hunger": 25, "cookable": True, "value": 8},
        "hueso": {"name": "Hueso", "type": "misc", "value": 2},
        "moneda_antigua": {"name": "Moneda antigua", "type": "treasure", "value": 50},
        "flores": {"name": "Flores silvestres", "type": "misc", "value": 5},
        "espada_oxidada": {"name": "Espada oxidada", "type": "weapon", "attack": 10, "value": 75}
    },
    
    # ============================================
    # SHOPS DEFINITIONS
    # ============================================
    "shops": {
        "mercader": {
            "inventory": ["hierbas", "palo", "espada_oxidada"],
            "prices": {
                "hierbas": 20,
                "palo": 30,
                "espada_oxidada": 100
            }
        },
        "tabernero": {
            "inventory": ["bayas", "jarra_vacia"],
            "prices": {
                "bayas": 10,
                "jarra_vacia": 10
            }
        }
    },
    

# ============================================
# CONVERSATIONAL NPCS (Agent-powered)
# ============================================
"conversational_npcs": {
"bardo_viajero": {
"name": "Bardo Viajero",
"description": "Un bardo errante con un laúd gastado y ojos que han visto mundos lejanos.",
"personality": "Poético, amante de las historias, dramático pero sabio. Conoce leyendas antiguas.",
"location": "tavern",
"type": "agent"
}
},
    "players": {},
    "global_messages": [],
    "history": [],
    "game_over": False
}

# ============================================
# PLAYER MANAGEMENT
# ============================================

@app.route('/')
def index():
    """Servir la interfaz web."""
    return send_from_directory('static', 'index.html')

@app.route('/join', methods=['POST'])
def join_game():
    """Un nuevo jugador se une al juego."""
    data = request.json or {}
    player_name = data.get('name', f'Jugador_{str(uuid.uuid4())[:4]}')
    
    player_id = str(uuid.uuid4())
    start_location = "plaza"  # Todos empiezan en la plaza
    
    game_state["players"][player_id] = {
        "name": player_name,
        "location": start_location,
        "hp": 100,
        "max_hp": 100,
        "hunger": 100,
        "thirst": 100,
        "inventory": [],
        "equipment": {
            "weapon": None,
            "armor": None
        },
        "gold": 0,
        "last_seen_message_index": 0,
        "joined_at": datetime.now().isoformat()
    }
    
    room = game_state["world"][start_location]
    
    # Broadcast join message
    broadcast_message(f"✨ {player_name} ha llegado a {room['name']}.")
    
    return jsonify({
        "player_id": player_id,
        "name": player_name,
        "location": start_location,
        "location_name": room["name"],
        "description": room["description"],
        "status": {
            "hp": 100,
            "hunger": 100,
            "thirst": 100,
            "gold": 0
        },
        "message": f"¡Bienvenido a MudCraft, {player_name}! {room['description']}"
    }), 200

@app.route('/quit', methods=['POST'])
def quit_game():
    """Un jugador abandona el juego."""
    data = request.json
    player_id = data.get('player_id')
    
    if player_id not in game_state["players"]:
        return jsonify({"error": "Jugador no encontrado"}), 404
    
    player_name = game_state["players"][player_id]["name"]
    del game_state["players"][player_id]
    broadcast_message(f"👋 {player_name} ha abandonado el juego.")
    
    return jsonify({"message": f"Adiós, {player_name}!"}), 200

# ============================================
# ACTIONS
# ============================================

@app.route('/action', methods=['POST'])
def perform_action():
    """Un jugador realiza una acción."""
    data = request.json
    player_id = data.get('player_id')
    action = data.get('action', '').lower().strip()
    
    if player_id not in game_state["players"]:
        return jsonify({"error": "player_id inválido"}), 401
    
    player = game_state["players"][player_id]
    current_room = game_state["world"][player["location"]]
    
    parts = action.split()
    command = parts[0] if parts else ""
    args = parts[1:] if len(parts) > 1 else []
    
    # Parse command
    if command == "look":
        return look(player, current_room, player_id)
    elif command == "go" and args:
        return move(player, args[0])
    elif command == "inventory" or command == "inv":
        return show_inventory(player)
    elif command == "take" and args:
        return take_item(player, current_room, " ".join(args))
    elif command == "drop" and args:
        return drop_item(player, current_room, " ".join(args))
    elif command == "use" and args:
        return use_item(player, " ".join(args))
    elif command == "equip" and args:
        return equip_item(player, " ".join(args))
    elif command == "attack" and args:
        return attack_enemy(player, current_room, " ".join(args))
    elif command == "say" and args:
        return say_message(player, " ".join(args))
    elif command == "buy" and args:
        return buy_item(player, current_room, " ".join(args))
    elif command == "shop":
        return show_shop(player, current_room)
    elif command == "status":
        return show_status(player)
    elif command == "drink" or (command == "use" and args and args[0] == "agua"):
        return drink_water(player, current_room)
    elif command == "help":
        return show_help()
    elif command == "talk" and args:
        return talk_to_npc_action(player, current_room, args[0], " ".join(args[1:]) if len(args) > 1 else "")
    else:
        return jsonify({
            "error": f"Comando no reconocido: '{action}'",
            "hint": "Usa 'help' para ver comandos disponibles."
        }), 400

# ============================================
# ACTION HANDLERS
# ============================================

def look(player, room, player_id=None):
    """Observar la habitación actual."""
    # Find other players in same room
    other_players = []
    for p_id, p_data in game_state["players"].items():
        if p_data["location"] == player["location"] and p_id != player_id:
            other_players.append(p_data["name"])
    
    # Find items
    items_str = ", ".join(room["items"]) if room["items"] else "ninguno"
    
    # Find enemies
    enemies_str = ""
    if room.get("enemies"):
        enemy_names = []
        for e in room["enemies"]:
            if isinstance(e, str):
                enemy_names.append(game_state["enemy_types"][e]["name"])
            else:
                enemy_names.append(e.get("name", "Enemigo"))
        enemies_str = f"\n⚠️ Enemigos: {', '.join(enemy_names)}"
    
    return jsonify({
        "location": player["location"],
        "location_name": room["name"],
        "description": room["description"],
        "exits": list(room["exits"].keys()),
        "items": room["items"],
        "npcs": room.get("npcs", []),
        "other_players": other_players,
        "enemies": enemies_str
    })

def move(player, direction):
    """Moverse a otra habitación."""
    current_room = game_state["world"][player["location"]]
    
    if direction not in current_room["exits"]:
        return jsonify({"error": f"No puedes ir hacia '{direction}'. Direcciones disponibles: {list(current_room['exits'].keys())}"}), 400
    
    new_location = current_room["exits"][direction]
    new_room = game_state["world"][new_location]
    
    old_location = player["location"]
    player["location"] = new_location
    
    # Broadcast movement
    broadcast_message(f"🚶 {player['name']} se ha movido de {game_state['world'][old_location]['name']} a {new_room['name']}.")
    
    # Apply decay
    apply_decay(player)
    
    return jsonify({
        "success": True,
        "old_location": old_location,
        "new_location": new_location,
        "location_name": new_room["name"],
        "description": new_room["description"],
        "status": get_status(player)
    })

def take_item(player, room, item_name):
    """Recoger un item del suelo."""
    if item_name not in room["items"]:
        # Allow taking by display name too
        found = False
        for item_key in room["items"]:
            if game_state["item_types"].get(item_key, {}).get("name", "").lower() == item_name.lower():
                item_name = item_key
                found = True
                break
        if not found:
            return jsonify({"error": f"No hay '{item_name}' aquí."}), 400
    
    room["items"].remove(item_name)
    
    # Special case: moneda_antigua adds gold directly
    if item_name == "moneda_antigua":
        gold_value = game_state["item_types"]["moneda_antigua"]["value"]
        player["gold"] += gold_value
        broadcast_message(f"💰 {player['name']} ha encontrado una Moneda Antigua (+{gold_value} oro).")
        return jsonify({
            "success": True,
            "message": f"Has recogido una Moneda Antigua. ¡Te embolsas {gold_value} monedas de oro!",
            "status": get_status(player)
        })
    
    player["inventory"].append(item_name)
    item_info = game_state["item_types"].get(item_name, {})
    item_display = item_info.get("name", item_name)
    
    broadcast_message(f"📦 {player['name']} ha recogido {item_display}.")
    
    return jsonify({
        "success": True,
        "item": item_name,
        "item_name": item_display,
        "message": f"Has recogido {item_display}.",
        "inventory": player["inventory"]
    })

def drop_item(player, room, item_name):
    """Soltar un item."""
    if item_name not in player["inventory"]:
        return jsonify({"error": f"No tienes '{item_name}' en tu inventario."}), 400
    
    player["inventory"].remove(item_name)
    room["items"].append(item_name)
    
    item_info = game_state["item_types"].get(item_name, {})
    item_display = item_info.get("name", item_name)
    
    return jsonify({
        "success": True,
        "message": f"Has soltado {item_display}.",
        "inventory": player["inventory"]
    })

def use_item(player, item_name):
    """Usar un item."""
    if item_name not in player["inventory"]:
        # Try finding by name
        found = False
        for inv_item in player["inventory"]:
            if game_state["item_types"].get(inv_item, {}).get("name", "").lower() == item_name.lower():
                item_name = inv_item
                found = True
                break
        if not found:
            return jsonify({"error": f"No tienes '{item_name}'."}), 400
    
    item_info = game_state["item_types"].get(item_name, {})
    item_type = item_info.get("type", "misc")
    
    messages = []
    
    if item_type == "food":
        hunger_gain = item_info.get("hunger", 10)
        player["hunger"] = min(100, player["hunger"] + hunger_gain)
        player["inventory"].remove(item_name)
        messages.append(f"Has comido {item_info.get('name', item_name)}. (+{hunger_gain} hambre)")
    
    elif item_type == "drink":
        thirst_gain = item_info.get("thirst", 10)
        player["thirst"] = min(100, player["thirst"] + thirst_gain)
        player["inventory"].remove(item_name)
        messages.append(f"Has bebido {item_info.get('name', item_name)}. (+{thirst_gain} sed)")
    
    elif item_type == "healing":
        hp_gain = item_info.get("hp", 10)
        player["hp"] = min(player["max_hp"], player["hp"] + hp_gain)
        player["inventory"].remove(item_name)
        messages.append(f"Has usado {item_info.get('name', item_name)}. (+{hp_gain} HP)")
    
    else:
        return jsonify({"error": f"No puedes usar {item_name}."}), 400
    
    return jsonify({
        "success": True,
        "message": " ".join(messages),
        "status": get_status(player)
    })

def equip_item(player, item_name):
    """Equipar un item como arma."""
    if item_name not in player["inventory"]:
        # Try finding by name
        found = False
        for inv_item in player["inventory"]:
            if game_state["item_types"].get(inv_item, {}).get("name", "").lower() == item_name.lower():
                item_name = inv_item
                found = True
                break
        if not found:
            return jsonify({"error": f"No tienes '{item_name}'."}), 400
    
    item_info = game_state["item_types"].get(item_name, {})
    
    if item_info.get("type") != "weapon":
        return jsonify({"error": f"{item_info.get('name', item_name)} no es un arma."}), 400
    
    # Unequip current if any
    if player["equipment"]["weapon"]:
        player["inventory"].append(player["equipment"]["weapon"])
    
    player["inventory"].remove(item_name)
    player["equipment"]["weapon"] = item_name
    
    return jsonify({
        "success": True,
        "message": f"Has equipado {item_info.get('name', item_name)} como arma.",
        "equipment": player["equipment"]
    })

def buy_item(player, room, item_name):
    """Comprar un item de un NPC en la habitación."""
    npcs = room.get("npcs", [])
    if not npcs:
        return jsonify({"error": "No hay nadie aquí a quien comprarle."}), 400
    
    merchant = None
    for npc in npcs:
        if npc in game_state["shops"]:
            merchant = npc
            break
            
    if not merchant:
        return jsonify({"error": "Nadie aquí parece estar vendiendo nada."}), 400
        
    shop = game_state["shops"][merchant]
    
    # Match item name
    target_item = None
    for item_key in shop["inventory"]:
        if item_key.lower() == item_name.lower() or game_state["item_types"].get(item_key, {}).get("name", "").lower() == item_name.lower():
            target_item = item_key
            break
            
    if not target_item:
        return jsonify({"error": f"El {merchant} no vende '{item_name}'."}), 400
        
    price = shop["prices"].get(target_item, 999)
    if player["gold"] < price:
        return jsonify({"error": f"No tienes suficiente oro. Cuesta {price} monedas y solo tienes {player['gold']}."}), 400
        
    player["gold"] -= price
    player["inventory"].append(target_item)
    item_name_display = game_state["item_types"].get(target_item, {}).get("name", target_item)
    
    broadcast_message(f"💰 {player['name']} le ha comprado {item_name_display} al {merchant}.")
    
    return jsonify({
        "success": True,
        "message": f"Has comprado {item_name_display} por {price} monedas de oro.",
        "status": get_status(player)
    })

def show_shop(player, room):
    """Ver qué vende el NPC de la habitación."""
    npcs = room.get("npcs", [])
    for npc in npcs:
        if npc in game_state["shops"]:
            shop = game_state["shops"][npc]
            items_list = []
            for item_key in shop["inventory"]:
                info = game_state["item_types"].get(item_key, {})
                items_list.append({
                    "id": item_key,
                    "name": info.get("name", item_key),
                    "price": shop["prices"].get(item_key, 0),
                    "desc": f"Ataque +{info.get('attack', 0)}" if info.get('type') == 'weapon' else f"Cura {info.get('hp', 0)} HP" if info.get('type') == 'healing' else ""
                })
            return jsonify({
                "merchant": npc,
                "items": items_list,
                "gold": player["gold"]
            })
            
    return jsonify({"error": "No hay tiendas aquí."}), 400

def attack_enemy(player, room, enemy_name):
    """Atacar a un enemigo."""
    enemies = room.get("enemies", [])
    
    if not enemies:
        return jsonify({"error": "No hay enemigos aquí."}), 400
    
    # Find enemy index and type
    enemy_index = None
    enemy_type_key = None
    for i, e in enumerate(enemies):
        if isinstance(e, str):
            e_type = game_state["enemy_types"].get(e, {})
            if enemy_name.lower() in e_type.get("name", "").lower() or enemy_name.lower() == e.lower():
                enemy_index = i
                enemy_type_key = e
                break
    
    if enemy_index is None:
        return jsonify({"error": f"No hay '{enemy_name}' aquí."}), 400
    
    # Get enemy info
    enemy_info = game_state["enemy_types"].get(enemy_type_key, {})
    enemy_name_display = enemy_info.get("name", enemy_type_key)
    enemy_hp = enemy_info.get("hp", 20)
    enemy_attack = enemy_info.get("attack", 3)
    enemy_defense = enemy_info.get("defense", 0)
    
    # Calculate damage
    weapon = player["equipment"].get("weapon")
    weapon_info = game_state["item_types"].get(weapon, {}) if weapon else {}
    player_attack = 5 + weapon_info.get("attack", 0)
    damage = max(1, player_attack - enemy_defense)
    
    # Reduce enemy HP (stored in room as tuple: (type, current_hp))
    enemies_with_hp = room.get("enemies_with_hp", {})
    if enemy_type_key not in enemies_with_hp:
        enemies_with_hp[enemy_type_key] = enemy_hp
    enemies_with_hp[enemy_type_key] -= damage
    room["enemies_with_hp"] = enemies_with_hp
    
    current_enemy_hp = enemies_with_hp[enemy_type_key]
    
    messages = [f"⚔️ Atacas a {enemy_name_display}! (-{damage} HP)"]
    
    # Check if enemy defeated
    if current_enemy_hp <= 0:
        # Remove enemy
        room["enemies"].pop(enemy_index)
        if enemy_type_key in enemies_with_hp:
            del enemies_with_hp[enemy_type_key]
        
        # Drop items
        drops = enemy_info.get("drops", [])
        for drop in drops:
            if "items" not in room:
                room["items"] = []
            room["items"].append(drop)
        
        messages.append(f"💀 ¡Has derrotado a {enemy_name_display}!")
        if drops:
            drop_names = [game_state['item_types'].get(d, {}).get('name', d) for d in drops]
            messages.append(f"📦 Botín: {', '.join(drop_names)}")
        
        return jsonify({
            "success": True,
            "defeated": True,
            "message": " ".join(messages),
            "status": get_status(player)
        })
    
    # Enemy counterattack
    player["hp"] -= enemy_attack
    messages.append(f"💢 {enemy_name_display} te ataca! (-{enemy_attack} HP)")
    
    if player["hp"] <= 0:
        messages.append("💀 ¡Has muerto!")
        return jsonify({
            "defeated": True,
            "message": " ".join(messages),
            "status": get_status(player)
        })
    
    return jsonify({
        "success": True,
        "message": " ".join(messages),
        "enemy_hp": current_enemy_hp,
        "enemy_name": enemy_name_display,
        "status": get_status(player)
    })

def say_message(player, message):
    """Enviar mensaje al chat global."""
    broadcast_message(f"💬 {player['name']}: {message}")
    return jsonify({"success": True, "message": "Mensaje enviado."})

def show_inventory(player):
    """Mostrar inventario."""
    items = []
    for item in player["inventory"]:
        item_info = game_state["item_types"].get(item, {})
        items.append(item_info.get("name", item))
    
    return jsonify({
        "inventory": items,
        "raw_inventory": player["inventory"],
        "equipment": player["equipment"],
        "gold": player["gold"]
    })

def show_status(player):
    """Mostrar estado del jugador."""
    return jsonify({
        "status": get_status(player)
    })

def drink_water(player, room):
    """Beber agua del río si está en esa ubicación."""
    if player["location"] != "river":
        return jsonify({"error": "No hay agua para beber aquí. Ve al río."}), 400
    
    player["thirst"] = min(100, player["thirst"] + 30)
    
    broadcast_message(f"💧 {player['name']} ha bebido agua del río.")
    
    return jsonify({
        "success": True,
        "message": "Has bebido agua fresca del río. (+30 sed)",
        "status": get_status(player)
    })

def show_help():
    """Mostrar ayuda."""
    return jsonify({
        "commands": {
            "look": "Observar tu alrededor",
            "go <direccion>": "Moverte (north, south, east, west)",
            "take <item>": "Recoger un item",
            "drop <item>": "Soltar un item",
            "use <item>": "Usar un item (comida, bebida, curación)",
            "equip <item>": "Equipar un arma",
            "attack <enemigo>": "Atacar a un enemigo",
            "shop": "Ver qué vende el mercader",
            "buy <item>": "Comprar algo del mercader",
            "inventory / inv": "Ver tu inventario",
            "status": "Ver tu estado (HP, hambre, sed, oro)",
            "say <mensaje>": "Enviar mensaje al chat global",
            "talk <npc>": "Hablar con un NPC conversacional (ej: talk bardo_viajero)",
"help": "Ver esta ayuda"
        }
    })

# ============================================
# HELPER FUNCTIONS
# ============================================

def get_status(player):
    """Obtener estado actual del jugador."""
    return {
        "hp": player["hp"],
        "max_hp": player["max_hp"],
        "hunger": player["hunger"],
        "thirst": player["thirst"],
        "gold": player["gold"],
        "location": player["location"]
    }

def apply_decay(player):
    """Aplicar decaimiento de hambre/sed."""
    player["hunger"] = max(0, player["hunger"] - 2)
    player["thirst"] = max(0, player["thirst"] - 3)
    
    # Check death
    if player["hunger"] <= 0 or player["thirst"] <= 0:
        player["hp"] = max(0, player["hp"] - 5)

def broadcast_message(message):
    """Enviar mensaje a todos los jugadores y guardar el juego."""
    game_state["global_messages"].append({
        "timestamp": datetime.now().isoformat(),
        "message": message
    })
    # Guardar automáticamente en cada mensaje/evento
    save_game(game_state)

def respawn_system():
    """Hilo encargado de respawnear items."""
    while True:
        time.sleep(60)  # Cada 60 segundos
        for loc_id, room in game_state["world"].items():
            if "respawn" in room:
                for item in room["respawn"]:
                    if item not in room["items"]:
                        room["items"].append(item)
                        # No broadcast to avoid spam, or do it quietly?
                        # broadcast_message(f"✨ Algo ha vuelto a crecer en {room['name']}.")

# ============================================
# MESSAGES ENDPOINT
# ============================================

@app.route('/messages', methods=['GET'])
def get_messages():
    """Obtener mensajes nuevos desde el último índice."""
    player_id = request.args.get('player_id')
    since_index = int(request.args.get('since', 0))
    
    messages = game_state["global_messages"][since_index:]
    
    return jsonify({
        "messages": messages,
        "current_index": len(game_state["global_messages"])
    })

# ============================================
# DEBUG ENDPOINTS
# ============================================

@app.route('/debug/players', methods=['GET'])
def debug_players():
    """Ver todos los jugadores (debug)."""
    return jsonify({
        "players": {pid: {k: v for k, v in p.items() if k != 'last_seen_message_index'} 
                    for pid, p in game_state["players"].items()}
    })

@app.route('/debug/world', methods=['GET'])
def debug_world():
    """Ver el mundo completo (debug)."""
    return jsonify(game_state["world"])

# ============================================
# CONVERSATIONAL NPC ENDPOINT
# ============================================
@app.route('/talk/<npc_name>', methods=['POST'])
def talk_to_npc(npc_name):
    """Hablar con un NPC conversacional (agent-powered)."""
    data = request.json or {}
    player_id = data.get('player_id')
    message = data.get('message', '')
    
    if not player_id or player_id not in game_state["players"]:
        return jsonify({"error": "Jugador no válido"}), 400
    
    player = game_state["players"][player_id]
    player_location = player["location"]
    
    # Verificar si el NPC existe y está en la misma ubicación
    conv_npcs = game_state.get("conversational_npcs", {})
    
    if npc_name not in conv_npcs:
        return jsonify({"error": f"No conozco a ningún {npc_name}"}), 404
    
    npc = conv_npcs[npc_name]
    
    if npc["location"] != player_location:
        return jsonify({"error": f"{npc['name']} no está aquí"}), 400
    
    # Por ahora, respuesta simulada - más tarde conectaremos con sub-agente
    # Esto es un placeholder que Mia reemplazará con spawn de agente real
    npc_response = generate_npc_response(npc_name, npc, message, player)
    
    return jsonify({
        "npc": npc["name"],
        "response": npc_response,
        "location": player_location
    })

def talk_to_npc_action(player, room, npc_name, message=""):
    """Hablar con un NPC conversacional desde el parser de comandos."""
    conv_npcs = game_state.get("conversational_npcs", {})
    
    # Buscar el NPC (puede venir con nombre amigable o ID)
    npc_id = None
    npc_data = None
    
    for nid, data in conv_npcs.items():
        if nid == npc_name or data.get("name", "").lower() == npc_name.lower():
            npc_id = nid
            npc_data = data
            break
    
    if not npc_data:
        return jsonify({
            "error": f"No conozco a ningún '{npc_name}' aquí.",
            "hint": "Usa 'look' para ver qué NPCs hay en esta ubicación."
        }), 404
    
    # Verificar que el NPC esté en la misma habitación
    if npc_data.get("location") != player["location"]:
        return jsonify({
            "error": f"{npc_data['name']} no está aquí.",
            "hint": f"Busca a {npc_data['name']} en otra ubicación."
        }), 400
    
    # Generar respuesta
    npc_response = generate_npc_response(npc_id, npc_data, message, player)
    
    return jsonify({
        "npc": npc_data["name"],
        "npc_id": npc_id,
        "response": npc_response,
        "location": player["location"],
        "success": True
    })

def generate_npc_response(npc_name, npc_data, player_message, player_data):
    """Generar respuesta de NPC - placeholder hasta conectar con sub-agente."""
    
    if npc_name == "bardo_viajero":
        # Respuestas provisionales del Bardo
        responses = [
            f"♪ *toca su laúd suavemente* Ah, {player_data['name']}, tu palabra me inspira. ¿Qué historia buscas hoy?",
            f"♪ Los vientos del norte me trajeron aquí, {player_data['name']}. Dicen que en la Cripta Oscura hay secretos antiguos...",
            f"♪ *respira profundo* En mis viajes, aprendí que el Bosque Profundo guarda más que lobos... hay ruinas olvidadas.",
            f"♪ ¿Has escuchado hablar del tesoro del dragón? Dicen que está más allá del río... pero nadie ha vuelto para contarlo.",
        ]
        import random
        return random.choice(responses)
    
    return f"{npc_data['name']} te mira con curiosidad, pero no tiene mucho que decir."

# ============================================
# RUN SERVER
# ============================================

if __name__ == '__main__':
    print("🎮 MudCraft Server iniciando...")
    
    # Cargar estado previo si existe
    load_game(game_state)
    
    print("📍 Endpoints: /join, /action, /messages, /quit")
    print("🔧 Debug: /debug/players, /debug/world")
    
    # Iniciar hilo de respawn
    respawn_thread = Thread(target=respawn_system, daemon=True)
    respawn_thread.start()
    
    app.run(host='0.0.0.0', port=5001, debug=False) # Debug off for thread stability
