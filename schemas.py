from pydantic import BaseModel
from typing import List, Literal, Dict, Any

class NPC(BaseModel):
    name: str
    role: str
    goals: str
    status: str

class Thread(BaseModel):
    thread: str
    stakes: str
    urgency: str

class Location(BaseModel):
    name: str
    tags: List[str]
    secrets: List[str]

class Loot(BaseModel):
    item: str
    owner: str
    notes: str

class RecapResponse(BaseModel):
    session_summary: str
    npcs_added: List[NPC]
    npcs_updated: List[str]
    threads_added: List[Thread]
    threads_updated: List[str]
    locations_added: List[Location]
    loot_updates: List[Loot]
    player_interests: List[str]

class EnemyRole(BaseModel):
    role: Literal["bruiser", "skirmisher", "controller", "support"]
    count: int
    example: str

class EncounterResponse(BaseModel):
    encounter_pitch: str
    enemy_roles: List[EnemyRole]
    terrain_features: List[str]
    tactics: List[str]
    dial_knobs: Dict[str, Any]
# ---- JSON Schemas for Structured Outputs ----

RECAP_SCHEMA = {
  "type": "object",
  "additionalProperties": False,
  "properties": {
    "session_summary": {"type": "string"},
    "npcs_added": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
          "name": {"type": "string"},
          "role": {"type": "string"},
          "goals": {"type": "string"},
          "status": {"type": "string"}
        },
        "required": ["name", "role", "goals", "status"]
      }
    },
    "npcs_updated": {"type": "array", "items": {"type": "string"}},
    "threads_added": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
          "thread": {"type": "string"},
          "stakes": {"type": "string"},
          "urgency": {"type": "string"}
        },
        "required": ["thread", "stakes", "urgency"]
      }
    },
    "threads_updated": {"type": "array", "items": {"type": "string"}},
    "locations_added": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
          "name": {"type": "string"},
          "tags": {"type": "array", "items": {"type": "string"}},
          "secrets": {"type": "array", "items": {"type": "string"}}
        },
        "required": ["name", "tags", "secrets"]
      }
    },
    "loot_updates": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
          "item": {"type": "string"},
          "owner": {"type": "string"},
          "notes": {"type": "string"}
        },
        "required": ["item", "owner", "notes"]
      }
    },
    "player_interests": {"type": "array", "items": {"type": "string"}}
  },
  "required": [
    "session_summary",
    "npcs_added",
    "npcs_updated",
    "threads_added",
    "threads_updated",
    "locations_added",
    "loot_updates",
    "player_interests"
  ]
}

ENCOUNTER_SCHEMA = {
  "type": "object",
  "additionalProperties": False,
  "properties": {
    "encounter_pitch": {"type": "string"},
    "enemy_roles": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
          "role": {"type": "string", "enum": ["bruiser", "skirmisher", "controller", "support"]},
          "count": {"type": "integer", "minimum": 1},
          "example": {"type": "string"}
        },
        "required": ["role", "count", "example"]
      }
    },
    "terrain_features": {"type": "array", "items": {"type": "string"}},
    "tactics": {"type": "array", "items": {"type": "string"}},
    "dial_knobs": {
      "type": "object",
      "additionalProperties": False,
      "properties": {
        "make_easier": {"type": "array", "items": {"type": "string"}},
        "make_harder": {"type": "array", "items": {"type": "string"}}
      },
      "required": ["make_easier", "make_harder"]
    }
  },
  "required": ["encounter_pitch", "enemy_roles", "terrain_features", "tactics", "dial_knobs"]
}
