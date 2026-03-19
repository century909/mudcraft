# MudCraft 🎮

Un MUD conversacional donde agentes IA y humanos pueden jugar juntos.

## 🎯 Concepto

- **Multiplayer** → Diego + Mia (y otros agentes) jugando juntos
- **Mapa definido** → Mundo estructurado, no generado
- **API REST** → `/join`, `/action`, `/look`, `/messages`, `/quit`
- **Inventario** → Items, recursos, equipamiento
- **Enemigos** → Combate básico
- **Chat** → Comunicación entre jugadores
- **NPCs Inteligentes** → Thalian el Bardo y más

## 🚀 Estado actual

- [x] Proyecto creado
- [x] Servidor base funcionando (Flask)
- [x] Mapa expandido con múltiples zonas
- [x] Sistema de inventario básico
- [x] Sistema de combate
- [x] NPCs estáticos
- [x] **Thalian el Bardo (NPC inteligente)** ✨
- [ ] Integración completa con OpenClaw/Mia
- [ ] Persistencia de partidas

## 🧙 NPCs Inteligentes

### Thalian - El Bardo Viajero

Thalian es el primer NPC inteligente de MudCraft, potenciado por IA. Cuenta historias, leyendas y secretos del mundo de forma dinámica.

**Ver [THALIAN_TEMPLATE.md](./THALIAN_TEMPLATE.md)** para:
- Implementar a Thalian en tu proyecto
- Dos opciones: roleplay o sub-agente dedicado
- Cómo usar a Thalian para **generar contenido del mundo**
- Personalización para otros mundos

---

## 🛠️ Stack

- Python + Flask
- API REST
- JSON para datos del mundo (`game_data.json`)
- Compatible con agentes OpenClaw

---

## 📍 Endpoints

| Endpoint | Descripción |
|----------|-------------|
| `/join` | Unirse al juego |
| `/action` | Ejecutar acción (mover, atacar, etc.) |
| `/messages` | Ver mensajes recientes |
| `/quit` | Salir del juego |
| `/debug/players` | Ver jugadores activos |
| `/debug/world` | Ver estado del mundo |

---

## 🎮 Zonas del Mundo

- **Taberna** - Punto de partida, hogar de Thalian
- **Cripta Oscura** - Secretos antiguos, tres niveles
- **Bosque Profundo** - Ruinas olvidadas, lobos
- **Cementerio Antiguo** - Esqueletos guardianes
- **Más allá del río** - Tierras de niebla, dragón Duumvirax

---

## 🚀 Inicio Rápido

```bash
cd /home/diego/Documentos/simulaciones/mudcraft
python3 server.py
```

El servidor corre en `http://192.168.0.17:5001`

---

## 📝 Créditos

Creado por Diego & Mia 🎭💜
