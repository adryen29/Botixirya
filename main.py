import discord
from discord.ext import commands, tasks
import os
import json
import asyncio
import time
import random
import re
import sys
import io
import uuid
import math
import copy
import difflib
import gzip
import hashlib
import hmac
import signal
import traceback
from datetime import timedelta
from functools import partial
import aiohttp
from pymongo import AsyncMongoClient, DeleteOne, ReplaceOne, UpdateOne
from pymongo.errors import PyMongoError
from flask import Flask, request
import requests as req_lib
from threading import Thread, Lock
from html import escape as html_escape

# ==========================================
# VARIABLES MODIFIABLES (VISIBLES)
# ==========================================
COMMAND_PREFIX = "<aav>"
BOT_VERSION = "étape 2.5"          # affichée par <aav>status et au démarrage
LOG_CHANNEL_ID = 1478437400496705721
DB_CHANNEL_ID = 1479105188454338611             # Salon Discord servant de base de données
VERIFY_CHANNEL_ID = 1478669348989177997
ROLE_UNVERIFIED_ID = 1478658867415089263
ROLE_VERIFIED_ID = 1477170552950231164
MANUAL_LOG_CHANNEL_ID = 1510623278379565288   # Logs actions manuelles Discord


BAN_LOG_CHANNEL_ID = 1481201790375563498         # Logs bans + mémoire persistance des bans
KICK_LOG_CHANNEL_ID = 1481202403574284310        # Logs kicks
MUTE_LOG_CHANNEL_ID = 1481202820500684841        # Logs mutes
MUTED_ROLE_ID = 1481203639107325983              # Rôle Muted

GIVEAWAY_MEMORY_CHANNEL_ID = 1543983392733790329 # Mémoire des giveaways (persistance Discord)

TEMPBAN_LOG_CHANNEL_ID  = 1510401125616980169    # Logs + mémoire tempbans
TEMPMUTE_LOG_CHANNEL_ID = 1510400362526543934    # Logs + mémoire tempmutes

MEMBER_LOG_CHANNEL_ID        = 1510621031960805396   # Arrivées & départs
MESSAGES_LOG_CHANNEL_ID      = 1510620947621613599   # Messages supprimés & modifiés
ADMIN_ACTIONS_LOG_CHANNEL_ID = 1510620898363707533   # Commandes admin/modo utilisées
VERIF_HISTORY_LOG_CHANNEL_ID = 1510620834547367936   # Historique vérifications Roblox

ONLINE_COUNTER_CHANNEL_ID = 1477628409826906183  # Salon vocal affichant le nombre de membres en ligne

# --- MongoDB + copie de secours quotidienne ---
DB_NAME = "botixirya"
AUTOMOD_LOG_CHANNEL_ID = 1577096768284266637   # Logs de l'automod
BACKUP_JSON_CHANNEL_ID = 1577069700561510623   # Salon privé backup-json (0 = copie désactivée)
COMMAND_ERRORS_CHANNEL_NAME = "commands-errors"   # rapports de bugs (sinon : salon de logs)
BACKUP_KEEP = 14                # Nombre de copies conservées
BACKUP_PART_BYTES = 8 * 1024 * 1024   # Au-delà, la copie est fractionnée en plusieurs fichiers
PURCHASE_DETAIL_DAYS = 90       # Les détails d'achats plus vieux sont archivés dans backup-json (0 = jamais)
PURCHASE_ARCHIVE_BATCH = 20000  # Nombre maximum d'achats par fichier d'archive
XP_FLUSH_SECONDS = 30           # L'XP est regroupée puis enregistrée à cet intervalle

# --- Système d'invitations ---
INVITE_ARRIVAL_CHANNEL_ID = 1477457433184960719   # Annonce "X a invité Y" à chaque arrivée
INVITE_DEPART_CHANNEL_ID = 1505846628546773143     # Annonce des départs (avec rappel de l'inviteur si connu)
INVITE_CASHOUT_CHANNEL_ID = 1544422573914198046    # Demandes de cashout + confirmation de paiement (logs permanents)
INVITE_DATA_CHANNEL_ID = 1544421684201652314       # Mémoire principale (soldes, compteurs, historique cashouts)
ALREADY_INVITED_CHANNEL_ID = 1544426137164455967   # Liste permanente des ID déjà invités une fois (anti-farming)
INVITE_REWARD_PER_INVITE = 10   # Robux crédités par invitation valide
INVITE_CASHOUT_MINIMUM = 50     # Solde minimum requis pour pouvoir cash out
INVITE_MIN_ACCOUNT_AGE_DAYS = 30  # Âge minimum du compte invité pour être crédité (anti-fraude)
INVITE_LEVEL_ROLES = {
    5:    1545842458225676440,
    10:   1545842516186632333,
    20:   1545842568250654781,
    30:   1545842605101817976,
    50:   1545842669866192967,
    100:  1545842701759422544,
    200:  1545842760496717894,
    300:  1545843672384536577,
    500:  1545842809662079289,
    1000: 1545842841643782314,
    2000: 1545842910119985252,
    3000: 1545842952708816966,
    4000: 1545843031671046164,
    5000: 1545843085592887326,
}

# --- Système de warns / big warns ---
WARN_LOG_CHANNEL_ID = 1545832162748792972   # Sauvegarde JSON pure des warns/big warns (ne pas lire à l'œil)
WARN_DISPLAY_CHANNEL_ID = 1545840009150464151   # Embeds lisibles des warns/big warns (pour consultation humaine)
WARN_SIMPLE_EXPIRY_DAYS = 30    # Un warn simple expire après ce délai s'il n'a jamais atteint 3
BIGWARN_EXPIRY_DAYS = 90        # Un big warn expire après ce délai sans nouveau big warn
BIGWARN_MUTE_1 = 1 * 86400       # Mute du 1er big warn (secondes)
BIGWARN_MUTE_2 = 3 * 86400       # Mute du 2e big warn
BIGWARN_BAN = 31 * 86400         # Ban du 3e big warn
WARNS_PER_BIGWARN = 3           # Nombre de warns simples consommés pour déclencher un big warn automatique

# --- Messages de bienvenue du système d'invitations (un choisi au hasard à chaque arrivée) ---
INVITE_WELCOME_CREDITED = [
    "🎉 Bienvenue {invited} ! Tu as été invité(e) par {inviter}, merci à lui/elle de faire grandir la communauté !",
    "👋 Bienvenue parmi nous, {invited} ! → invité(e) par {inviter} 🎉",
    "🎉 **{invited}** vient de nous rejoindre !\nInvité(e) par **{inviter}**",
    "🥳 Un nouveau visage ! Bienvenue {invited}, ravi de t'avoir avec nous grâce à {inviter} !",
    "📥 {invited} a rejoint le serveur, invité(e) par {inviter}. Bienvenue à toi !",
]
INVITE_WELCOME_ALREADY_SEEN = [
    "👋 {invited} nous rejoint à nouveau, ravis de te revoir !",
    "🔄 Rebonjour {invited}, content de te retrouver parmi nous !",
    "👋 {invited} est de retour, bienvenue à nouveau !",
]
INVITE_WELCOME_UNKNOWN = [
    "👋 Bienvenue {invited}, on est content de t'avoir parmi nous !",
    "🎉 {invited} vient de rejoindre le serveur, bienvenue à toi !",
]

OWNER_ID = 1339332485930160189                   # ID du propriétaire
MAIN_SERVER_ID = 1472951773026062482             # Serveur principal
BACKUP_SERVER_ID = 1481205788566618115           # Serveur de backup

RAID_THRESHOLD = 3                               # Nb suppressions déclenchant l'anti-raid
RAID_WINDOW = 600                                # Fenêtre de temps en secondes (10 minutes)
EVERYONE_LIMIT = 4                               # @everyone non autorisés avant quarantaine...
EVERYONE_WINDOW = 600                            # ...en autant de secondes
EVERYONE_WARN = False                            # Prévenir dans le salon et dans automod-logs
WEBHOOK_EVERYONE_LIMIT = 2                       # @everyone d'un webhook avant sa suppression

ROLE_BACKUP_CHANNEL_ID = 1481211118843203647     # Sauvegarde des rôles avant quarantaine
RAID_LOG_CHANNEL_ID = 1481211696109326466        # Logs des tentatives de raid
RAIDER_ROLE_ID = 1482735894745186435             # Rôle donné aux raiders

TICKET_MEMORY_CHANNEL_ID = 1482417571549544690   # Mémoire des configs de tickets
TABLE_LOG_CHANNEL_ID = 1483437540299243670       # Logs/sauvegarde du tableau de rémunération

# --- Roblox Group Funds ---
ROBLOX_GROUP_UGC = 35515170                      # Groupe Aavixyria UGC
ROBLOX_GROUP_CLOTHING = 16522178                 # Groupe Aavixyria Clothing
FUNDS_UGC_CHANNEL_ID = 1483505991994835057       # Salon funds UGC
FUNDS_CLOTHING_CHANNEL_ID = 1483508939504091187  # Salon funds Clothing

# --- Suivi des achats Roblox (groupe UGC + Clothing) ---
PURCHASE_LOG_CHANNEL_ID = 1547572927984173056         # Logs visuels des achats + sauvegarde JSON (double usage)
PURCHASE_LEADERBOARD_CHANNEL_ID = 1547572579332792420  # Topboard des plus gros acheteurs
TOTAL_RAISED_VOICE_CHANNEL_ID = 1547575628054925322     # Salon vocal affichant le total raised cumulatif
TOTAL_RAISED_LOG_CHANNEL_ID = 1547575762931032105        # Sauvegarde du total raised cumulatif
PURCHASE_PROCESSED_IDS_CAP = 500  # Nombre d'IDs de transactions conservés pour la déduplication

# --- Rôles et zones à vérifier toutes les 20 minutes ---
PERM_UNVERIFIED_EXCEPTION_CATEGORY = 1478663941168037898
PERM_PRE_VERIFICATION_EXCEPTION_CHANNELS = {
    1478669348989177997,
    1546173960662814751,  # Accessible même sans règlement accepté ni compte Roblox vérifié
    1546828980315885628,  # Idem
}

# --- Système de niveaux ---
LEVEL_UP_CHANNEL_ID = 1483746384610857092        # Salon de ping lors d'un niveau à rôle
XP_MEMORY_CHANNEL_ID = 1483747180853596190       # Sauvegarde de l'XP
LEVEL_ROLES = {
    5:   1483745785966366750,
    10:  1483745824906416138,
    15:  1483746241379827804,
    30:  1483745868648546414,
    50:  1483745915004129280,
    100: 1483745942468296704,
}
SLOTS_COOLDOWN = 600    # Secondes entre deux parties de slots
ROULETTE_MUTE = 120     # Durée du mute de la roulette
XP_COOLDOWN = 60        # Secondes entre deux gains d'XP par utilisateur
XP_MIN = 15             # XP minimum par message
XP_MAX = 25             # XP maximum par message

# --- Donations Roblox ---
DONATION_SCOREBOARD_CHANNEL_ID = 1484302892059066538  # Salon affichage scoreboard
DONATION_MEMORY_CHANNEL_ID = 1484303351649665116      # Salon logs/sauvegarde donations
DONATION_SECRET = os.getenv("DONATION_SECRET", "")  # Token secret Roblox → bot (obligatoire, sinon /donation est désactivé)

# --- Vérification OAuth Roblox ---
ROBLOX_CLIENT_ID     = "1726830513027825392"
ROBLOX_CLIENT_SECRET = os.getenv("ROBLOX_CLIENT_SECRET", "")
ROBLOX_REDIRECT_URI  = "https://vulnerable-angelfish-aavixyria-79722b21.koyeb.app/roblox/callback"
ROLE_ROBLOX_LINKED_ID    = 1484610496861700247   # Rôle attribué après liaison Roblox
ROBLOX_VERIFY_CHANNEL_ID = 1484611746101596351   # Seul salon visible par ce rôle
ROBLOX_LINKS_CHANNEL_ID  = 1484617094531387424   # Mémoire des liaisons Discord ↔ Roblox
# ==========================================

# --- État global ---
current_count = 0
last_user_id = None
active_counting_channel = 0
commands_on_backup = False
quarantined_users = {}
safe_users = set()
mutes_data = {}         # {"guild_id:user_id": {"had_verified": bool}} — membres actuellement mutés
backup_meta = {"last": None}
member_rules = {}                                   # règles personnelles, voir perms
settings_overrides = {}                             # réglages modifiés avec config
raid_mode = {"until": 0}                            # fin du mode raid (timestamp)
automod_settings = {"mode": "on", "rules": {}}      # on, test ou off ; règles désactivées individuellement
purchase_status = {}    # {"UGC": {"ok": ts, "error": str|None, "error_at": ts, "sale": ts}} — pour status
cookie_status = {"ok": None, "at": 0, "detail": ""}
purchase_items = {}     # {item_id: {"n": nom, "t": type}} — évite de répéter le nom dans chaque achat
ticket_configs = {}
table_data = {}
table_channel_id = None
table_message_id = None
funds_ugc_message_id = None
funds_clothing_message_id = None
xp_data = {}            # {user_id: {"xp": int, "level": int, "streak": int, "last_daily": str, "xp_today": int}}
xp_cooldowns = {}       # {user_id: last_xp_timestamp}
slots_cooldowns = {}    # {user_id: last_slots_timestamp}

# --- Anti-raid @everyone ---
everyone_tracker = {}   # {guild_id: {user_id: [timestamps]}}

# --- Donations ---
donations_data = {}     # {user_id: {"username": str, "total": int}}
scoreboard_message_id = None

# --- OAuth Roblox ---
oauth_states  = {}       # {state: discord_user_id} — temporaire pendant le flux OAuth
roblox_links  = {}       # {discord_user_id: {"roblox_id": str, "roblox_username": str}}

# --- TempBan / TempMute ---
tempban_data  = {}       # {"guild_id:user_id": {user_id, guild_id, end_time, reason, moderator_id, username}}
tempmute_data = {}       # même structure

# --- Bans classiques (remplace bans.json — persistance Discord dans BAN_LOG_CHANNEL_ID) ---
bans_data = {}            # {"guild_id:user_id": {user_id, guild_id, reason, end_time, moderator}}

# --- Giveaways (remplace giveaways.json — persistance Discord dans GIVEAWAY_MEMORY_CHANNEL_ID) ---
giveaway_data = {}        # {message_id: {channel_id, prize, condition, winners_count, end_time, participants, ended}}

# --- Système d'invitations ---
invite_cache = {}             # {guild_id: {code: {"uses": int, "inviter_id": int|None}, "__vanity__": {...}}} — en mémoire, reconstruit à chaque démarrage
recently_deleted_invites = {} # {guild_id: {code: {"inviter_id": int, "deleted_at": float}}} — filet de sécurité anti-course (10-15s)
invite_data = {}              # {"balances": {inviter_id: {"count","balance","total_earned"}}, "cashouts": {request_id: {...}}, "invited_by": {invited_id: inviter_id}}
already_invited_ids = set()   # IDs (str) déjà comptés comme invités une fois — jamais retirés (anti leave/rejoin farming)

# --- Système de warns / big warns ---
warn_data = {}   # {"guild_id:user_id": {"warns": int, "last_warn_at": float, "big_warns": int, "last_bigwarn_at": float, "history": [...]}}

# --- Suivi des achats Roblox ---
purchase_data = {}              # {tx_id: {"buyer_id","buyer_name","item_id","item_name","item_type","amount","group_id","at"}}
purchase_counts = {}            # {roblox_id: {"username","purchase_count","total_spent"}}
purchase_processed_ids = {}     # {"UGC": [tx_id, ...], "Clothing": [tx_id, ...]} — déduplication indépendante par groupe
purchase_leaderboard_message_ids = {"discord": None, "all": None}  # IDs des 2 messages de classement (édités en place)
total_raised = 0                # Total cumulatif de Robux générés (2 groupes confondus) depuis la valeur de départ définie

# --- Commandes admin/modo à tracer automatiquement ---
LOGGED_ADMIN_COMMANDS = {
    'kill', 'setcountchannel', 'setscore', 'lock', 'unlock', 'restore',
    'giveaway', 'msgdel', 'ban', 'tempban', 'pardon', 'kick', 'mute',
    'tempmute', 'unmute', 'safe', 'removesafe', 'TicketCreatingChannel',
    'SetTableChannel', 'AddTableLine', 'SetTableValue', 'RemoveTableValue',
    'GetTableUserValue', 'RemoveTopBoardRobux', 'backup', 'COMMANDSON',
    'setuprobloxverify', 'setupverify', 'quarantine', 'raidmode', 'automod', 'perms', 'PermsConfig', 'config', 'SetTotalRaised', 'BackupNow', 'BackupRestore', 'ManualLink', 'cashout', 'AdjustInviteBalance', 'ResetInviteFlag',
    'warn', 'bigwarn', 'unwarn', 'unbigwarn'
}

# --- Salons "mémoire" du bot : jamais loggés dans messages-log (ni suppression, ni édition) ---
MEMORY_CHANNELS = {
    DB_CHANNEL_ID, XP_MEMORY_CHANNEL_ID, DONATION_MEMORY_CHANNEL_ID,
    TICKET_MEMORY_CHANNEL_ID, TABLE_LOG_CHANNEL_ID, ROBLOX_LINKS_CHANNEL_ID,
    ROLE_BACKUP_CHANNEL_ID, TEMPBAN_LOG_CHANNEL_ID, TEMPMUTE_LOG_CHANNEL_ID,
    BAN_LOG_CHANNEL_ID, GIVEAWAY_MEMORY_CHANNEL_ID,
    MESSAGES_LOG_CHANNEL_ID, MEMBER_LOG_CHANNEL_ID,
    ADMIN_ACTIONS_LOG_CHANNEL_ID, VERIF_HISTORY_LOG_CHANNEL_ID,
    INVITE_ARRIVAL_CHANNEL_ID, INVITE_DEPART_CHANNEL_ID, INVITE_CASHOUT_CHANNEL_ID,
    INVITE_DATA_CHANNEL_ID, ALREADY_INVITED_CHANNEL_ID, WARN_LOG_CHANNEL_ID, WARN_DISPLAY_CHANNEL_ID,
    PURCHASE_LOG_CHANNEL_ID, PURCHASE_LEADERBOARD_CHANNEL_ID, TOTAL_RAISED_LOG_CHANNEL_ID,
}
# ==========================================

# ==========================================
# HELPERS — DURÉE
# ==========================================

def parse_duration(duration_str: str):
    """
    Parse une durée comme 10m, 2h, 3d.
    Retourne le nombre de secondes ou None si invalide.
    """
    match = re.fullmatch(r'(\d+)([mhd])', duration_str.lower().strip())
    if not match:
        return None
    value = int(match.group(1))
    unit  = match.group(2)
    if value <= 0:
        return None
    if unit == 'm':
        return value * 60
    if unit == 'h':
        return value * 3600
    if unit == 'd':
        return value * 86400
    return None


def format_duration(seconds: int) -> str:
    """Formate un nombre de secondes en chaîne lisible (ex: 2h30m, 1d12h)."""
    seconds = int(seconds)
    days    = seconds // 86400
    hours   = (seconds % 86400) // 3600
    minutes = (seconds % 3600)  // 60

    parts = []
    if days:
        parts.append(f"{days}j")
    if hours:
        parts.append(f"{hours}h")
    if minutes and not days:          # on n'affiche pas les minutes si > 1 jour
        parts.append(f"{minutes}m")
    return "".join(parts) if parts else "< 1m"

# ==========================================

# ==========================================
# STOCKAGE MONGODB
# ==========================================

class Store:
    """
    Enregistre les dictionnaires du bot dans MongoDB, un document par entrée : {"_id": clé, "v": valeur}.
    Seules les entrées modifiées sont écrites. Si une écriture échoue, elle est retentée automatiquement.
    """
    def __init__(self):
        self.client = None
        self.db = None
        self.lock = None
        self.backup_lock = None
        self.ready = False
        self.restoring = False  # True pendant une restauration : rien n'est enregistré
        self.snap = {}          # {collection: {clé: empreinte déjà enregistrée, ou None si incertaine}}
        self.dirty = set()
        self.touched = {}       # {collection: {clés modifiées}} pour les collections de KEYED
        self.last_alert = 0

    async def connect(self):
        uri = os.getenv("MONGODB_URI", "").strip().strip("\"'").strip()
        if not uri:
            raise RuntimeError("variable MONGODB_URI manquante")
        if self.client is None:
            self.lock = asyncio.Lock()
            self.backup_lock = asyncio.Lock()
            self.client = AsyncMongoClient(uri, serverSelectionTimeoutMS=10000, timeoutMS=20000)
            self.db = self.client[DB_NAME]
        doc = await self.db["meta"].find_one({"_id": "migration"})
        if not doc or not doc.get("done"):
            raise RuntimeError("migration non terminée : lance d'abord migration.py")

    @staticmethod
    def fingerprint(value):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)

    async def load(self, name):
        data = {}
        async for doc in self.db[name].find({}):
            data[doc["_id"]] = doc["v"]
        self.snap[name] = {k: self.fingerprint(v) for k, v in data.items()}
        return data

    def _diff(self, name):
        live = COLLECTIONS[name]()
        snap = self.snap.setdefault(name, {})
        ops, after = [], {}
        if name in KEYED:       # grosses collections : on ne regarde que les clés signalées
            live = {k: live[k] for k in self.touched.get(name, ()) if k in live}
        for k, v in live.items():
            fp = self.fingerprint(v)
            if snap.get(k) != fp:
                ops.append(ReplaceOne({"_id": k}, {"_id": k, "v": copy.deepcopy(v)}, upsert=True))
                after[k] = fp
        if name not in APPEND_ONLY and name not in KEYED:
            for k in list(snap):
                if k not in live:
                    ops.append(DeleteOne({"_id": k}))
                    after[k] = None
        return ops, after

    async def sync(self, *names) -> bool:
        """Enregistre ces collections (en une seule transaction s'il y en a plusieurs). False si échec."""
        if not self.ready or self.restoring:
            return False
        error = None
        async with self.lock:
            work = {}
            for name in names:
                self.dirty.discard(name)
                ops, after = self._diff(name)
                if ops:
                    work[name] = (ops, after)
            if not work:
                return True
            try:
                if len(work) == 1:
                    name, (ops, _) = next(iter(work.items()))
                    await self.db[name].bulk_write(ops, ordered=False)
                else:
                    async def transaction(session):
                        for n, (o, _) in work.items():
                            await self.db[n].bulk_write(o, ordered=True, session=session)
                    async with self.client.start_session() as session:
                        await session.with_transaction(transaction)
            except PyMongoError as e:
                # On ne sait pas ce qui a été écrit : ces entrées seront toutes réécrites au prochain essai
                error = e
                for name, (_, after) in work.items():
                    for k in after:
                        self.snap[name][k] = None
                    self.dirty.add(name)
            else:
                for name, (_, after) in work.items():
                    for k, fp in after.items():
                        if name in KEYED:
                            current = COLLECTIONS[name]().get(k)
                            if current is not None and self.fingerprint(current) == fp:
                                self.touched.get(name, set()).discard(k)
                        if name in APPEND_ONLY:
                            if self.fingerprint(COLLECTIONS[name]().get(k)) == fp:
                                COLLECTIONS[name]().pop(k, None)
                            self.snap[name].pop(k, None)
                        elif fp is None:
                            self.snap[name].pop(k, None)
                        else:
                            self.snap[name][k] = fp
        if error is not None:
            await self.alert(error)
            return False
        return True

    async def alert(self, error):
        print("Erreur MongoDB :", type(error).__name__)
        if time.time() - self.last_alert > 600:
            self.last_alert = time.time()
            try:
                await send_log(
                    f"⚠️ <@{OWNER_ID}> **MongoDB** : enregistrement impossible "
                    f"(`{type(error).__name__}`), nouvel essai automatique."
                )
            except Exception:
                pass

    def touch(self, name, key):
        self.touched.setdefault(name, set()).add(key)

    def mark(self, name):
        self.dirty.add(name)

    async def flush(self) -> bool:
        names = list(self.dirty)
        return await self.sync(*names) if names else True


store = Store()

# Collections écrites mais jamais relues par le bot (vidées de la mémoire après enregistrement)
APPEND_ONLY = {"purchases"}
# Collections pouvant devenir très grandes : chaque modification est signalée avec store.touch()
KEYED = {"purchase_counts"}
# Collections gérées directement dans MongoDB (incluses dans la copie de secours)
EXTRA_COLLECTIONS = ("purchase_monthly",)


def state_view():
    return {
        "counting": {"count": current_count, "last_user_id": last_user_id, "channel_id": active_counting_channel},
        "table_meta": {"channel_id": table_channel_id, "message_id": table_message_id},
        "scoreboard": {"message_id": scoreboard_message_id},
        "purchase_meta": {
            "processed_ids": purchase_processed_ids,
            "leaderboard_message_ids": purchase_leaderboard_message_ids,
        },
        "total_raised": {"value": total_raised},
        "backup": backup_meta,
        "raid_mode": raid_mode,
        "automod": automod_settings,
        "settings": settings_overrides,
    }


COLLECTIONS = {
    "xp":              lambda: xp_data,
    "donations":       lambda: donations_data,
    "roblox_links":    lambda: roblox_links,
    "bans":            lambda: bans_data,
    "tempbans":        lambda: tempban_data,
    "tempmutes":       lambda: tempmute_data,
    "mutes":           lambda: mutes_data,
    "giveaways":       lambda: giveaway_data,
    "warns":           lambda: warn_data,
    "tickets":         lambda: ticket_configs,
    "invite_balances": lambda: invite_data["balances"],
    "invite_cashouts": lambda: invite_data["cashouts"],
    "invited_by":      lambda: invite_data["invited_by"],
    "already_invited": lambda: {uid: True for uid in already_invited_ids},
    "table":           lambda: table_data,
    "purchases":       lambda: purchase_data,
    "purchase_counts": lambda: purchase_counts,
    "purchase_items":  lambda: purchase_items,
    "quarantine":      lambda: quarantined_users,
    "safe_users":      lambda: {str(uid): True for uid in safe_users},
    "member_rules":    lambda: member_rules,
    "state":           state_view,
}


async def load_all():
    """Charge toutes les données, avant que le bot ne se connecte aux événements Discord."""
    await store.connect()
    await apply_staged_restore()    # termine une restauration interrompue
    await load_data()


async def load_data():
    global xp_data, donations_data, roblox_links, bans_data, tempban_data, tempmute_data, mutes_data
    global giveaway_data, warn_data, ticket_configs, invite_data, already_invited_ids, table_data
    global purchase_counts, purchase_items, quarantined_users, safe_users, purchase_processed_ids
    global purchase_leaderboard_message_ids, total_raised, scoreboard_message_id, backup_meta
    global current_count, last_user_id, active_counting_channel, table_channel_id, table_message_id
    global raid_mode, automod_settings, settings_overrides, member_rules

    d = {}
    for name in COLLECTIONS:
        if name not in APPEND_ONLY:
            d[name] = await store.load(name)

    store.dirty.clear()
    store.touched.clear()
    purchase_data.clear()
    xp_data, donations_data, roblox_links = d["xp"], d["donations"], d["roblox_links"]
    bans_data, tempban_data, tempmute_data, mutes_data = d["bans"], d["tempbans"], d["tempmutes"], d["mutes"]
    giveaway_data, warn_data, ticket_configs = d["giveaways"], d["warns"], d["tickets"]
    invite_data = {"balances": d["invite_balances"], "cashouts": d["invite_cashouts"], "invited_by": d["invited_by"]}
    already_invited_ids = set(d["already_invited"])
    table_data, purchase_counts, quarantined_users = d["table"], d["purchase_counts"], d["quarantine"]
    safe_users = {int(uid) for uid in d["safe_users"]}
    purchase_items = d["purchase_items"]

    st = d["state"]
    counting = st.get("counting", {})
    current_count = counting.get("count", 0)
    last_user_id = counting.get("last_user_id")
    active_counting_channel = counting.get("channel_id", 0)
    table_channel_id = st.get("table_meta", {}).get("channel_id")
    table_message_id = st.get("table_meta", {}).get("message_id")
    scoreboard_message_id = st.get("scoreboard", {}).get("message_id")
    purchase_processed_ids = st.get("purchase_meta", {}).get("processed_ids", {})
    purchase_leaderboard_message_ids = st.get("purchase_meta", {}).get(
        "leaderboard_message_ids", {"discord": None, "all": None})
    # "0" et "" ne sont pas de vrais identifiants de vente
    for label in purchase_processed_ids:
        purchase_processed_ids[label] = [i for i in purchase_processed_ids[label] if i not in ("0", "", "None")]
    total_raised = st.get("total_raised", {}).get("value", 0)
    backup_meta = st.get("backup", {"last": None})
    raid_mode = st.get("raid_mode", {"until": 0})
    automod_settings = st.get("automod", {"mode": "on", "rules": {}})
    settings_overrides = {k: v for k, v in st.get("settings", {}).items() if k in SETTINGS}
    member_rules = d["member_rules"]
    apply_settings()
    store.ready = True


class BotixiryaBot(commands.Bot):
    async def setup_hook(self):
        # Exécuté avant la connexion aux événements : rien ne peut être écrasé pendant le chargement
        alerted = False
        while True:
            try:
                await load_all()
                break
            except Exception as e:
                print(f"Chargement MongoDB impossible ({type(e).__name__}), nouvel essai dans 30 s.")
                if not alerted:
                    alerted = True
                    detail = str(e) if isinstance(e, RuntimeError) else type(e).__name__
                    try:
                        chan = await self.fetch_channel(LOG_CHANNEL_ID)
                        await chan.send(f"❌ <@{OWNER_ID}> **Démarrage bloqué** : {detail}. Nouvel essai toutes les 30 s.")
                    except Exception:
                        pass
                await asyncio.sleep(30)

        self.add_view(GiveawayView(self))
        self.add_view(VerifyView())
        self.add_view(RobloxVerifyView())
        self.add_view(CloseTicketView())
        for ticket_id in ticket_configs:
            self.add_view(TicketCreateView(ticket_id))
        for request_id, record in invite_data["cashouts"].items():
            if record.get("status") == "pending":
                self.add_view(ConfirmPaymentView(request_id))

        async def stop():
            await self.close()
            os._exit(0)

        try:    # Koyeb envoie SIGTERM avant d'arrêter l'instance : on enregistre l'XP en attente
            asyncio.get_running_loop().add_signal_handler(
                signal.SIGTERM, lambda: asyncio.ensure_future(stop()))
        except (NotImplementedError, RuntimeError):
            pass

    async def close(self):
        if store.ready:
            try:
                await asyncio.wait_for(store.flush(), timeout=15)
            except Exception:
                pass
        await super().close()


@tasks.loop(seconds=XP_FLUSH_SECONDS)
async def flush_store():
    await store.flush()


def compact_purchase(buyer_id, item_id, amount, group_label, created_at):
    """Format compact : b=acheteur, i=objet, r=Robux, g=groupe, t=date (secondes)."""
    from datetime import datetime, timezone
    try:
        stamp = int(datetime.strptime(str(created_at)[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        stamp = int(time.time())
    return {"b": str(buyer_id), "i": str(item_id) if item_id is not None else "", "r": amount,
            "g": group_label, "t": stamp}


async def compact_old_purchases():
    """Convertit les achats déjà enregistrés dans l'ancien format (une seule fois)."""
    ops = []
    async for doc in store.db["purchases"].find({"v.buyer_id": {"$exists": True}}):
        v = doc["v"]
        if "buyer_id" not in v:
            continue
        if v.get("item_id") is not None:
            purchase_items.setdefault(str(v["item_id"]), {"n": v.get("item_name", "?"), "t": v.get("item_type", "Asset")})
        ops.append(ReplaceOne({"_id": doc["_id"]}, {"_id": doc["_id"], "v": compact_purchase(
            v["buyer_id"], v.get("item_id"), v.get("amount", 0), v.get("group_label", "?"), v.get("at"))}))
    if ops and await store.sync("purchase_items"):      # noms d'objets enregistrés avant de les retirer
        for i in range(0, len(ops), 500):
            await store.db["purchases"].bulk_write(ops[i:i + 500], ordered=False)


async def send_parts(chan, marker: str, filename: str, payload: bytes):
    """
    Envoie un fichier, fractionné si besoin, puis le relit pour vérifier qu'il est intact.
    Chaque message : MARQUEUR|identifiant|partie/total|sha256
    """
    limit = min(BACKUP_PART_BYTES, getattr(chan.guild, "filesize_limit", BACKUP_PART_BYTES) - 256 * 1024)
    parts = [payload[i:i + limit] for i in range(0, len(payload), limit)] or [b""]
    digest = hashlib.sha256(payload).hexdigest()
    set_id = str(time.time_ns() // 1_000_000)
    sent = []
    for n, part in enumerate(parts, start=1):
        name = filename if len(parts) == 1 else f"{filename}.part{n:03d}"
        sent.append(await chan.send(
            content=f"{marker}|{set_id}|{n}/{len(parts)}|{digest}",
            file=discord.File(io.BytesIO(part), filename=name)))
    check = hashlib.sha256()
    for msg in sent:
        check.update(await msg.attachments[0].read())
    if check.hexdigest() != digest:
        raise RuntimeError("fichier envoyé incorrect")
    return set_id


async def prune_backups(chan, keep: int):
    """Garde les `keep` dernières copies complètes. Ne touche ni aux archives ni à MIGRATION_BACKUP."""
    complete = [e for e in await list_backups(chan) if not e["migration"]]
    if len(complete) <= keep:
        return
    kept_ids = {m.id for e in complete[:keep] for m in e["parts"].values()}
    limit_id = min(kept_ids)
    async for m in chan.history(limit=2000):
        if (m.author.id == bot.user.id and m.content.startswith("MONGO_BACKUP|")
                and m.id < limit_id and m.id not in kept_ids):
            await m.delete()


async def make_backup(chan):
    """Copie complète de la base dans backup-json, relue après l'envoi. Lève une exception en cas d'échec."""
    async with store.backup_lock:
        if not await store.flush():
            raise RuntimeError("des données n'ont pas pu être enregistrées avant la copie")
        await compact_old_purchases()
        dump = {}
        async with store.lock:      # image cohérente : aucun enregistrement pendant la lecture
            for name in (*COLLECTIONS, *EXTRA_COLLECTIONS):
                dump[name] = {doc["_id"]: doc["v"] async for doc in store.db[name].find({})}
        raw = json.dumps(dump, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        del dump
        payload = await asyncio.to_thread(gzip.compress, raw)
        del raw
        today = discord.utils.utcnow().strftime("%Y-%m-%d")
        await send_parts(chan, "MONGO_BACKUP", f"botixirya-{today}.json.gz", payload)
        backup_meta["last"] = today
        await store.sync("state")


async def archive_old_purchases(chan):
    """
    Une fois par mois : envoie les vieux détails d'achats dans backup-json (gardés pour toujours), vérifie le fichier,
    puis les remplace dans MongoDB par des totaux mensuels par objet. Classements et Total Raised ne changent pas.
    """
    from datetime import datetime, timezone
    month = discord.utils.utcnow().strftime("%Y-%m")
    if not PURCHASE_DETAIL_DAYS or backup_meta.get("archive_month") == month:
        return
    cutoff = int(time.time()) - PURCHASE_DETAIL_DAYS * 86400
    while True:
        batch = {}
        if store.restoring:
            return
        async for doc in store.db["purchases"].find({"v.t": {"$lt": cutoff}}):
            if doc["v"].get("t", cutoff) >= cutoff:
                continue
            batch[doc["_id"]] = doc["v"]
            if len(batch) >= PURCHASE_ARCHIVE_BATCH:
                break
        if not batch:
            break
        used = {v["i"] for v in batch.values()}
        content = {"purchases": batch, "items": {i: purchase_items[i] for i in used if i in purchase_items}}
        raw = json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        payload = await asyncio.to_thread(gzip.compress, raw)
        await send_parts(chan, "PURCHASE_ARCHIVE", f"achats-jusqu-au-{time.strftime('%Y-%m-%d', time.gmtime(cutoff))}.json.gz", payload)

        keys = list(batch)
        for i in range(0, len(keys), 400):
            chunk, totals = keys[i:i + 400], {}
            for k in chunk:
                v = batch[k]
                when = datetime.fromtimestamp(v["t"], tz=timezone.utc).strftime("%Y-%m")
                agg = totals.setdefault(f"{when}:{v['g']}:{v['i']}", {"n": 0, "r": 0})
                agg["n"] += 1
                agg["r"] += v["r"]

            async def move(session):        # tout ou rien : un achat n'est jamais compté deux fois ni perdu
                await store.db["purchase_monthly"].bulk_write(
                    [UpdateOne({"_id": k}, {"$inc": {"v.n": a["n"], "v.r": a["r"]}}, upsert=True) for k, a in totals.items()],
                    session=session)
                await store.db["purchases"].bulk_write([DeleteOne({"_id": k}) for k in chunk], session=session)
            async with store.client.start_session() as session:
                await session.with_transaction(move)
    backup_meta["archive_month"] = month
    await store.sync("state")


@tasks.loop(hours=1)
async def daily_json_backup():
    """Une copie complète par jour dans backup-json, fractionnée si elle est trop grosse pour Discord."""
    today = discord.utils.utcnow().strftime("%Y-%m-%d")
    if store.restoring or not BACKUP_JSON_CHANNEL_ID or backup_meta.get("last") == today:
        return
    chan = bot.get_channel(BACKUP_JSON_CHANNEL_ID)
    if not chan:
        return await send_log("⚠️ **Copie de secours** : salon backup-json introuvable.")
    try:
        await make_backup(chan)
        await prune_backups(chan, BACKUP_KEEP)
    except Exception as e:
        return await send_log(f"⚠️ **Copie de secours** : échec (`{type(e).__name__}`), nouvel essai dans 1 h.")
    try:
        await archive_old_purchases(chan)
    except Exception as e:
        await send_log(f"⚠️ **Archive des achats** : échec (`{type(e).__name__}`), nouvel essai demain. Aucun achat perdu.")

# ==========================================

app = Flask('')

LEGAL_UPDATED = "December 4, 2026"

def _page(title: str, body: str, head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Aavixyria</title>{head}
<style>
  body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#1a1a2e;color:#e8e8f0;margin:0;line-height:1.6}}
  main{{max-width:760px;margin:0 auto;padding:48px 24px}}
  h1{{color:#fff;margin-top:0}} h2{{color:#fff;margin-top:32px;font-size:1.2em}}
  a{{color:#8ab4ff}} nav{{margin-bottom:32px}} nav a{{margin-right:16px}}
  .muted{{color:#9a9ab0;font-size:.9em}}
</style></head><body><main>
<nav><a href="/">Home</a><a href="/status">Status</a><a href="/privacy">Privacy Policy</a><a href="/terms">Terms of Service</a></nav>
{body}
</main></body></html>"""


@app.route('/')
def home():
    return _page("Roblox account linking", """
<h1>Aavixyria – Roblox account linking</h1>
<p>Aavixyria is the verification app of the <strong>Aavixyria Discord server</strong>.
It lets members link their Roblox account to their Discord account so the server can
confirm who they are on Roblox and give them access.</p>
<h2>How it works</h2>
<ol>
  <li>Join the Aavixyria Discord server and accept the rules.</li>
  <li>In the verification channel, click <strong>“Link my Roblox account 🎮”</strong>, then <strong>“Connect with Roblox”</strong>.</li>
  <li>You are sent to the official Roblox login page. Sign in and click <strong>Authorize</strong>.</li>
  <li>Roblox sends you back here, your account is linked, and you get the Member role on Discord.</li>
</ol>
<p>We only ask Roblox for your user ID and username (<code>openid</code> and <code>profile</code>).
We never see your Roblox password.</p>
""")


# --- Page d'état publique (/status et /status.json) ---
# Les mêmes vérifications que la commande <aav>status, sans aucun détail sensible.
STATUS_CACHE_SECONDS = 30
_status_cache = {"at": 0, "data": None}
_status_lock = Lock()


def _ago_text(stamp) -> str:
    if not stamp:
        return "never"
    s = max(0, int(time.time() - stamp))
    if s < 60:
        return f"{s}s ago"
    if s < 3600:
        return f"{s // 60} min ago"
    if s < 86400:
        return f"{s // 3600} h ago"
    return f"{s // 86400} d ago"


def _on_bot_loop(make_coro, timeout=5):
    """Exécute une coroutine sur la boucle du bot depuis le thread Flask."""
    loop = bot.loop
    return asyncio.run_coroutine_threadsafe(make_coro(), loop).result(timeout)


def _discord_ok() -> bool:
    try:
        return bot.is_ready() and not bot.is_closed()
    except Exception:
        return False


def collect_status() -> dict:
    checks = []

    def add(name, state, detail):      # state : ok, warn, down, wait
        checks.append({"name": name, "state": state, "detail": detail})

    # 1. Connexion Discord
    discord_ok = _discord_ok()
    if discord_ok:
        lat = bot.latency
        ms = round(lat * 1000) if math.isfinite(lat) else None
        uptime = _ago_text(BOT_STARTED_AT).replace(" ago", "")
        if ms is not None and ms > 1000:
            add("Discord bot", "warn", f"Connected, but slow ({ms} ms). Commands may lag.")
        else:
            add("Discord bot", "ok", f"Connected · {ms if ms is not None else '?'} ms · up for {uptime}")
    else:
        add("Discord bot", "down", "Not connected to Discord (starting up or offline).")

    # 2. Base de données
    db_ok = False
    if store.restoring:
        add("Database", "warn", "Maintenance: a backup is being restored. Commands are paused.")
    elif not store.ready:
        add("Database", "down", "Not loaded (starting up, or the database can't be reached).")
    elif not discord_ok:
        add("Database", "wait", "Loaded, waiting for the Discord connection to check it.")
    else:
        try:
            start = time.perf_counter()
            _on_bot_loop(lambda: store.db.command("ping"))
            ms = round((time.perf_counter() - start) * 1000)
            db_ok = True
            if store.dirty and time.time() - store.last_alert < 900:
                add("Database", "warn", "Reachable, but some saves failed recently. Retrying automatically.")
            else:
                add("Database", "ok", f"Connected · {ms} ms")
        except Exception:
            add("Database", "down", "Can't reach the database. Changes are kept in memory until it's back.")

    # 3. Vérification Roblox (OAuth)
    if not ROBLOX_CLIENT_SECRET:
        add("Roblox verification", "down", "Not configured.")
    elif not (discord_ok and store.ready) or store.restoring:
        add("Roblox verification", "down", "Unavailable while the bot or database is offline.")
    elif raid_mode_active():
        mins = max(1, int((raid_mode.get("until", 0) - time.time()) // 60) + 1)
        add("Roblox verification", "warn", f"Paused by anti-raid protection (about {mins} min left).")
    else:
        try:
            r = req_lib.get("https://apis.roblox.com/oauth/.well-known/openid-configuration", timeout=5)
            if r.status_code == 200:
                add("Roblox verification", "ok", "Working. Members can link their Roblox account.")
            else:
                add("Roblox verification", "warn", f"Roblox login is having trouble (HTTP {r.status_code}).")
        except Exception:
            add("Roblox verification", "warn", "Roblox login isn't responding right now.")

    # 4. Statistiques des groupes Roblox (ventes + fonds)
    problems = []
    if cookie_status["ok"] is False:
        problems.append("Roblox connection for group stats isn't working")
    for label in ("UGC", "Clothing"):
        st = purchase_status.get(label, {})
        if st.get("error"):
            if st["error"] == "HTTP 429":
                problems.append(f"{label} sales: Roblox is rate-limiting, retrying (last read {_ago_text(st.get('ok'))})")
            else:
                problems.append(f"{label} sales can't be read (last read {_ago_text(st.get('ok'))})")
    if problems:
        add("Roblox group stats", "warn", "; ".join(problems) + ". Total Raised may be behind.")
    elif not any(purchase_status.get(l, {}).get("ok") for l in ("UGC", "Clothing")):
        add("Roblox group stats", "wait", "Not checked yet since the last restart.")
    else:
        last = max(purchase_status.get(l, {}).get("ok", 0) for l in ("UGC", "Clothing"))
        add("Roblox group stats", "ok", f"Sales and funds up to date (checked {_ago_text(last)}).")

    # 5. Dons
    if DONATION_SECRET and DONATION_SECRET != "change_moi":
        add("Donations", "ok", "Accepting in-game donations.")
    else:
        add("Donations", "down", "Disabled (not configured).")

    # 6. Copies de secours
    last = backup_meta.get("last") if isinstance(backup_meta, dict) else None
    today = discord.utils.utcnow().strftime("%Y-%m-%d")
    yesterday = (discord.utils.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
    if last in (today, yesterday):
        add("Daily backup", "ok", f"Last backup: {last}")
    elif not discord_ok:
        add("Daily backup", "wait", f"Last backup: {last or 'none'}. Waiting for the bot to start.")
    else:
        add("Daily backup", "warn", f"Last backup: {last or 'none'}. Older than a day.")

    # 7. Tâches automatiques
    if not discord_ok:
        add("Background tasks", "wait", "Start once the bot is connected.")
    else:
        stopped = [l for l in ALL_LOOPS if not l.is_running()]
        if stopped:
            add("Background tasks", "warn",
                f"{len(stopped)} of {len(ALL_LOOPS)} stopped (giveaways, timers, counters…). Restarting automatically.")
        else:
            add("Background tasks", "ok", f"All {len(ALL_LOOPS)} running (giveaways, tempbans, counters, backups…).")

    core_down = any(c["state"] == "down" for c in checks[:2])
    if core_down:
        overall = "DOWN"
    elif any(c["state"] in ("warn", "down") for c in checks):
        overall = "DEGRADED"
    else:
        overall = "OK"
    return {"overall": overall, "checked_at": int(time.time()), "checks": checks}


def get_status() -> dict:
    with _status_lock:
        if _status_cache["data"] is None or time.time() - _status_cache["at"] > STATUS_CACHE_SECONDS:
            try:
                _status_cache["data"] = collect_status()
            except Exception:
                _status_cache["data"] = {"overall": "DOWN", "checked_at": int(time.time()), "checks": [
                    {"name": "Status check", "state": "down", "detail": "The status check itself failed."}]}
            _status_cache["at"] = time.time()
        return _status_cache["data"]


@app.route('/status.json')
def status_json():
    data = get_status()
    return data, (503 if data["overall"] == "DOWN" else 200)


@app.route('/status')
def status_page():
    data = get_status()
    headline = {
        "OK":       ("#2ecc71", "All systems operational"),
        "DEGRADED": ("#f1c40f", "Some parts are having issues"),
        "DOWN":     ("#e74c3c", "Major outage"),
    }[data["overall"]]
    icons = {"ok": ("#2ecc71", "Operational"), "warn": ("#f1c40f", "Issues"),
             "down": ("#e74c3c", "Down"), "wait": ("#9a9ab0", "Waiting")}
    rows = ""
    for c in data["checks"]:
        color, label = icons[c["state"]]
        rows += (f'<div class="row"><span class="dot" style="background:{color}"></span>'
                 f'<div class="txt"><strong>{html_escape(c["name"])}</strong>'
                 f'<span class="state" style="color:{color}">{label}</span>'
                 f'<div class="muted">{html_escape(c["detail"])}</div></div></div>')
    checked = time.strftime("%H:%M:%S UTC", time.gmtime(data["checked_at"]))
    body = f"""
<style>
  .banner{{border-radius:12px;padding:20px 24px;margin-bottom:24px;background:#24243e;border-left:6px solid {headline[0]}}}
  .banner h1{{margin:0;font-size:1.5em}}
  .row{{display:flex;gap:14px;align-items:flex-start;background:#24243e;border-radius:10px;padding:14px 18px;margin-bottom:10px}}
  .dot{{width:12px;height:12px;border-radius:50%;margin-top:7px;flex:none}}
  .txt{{flex:1}} .state{{float:right;font-size:.9em;font-weight:600}}
</style>
<div class="banner"><h1>{headline[1]}</h1>
<div class="muted">Botixirya Status: {data["overall"]}</div></div>
{rows}
<p class="muted">Checked at {checked}. This page refreshes every minute.
Machine-readable version: <a href="/status.json">/status.json</a></p>
"""
    return _page("Status", body, head='\n<meta http-equiv="refresh" content="60">'), \
        (503 if data["overall"] == "DOWN" else 200)


@app.route('/privacy')
def privacy():
    return _page("Privacy Policy", f"""
<h1>Privacy Policy</h1>
<p class="muted">Last updated: {LEGAL_UPDATED}</p>
<p>This policy explains what the Aavixyria app (the “App”, run together with the Botixirya Discord bot)
collects when you link your Roblox account to your Discord account, and how that data is used.</p>

<h2>What we collect</h2>
<ul>
  <li><strong>From Roblox</strong> (with your permission, through Roblox OAuth): your Roblox user ID and username.</li>
  <li><strong>From Discord</strong>: your Discord user ID and username, because you start the linking from our Discord server.</li>
  <li>The date and time the link was made.</li>
</ul>
<p>We do <strong>not</strong> receive your Roblox password, email address, phone number or payment information.
The Roblox access token is used once, right after you authorize, to read your user ID and username. It is not stored.</p>

<h2>Permissions we request</h2>
<ul>
  <li><code>openid</code>: confirms your Roblox identity (your Roblox user ID).</li>
  <li><code>profile</code>: reads your Roblox username so moderators can recognise you.</li>
</ul>

<h2>How we use it</h2>
<ul>
  <li>To verify that you own the Roblox account you link, and give you the Member role on the Aavixyria Discord server.</li>
  <li>To stop one Roblox account from being linked to several Discord accounts.</li>
  <li>To let server staff see which Roblox account belongs to which member (moderation, support, giveaways and rewards for our Roblox groups).</li>
</ul>
<p>We do not sell, rent or share your data with anyone else, and we do not use it for advertising.</p>

<h2>Where it is stored</h2>
<p>Link records are stored in private, staff-only channels of the Aavixyria Discord server and in the bot's memory
while it runs (hosted on Koyeb). Only the server owner and authorised staff can see them.</p>

<h2>How long we keep it</h2>
<p>We keep your link while you are a member of the server. It is deleted automatically when you leave the server
or when you unlink your account.</p>

<h2>Your rights / deleting your data</h2>
<p>You can unlink your account at any time by typing <code>&lt;aav&gt;unlink</code> on the Aavixyria Discord server
and confirming. Your link is deleted immediately. You can also open a ticket or message the server owner, and we will
remove it within 30 days. You can revoke the App's access at any time in your Roblox account settings
(authorized / third-party apps).</p>

<h2>Children</h2>
<p>The App is only for users who meet the age requirements of both Roblox and Discord.</p>

<h2>Changes</h2>
<p>If this policy changes, we will update the date above and announce it on the Discord server.</p>

<h2>Contact</h2>
<p>Questions? Open a ticket on the Aavixyria Discord server.</p>
<p class="muted">Aavixyria is not affiliated with, endorsed by, or sponsored by Roblox Corporation or Discord Inc.</p>
""")


@app.route('/terms')
def terms():
    return _page("Terms of Service", f"""
<h1>Terms of Service</h1>
<p class="muted">Last updated: {LEGAL_UPDATED}</p>
<p>By using the Aavixyria app (the “App”) to link your Roblox account to your Discord account, you agree to these terms.</p>

<h2>1. What the App does</h2>
<p>The App verifies your Roblox account through the official Roblox login (OAuth) and links it to your Discord account
on the Aavixyria Discord server. It is free.</p>

<h2>2. Your account</h2>
<ul>
  <li>You may only link a Roblox account that you own.</li>
  <li>Each Roblox account can be linked to only one Discord account.</li>
  <li>You must follow the Roblox Terms of Use, the Discord Terms of Service and the rules of the Aavixyria Discord server.</li>
</ul>

<h2>3. Acceptable use</h2>
<p>Do not try to abuse, attack, overload or get around the App, impersonate someone else, or link accounts you do not own.
Staff can remove a link or remove access to the server if these terms or the server rules are broken.</p>

<h2>4. Unlinking</h2>
<p>You can unlink your account at any time with the <code>&lt;aav&gt;unlink</code> command on the Discord server
(or by opening a ticket), and you can revoke the App's access in your Roblox account settings. Unlinking removes the
Member role until you link again. See the <a href="/privacy">Privacy Policy</a> for how your data is handled.</p>

<h2>5. No warranty</h2>
<p>The App is provided “as is”. We do our best to keep it working, but it may be unavailable at times, and we are not
responsible for losses caused by downtime, by Roblox or Discord, or by misuse.</p>

<h2>6. Changes</h2>
<p>We may update these terms. The date above shows the latest version, and changes are announced on the Discord server.</p>

<h2>7. Contact</h2>
<p>Open a ticket on the Aavixyria Discord server.</p>
<p class="muted">Aavixyria is not affiliated with, endorsed by, or sponsored by Roblox Corporation or Discord Inc.</p>
""")

async def apply_donation(user_id: str, username: str, amount: int) -> int:
    entry = donations_data.setdefault(user_id, {"username": username, "total": 0})
    entry["username"] = username
    entry["total"] += amount
    total = entry["total"]
    asyncio.ensure_future(refresh_scoreboard())
    await store.sync("donations")      # en cas d'échec : retenté automatiquement
    return total


@app.route('/donation', methods=['POST'])
def receive_donation():
    if not DONATION_SECRET or DONATION_SECRET == "change_moi":
        return {"error": "DONATION_SECRET non configure"}, 503
    token = request.headers.get("X-Secret-Token", "")
    if not hmac.compare_digest(token.encode("utf-8"), DONATION_SECRET.encode("utf-8")):
        return {"error": "Unauthorized"}, 401
    if not store.ready or store.restoring:
        return {"error": "Starting"}, 503

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Invalid JSON"}, 400

    user_id = str(data.get("userId", ""))
    username = str(data.get("username", "Inconnu"))
    try:
        amount = int(data.get("amount", 0))
    except (TypeError, ValueError, OverflowError):
        return {"error": "Invalid data"}, 400

    if not user_id or amount <= 0:
        return {"error": "Invalid data"}, 400

    expected = donations_data.get(user_id, {}).get("total", 0) + amount
    future = asyncio.run_coroutine_threadsafe(apply_donation(user_id, username, amount), bot.loop)
    try:
        total = future.result(timeout=15)
    except Exception:
        total = expected   # la donation est comptée en mémoire, l'enregistrement sera retenté
    return {"success": True, "total": total}, 200


async def notify_oauth_expired(user_id: int):
    try:
        user = await bot.fetch_user(user_id)
        await user.send(
            "⏱️ **Roblox verification expired**\n"
            "Your session expired (more than 10 minutes).\n"
            "Go back to the server and click the button again to start over."
        )
    except:
        pass


def _result_page(title: str, *lines: str, status: int = 200):
    """Page affichée après le retour de Roblox (succès ou erreur)."""
    body = f'<div style="text-align:center;padding-top:24px"><h1>{title}</h1>'
    body += "".join(f"<p>{line}</p>" for line in lines) + "</div>"
    return _page("Roblox verification", body), status


@app.route('/roblox/callback')
def roblox_callback():
    import requests as req_lib
    code  = request.args.get("code", "")
    state = request.args.get("state", "")

    if not code or not state:
        return _result_page("❌ Missing information",
                            "This page must be opened from the Roblox sign-in. Start again from Discord.", status=400)

    if not store.ready or store.restoring:
        return _result_page("⏳ The bot is busy", "Reload this page in a minute.", status=503)

    state_data = oauth_states.pop(state, None)
    if not state_data:
        return _result_page("❌ Session expired or invalid",
                            "Go back to Discord and click the button again.", status=400)
    if time.time() > state_data.get("expires_at", 0):
        asyncio.run_coroutine_threadsafe(notify_oauth_expired(state_data["user_id"]), bot.loop)
        return _result_page("⏱️ Session expired",
                            "You took more than 10 minutes. Go back to Discord and start again.", status=400)
    discord_user_id = state_data["user_id"]

    try:
        token_resp = req_lib.post(
            "https://apis.roblox.com/oauth/v1/token",
            data={
                "grant_type":    "authorization_code",
                "code":          code,
                "redirect_uri":  ROBLOX_REDIRECT_URI,
                "client_id":     ROBLOX_CLIENT_ID,
                "client_secret": ROBLOX_CLIENT_SECRET,
            },
            timeout=10
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            return _result_page("❌ Roblox sign-in failed",
                                "Roblox did not confirm the sign-in. Go back to Discord and try again.", status=400)
    except Exception:
        return _result_page("❌ Roblox is not responding",
                            "Please try again in a few minutes from Discord.", status=502)

    try:
        user_resp = req_lib.get(
            "https://apis.roblox.com/oauth/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10
        )
        roblox_info = user_resp.json()
        roblox_id       = roblox_info.get("sub", "?")
        roblox_username = roblox_info.get("preferred_username", "Unknown")
    except Exception:
        return _result_page("❌ Roblox is not responding",
                            "Your Roblox profile could not be read. Try again in a few minutes from Discord.", status=502)

    asyncio.run_coroutine_threadsafe(
        assign_roblox_role(discord_user_id, roblox_id, roblox_username),
        bot.loop
    )

    return _result_page("✅ Roblox account linked!",
                        f"Welcome <strong>{html_escape(roblox_username)}</strong>!",
                        "You can close this page and go back to Discord.")


async def save_roblox_links():
    await store.sync("roblox_links")


async def resolve_roblox_user(identifier: str):
    """
    Résout un identifiant Roblox (pseudo OU ID numérique) via l'API publique Roblox
    (aucune authentification requise). Retourne (roblox_id, roblox_username) sous
    forme de chaînes, ou (None, None) si introuvable / erreur réseau.
    """
    identifier = identifier.strip()
    if not identifier:
        return None, None
    try:
        async with aiohttp.ClientSession() as session:
            if identifier.isdigit():
                async with session.get(
                    f"https://users.roblox.com/v1/users/{identifier}",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status != 200:
                        return None, None
                    data = await resp.json()
                    return str(data.get("id")), data.get("name")
            else:
                async with session.post(
                    "https://users.roblox.com/v1/usernames/users",
                    json={"usernames": [identifier], "excludeBannedUsers": False},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status != 200:
                        return None, None
                    data = await resp.json()
                    results = data.get("data", [])
                    if not results:
                        return None, None
                    return str(results[0].get("id")), results[0].get("name")
    except Exception:
        return None, None


async def assign_roblox_role(discord_user_id: int, roblox_id: str, roblox_username: str):
    global roblox_links
    if str(discord_user_id) in quarantined_users:
        return

    for uid, data in roblox_links.items():
        if data.get("roblox_id") == roblox_id and int(uid) != discord_user_id:
            return

    for guild in bot.guilds:
        member = guild.get_member(discord_user_id)
        if not member:
            try:
                member = await guild.fetch_member(discord_user_id)
            except:
                continue

        linked_role     = guild.get_role(ROLE_ROBLOX_LINKED_ID)
        verified_role   = guild.get_role(ROLE_VERIFIED_ID)
        unverified_role = guild.get_role(ROLE_UNVERIFIED_ID)

        try:
            if is_muted(member.id, guild.id):
                mutes_data[f"{guild.id}:{member.id}"]["had_verified"] = True   # rendu à la fin du mute
                await store.sync("mutes")
            elif verified_role:
                await member.add_roles(verified_role, reason="Vérification Roblox complète")
            if linked_role and linked_role in member.roles:
                await member.remove_roles(linked_role, reason="Vérification Roblox complète")
            if unverified_role and unverified_role in member.roles:
                await member.remove_roles(unverified_role, reason="Vérification Roblox complète")
        except Exception as e:
            await send_log(f"⚠️ Erreur attribution rôle Membre OAuth : {e}")
            return

        roblox_links[str(discord_user_id)] = {
            "roblox_id":       roblox_id,
            "roblox_username": roblox_username,
            "linked_at":       discord.utils.utcnow().strftime("%d/%m/%Y à %H:%M")
        }
        await save_roblox_links()

        # Log dans verif-history
        verif_chan = bot.get_channel(VERIF_HISTORY_LOG_CHANNEL_ID)
        if verif_chan:
            embed = discord.Embed(
                title="🎮 Compte Roblox lié — Vérification complète",
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.add_field(name="Discord",        value=f"{member.mention} (`{discord_user_id}`)", inline=True)
            embed.add_field(name="Pseudo Discord", value=str(member),                               inline=True)
            embed.add_field(name="Roblox",         value=f"**{roblox_username}**",                  inline=True)
            embed.add_field(name="Roblox ID",      value=f"`{roblox_id}`",                          inline=True)
            embed.add_field(
                name="Profil Roblox",
                value=f"[Voir sur Roblox](https://www.roblox.com/users/{roblox_id}/profile)",
                inline=True
            )
            await verif_chan.send(embed=embed)

        try:
            await member.send(
                f"✅ **Roblox account linked successfully!**\n"
                f"Roblox: **{roblox_username}**\n"
                f"Welcome to our community!"
            )
        except:
            pass
        break


def run():
    port = int(os.environ.get("PORT", 8000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True   # Nécessaire pour le compteur "membres en ligne" — doit AUSSI être activé
                            # dans le Discord Developer Portal (onglet Bot > Privileged Gateway Intents > Presence Intent)
intents.invites = True     # Nécessaire pour on_invite_create/on_invite_delete (système d'invitations). Non privilégié,
                            # rien à activer dans le portail — mais le bot doit avoir la permission "Gérer le serveur"
                            # pour pouvoir lire guild.invites().
bot = BotixiryaBot(command_prefix=COMMAND_PREFIX, intents=intents, help_command=None)
bot.remove_command('help')

# --- Vérification globale : serveur backup ---
@bot.check
async def global_backup_check(ctx):
    if ctx.guild and ctx.guild.id == BACKUP_SERVER_ID:
        if ctx.command and ctx.command.name in ('backup', 'COMMANDSON'):
            return True
        return commands_on_backup
    if store.restoring:
        raise MaintenanceError()
    if ctx.command and ctx.author.id != OWNER_ID and ctx.command.name in rules_of(ctx.author.id).get("deny", ()):
        raise DeniedCommand()
    return True

# ==========================================
# ERREURS — MESSAGES CLAIRS ET RAPPORTS DE BUGS
# ==========================================

USAGES = {
    "ManualLink": "@user <pseudo_ou_id_roblox>",
    "setscore": "<nombre>",
    "giveaway": "[minutes] [nb_gagnants] [prix] [condition]  (avec les crochets)",
    "msgdel": "<nombre> (@user)",
    "ban": "@user <minutes, 0 = permanent> (raison)",
    "tempban": "@user <10m, 2h ou 7d> (raison)",
    "pardon": "<@user ou ID>",
    "kick": "@user (raison)",
    "mute": "@user (raison)",
    "tempmute": "@user <10m, 2h ou 7d> (raison)",
    "unmute": "@user",
    "safe": "<@user ou ID>",
    "removesafe": "<@user ou ID>",
    "TicketCreatingChannel": "[category_id] [logs_id] [Message] [InsideMessage] [channel_id]  (avec les crochets)",
    "AddTableLine": "@user <valeur> <profession>",
    "SetTableValue": "@user <valeur>",
    "RemoveTableValue": "@user",
    "GetTableUserValue": "@user (value, total, profession ou time)",
    "SetTotalRaised": "<montant>  (ex : 1250000 ou 1.25M)",
    "RemoveTopBoardRobux": "<pseudo> <montant>",
    "cashout": "<montant>",
    "AdjustInviteBalance": "@user <montant> (raison)",
    "ResetInviteFlag": "@user",
    "warn": "@user (raison)",
    "bigwarn": "@user (raison)",
    "warnings": "@user",
    "unwarn": "@user",
    "unbigwarn": "@user",
    "rps": "@user",
    "8ball": "<question>",
    "ship": "@user1 @user2",
    "tictactoe": "@user",
    "BackupRestore": "<numéro affiché par BackupList>",
    "quarantine": "(@user) (raison)  — sans argument : liste",
    "raidmode": "(on/off) (minutes)",
    "perms": "(@user) (exempter/surveiller/autoriser/interdire/normal/limite/reset) (valeur)",
    "PermsConfig": "(@user)  — panneau graphique",
    "config": "(réglage) (valeur ou reset)",
    "automod": "(on/test/off) ou (spam/links/invites/mentions) (on/off)",
    # arguments facultatifs
    "invites": "(@user)", "roll": "(nombre de faces)", "rank": "(@user)", "streak": "(@user)",
    "howgay": "(@user)", "profile": "(@user ou pseudo)", "RobuxDonatedProfile": "(@user ou pseudo)",
}
OWNER_COMMANDS = {
    'setupverify', 'setuprobloxverify', 'ManualLink', 'kill', 'safe', 'removesafe', 'SetTableChannel',
    'AddTableLine', 'SetTableValue', 'RemoveTableValue', 'GetTableUserValue', 'SetTotalRaised',
    'RemoveTopBoardRobux', 'AdjustInviteBalance', 'ResetInviteFlag', 'backup', 'COMMANDSON',
    'status', 'BackupNow', 'BackupList', 'BackupRestore', 'TestError',
    'quarantine', 'raidmode', 'automod', 'perms', 'PermsConfig', 'config',
}
PERMISSION_NAMES = {
    "administrator": "Administrateur", "ban_members": "Bannir des membres", "kick_members": "Expulser des membres",
    "manage_messages": "Gérer les messages", "manage_roles": "Gérer les rôles", "manage_channels": "Gérer les salons",
}
SECRET_ENV = ("DISCORD_TOKEN", "MONGODB_URI", "ROBLOX_COOKIE", "ROBLOX_CLIENT_SECRET", "DONATION_SECRET")
BUG_REPORT_DELAY = 600      # un même bug n'est détaillé qu'une fois toutes les 10 minutes
bug_reports = {}            # {code: {"at": timestamp, "skipped": int}}


class MaintenanceError(commands.CheckFailure):
    """Commande refusée pendant une restauration."""


def scrub(text: str) -> str:
    """Retire les mots de passe et tokens d'un texte avant de l'envoyer sur Discord."""
    for name in SECRET_ENV:
        value = os.getenv(name, "").strip().strip("\"'").strip()
        if len(value) >= 6:
            text = text.replace(value, "[secret]")
    return re.sub(r"mongodb(\+srv)?://\S+", "[mongodb]", text)


def bug_code(exc: BaseException) -> str:
    """Code court, identique à chaque fois que le même bug se produit."""
    frames = traceback.extract_tb(exc.__traceback__)
    where = "|".join(f"{os.path.basename(f.filename)}:{f.name}:{f.lineno}" for f in frames)
    return hashlib.sha1(f"{type(exc).__name__}|{where}".encode("utf-8")).hexdigest()[:6].upper()


def errors_channel():
    guild = bot.get_guild(MAIN_SERVER_ID)
    chan = discord.utils.get(guild.text_channels, name=COMMAND_ERRORS_CHANNEL_NAME) if guild else None
    return chan or bot.get_channel(LOG_CHANNEL_ID)


async def report_bug(where: str, exc: BaseException) -> str:
    """Envoie le détail d'un bug dans commands-errors et retourne son code."""
    code = bug_code(exc)
    now = time.time()
    entry = bug_reports.get(code)
    if entry and now - entry["at"] < BUG_REPORT_DELAY:
        entry["skipped"] += 1
        return code
    skipped = entry["skipped"] if entry else 0
    bug_reports[code] = {"at": now, "skipped": 0}
    if len(bug_reports) > 500:
        bug_reports.pop(next(iter(bug_reports)))

    text = scrub("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    print(f"[BUG {code}] {scrub(where)}\n{text}", file=sys.stderr, flush=True)
    header = f"🐞 **Bug `{code}`** — {scrub(where)}"[:500]
    if skipped:
        header += f"\n(répété {skipped} fois depuis le dernier rapport)"
    try:
        chan = errors_channel()
        if chan:
            await chan.send(
                content=header,
                file=discord.File(io.BytesIO(text.encode("utf-8")), filename=f"bug-{code}.txt"),
                allowed_mentions=discord.AllowedMentions.none()
            )
    except Exception:
        pass
    return code


def command_usage(command) -> str:
    return f"{COMMAND_PREFIX}{command.name} {USAGES.get(command.name, '')}".strip()


async def reply_error(ctx, text: str):
    try:
        await ctx.send(text, delete_after=25, allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException:
        pass


def suggest_command(ctx, name: str):
    """Nom de commande le plus proche, parmi celles que l'auteur peut utiliser."""
    is_owner = ctx.author.id == OWNER_ID
    perms = getattr(ctx.author, "guild_permissions", None)
    is_staff = is_owner or bool(perms and perms.administrator)
    names = {}
    for c in bot.commands:
        if c.name in OWNER_COMMANDS and not is_owner:
            continue
        if c.name in LOGGED_ADMIN_COMMANDS and c.name != "cashout" and not is_staff:
            continue
        names[c.name.lower()] = c.name
    close = difflib.get_close_matches(name.lower(), list(names), n=1, cutoff=0.6)
    return names[close[0]] if close else None


@bot.event
async def on_command_error(ctx, error):
    name = ctx.command.name if ctx.command else None
    # Serveur de backup désactivé : le bot reste muet, comme avant
    if ctx.guild and ctx.guild.id == BACKUP_SERVER_ID and not commands_on_backup and name not in ('backup', 'COMMANDSON'):
        return
    role_ids = {r.id for r in getattr(ctx.author, "roles", [])}
    if ctx.author.id != OWNER_ID and role_ids & {MUTED_ROLE_ID, RAIDER_ROLE_ID, ROLE_UNVERIFIED_ID}:
        if not isinstance(error, commands.CommandInvokeError):
            return

    if isinstance(error, commands.CommandNotFound):
        typed = (ctx.invoked_with or "")[:40].replace("`", "")
        close = suggest_command(ctx, typed)
        hint = f"Tu voulais dire `{COMMAND_PREFIX}{close}` ?" if close else f"Tape `{COMMAND_PREFIX}help` pour voir la liste."
        return await reply_error(ctx, f"❓ La commande `{COMMAND_PREFIX}{typed}` n'existe pas. {hint}")

    if isinstance(error, MaintenanceError):
        return await reply_error(ctx, "⏳ Restauration des données en cours, réessaie dans une minute.")

    if isinstance(error, DeniedCommand):
        return await reply_error(ctx, "🚫 Tu n'as pas accès à cette commande.")
    if isinstance(error, HierarchyError):
        return await reply_error(ctx, "❌ Tu ne peux pas faire ça à quelqu'un qui a un rôle égal ou supérieur au tien.")

    if name in OWNER_COMMANDS and ctx.author.id != OWNER_ID and isinstance(error, commands.UserInputError):
        return await reply_error(ctx, "❌ Commande réservée au propriétaire.")

    if isinstance(error, commands.MissingPermissions):
        needed = ", ".join(PERMISSION_NAMES.get(p, p) for p in error.missing_permissions)
        return await reply_error(ctx, f"❌ Tu n'as pas la permission d'utiliser cette commande (il faut : {needed}).")
    if isinstance(error, commands.BotMissingPermissions):
        needed = ", ".join(PERMISSION_NAMES.get(p, p) for p in error.missing_permissions)
        return await reply_error(ctx, f"❌ Il me manque une permission : {needed}.")
    if isinstance(error, commands.CommandOnCooldown):
        return await reply_error(ctx, f"⏳ Attends encore {math.ceil(error.retry_after)} s avant de réutiliser cette commande.")
    if isinstance(error, commands.CheckFailure):
        return

    if isinstance(error, (commands.MemberNotFound, commands.UserNotFound)):
        who = str(error.argument)[:60].replace("`", "")
        return await reply_error(ctx, f"❌ Membre introuvable : `{who}`.\nMentionne-le avec @ ou utilise son ID.\nUtilisation : `{command_usage(ctx.command)}`")
    if isinstance(error, commands.MissingRequiredArgument):
        return await reply_error(ctx, f"❌ Il manque une information.\nUtilisation : `{command_usage(ctx.command)}`")
    if isinstance(error, commands.ArgumentParsingError):
        return await reply_error(ctx, f"❌ Problème de guillemets dans ta commande.\nUtilisation : `{command_usage(ctx.command)}`")
    if isinstance(error, commands.UserInputError):
        return await reply_error(ctx, f"❌ Une valeur n'est pas valide (nombre ou membre attendu).\nUtilisation : `{command_usage(ctx.command)}`")

    original = getattr(error, "original", error)
    if isinstance(original, discord.Forbidden):
        return await reply_error(
            ctx, "❌ Discord me refuse cette action : il me manque une permission, ou mon rôle est trop bas.")
    where = f"commande `{COMMAND_PREFIX}{name}` par {ctx.author} (`{ctx.author.id}`)"
    code = await report_bug(where, original)
    await reply_error(ctx, f"⚠️ Une erreur est survenue (code `{code}`). Le propriétaire a été prévenu.")


@bot.event
async def on_error(event, *args, **kwargs):
    exc = sys.exc_info()[1]
    if exc is not None:
        await report_bug(f"événement `{event}`", exc)


async def view_on_error(self, interaction, error, item):
    """Erreur dans un bouton : le membre reçoit une réponse et le détail part dans commands-errors."""
    code = await report_bug(f"bouton de `{type(self).__name__}` par {interaction.user}", error)
    text = f"⚠️ Une erreur est survenue (code `{code}`)."
    try:
        if interaction.response.is_done():
            await interaction.followup.send(text, ephemeral=True)
        else:
            await interaction.response.send_message(text, ephemeral=True)
    except discord.HTTPException:
        pass

discord.ui.View.on_error = view_on_error


async def modal_on_error(self, interaction, error):
    await view_on_error(self, interaction, error, None)

discord.ui.Modal.on_error = modal_on_error


background_restarts = set()

def guard_loop(loop):
    """Une tâche automatique qui plante est signalée puis relancée, au lieu de s'arrêter pour de bon."""
    name = loop.coro.__name__

    async def restart():
        await asyncio.sleep(60)
        if not loop.is_running():
            loop.start()

    async def handler(exc):
        await report_bug(f"tâche automatique `{name}` (relancée dans 1 min)", exc)
        task = asyncio.ensure_future(restart())
        background_restarts.add(task)
        task.add_done_callback(background_restarts.discard)

    loop.error(handler)

# ==========================================
# RÈGLES PERSONNELLES (perms)
# ==========================================
# member_rules = {user_id: {"exempt": [...], "strict": [...], "limits": {réglage: valeur}, "allow": [...], "deny": [...]}}

PROTECTIONS = {
    "everyone": "Peut utiliser @everyone / @here",
    "spam": "Ignoré par l'anti-spam",
    "liens": "Peut poster n'importe quel lien",
    "invitations": "Peut poster des invitations Discord",
    "pings": "Peut pinguer sans limite",
    "suppressions": "Peut supprimer salons et rôles en série",
    "sanctions": "Peut bannir et expulser en série",
    "webhooks": "Peut créer des webhooks en série",
    "bots": "Peut ajouter des bots",
    "purge": "Peut purger des membres",
}
RULE_NAMES = {"spam": "spam", "links": "liens", "invites": "invitations", "mentions": "pings"}
STAFF_COMMANDS = (
    "setcountchannel", "setscore", "lock", "unlock", "restore", "giveaway", "TicketCreatingChannel", "msgdel",
    "ban", "tempban", "pardon", "kick", "mute", "tempmute", "unmute", "warn", "bigwarn", "warnings", "unwarn", "unbigwarn",
)
TARGET_COMMANDS = {"ban", "tempban", "kick", "mute", "tempmute", "warn", "bigwarn"}


class DeniedCommand(commands.CheckFailure):
    """Commande interdite à ce membre avec perms."""


class HierarchyError(commands.CheckFailure):
    """La cible a un rôle égal ou supérieur."""


def rules_of(user_id) -> dict:
    return member_rules.get(str(user_id), {})


def exempt(guild, user_id, name: str) -> bool:
    """Cette protection ignore-t-elle ce membre ?"""
    return is_trusted(guild, user_id) or name in rules_of(user_id).get("exempt", ())


def rule_value(user_id, key: str):
    """Valeur d'un réglage pour ce membre : la sienne s'il en a une, sinon la valeur générale."""
    limits = rules_of(user_id).get("limits", {})
    return limits[key] if key in limits else setting_get(key)


def staff_check(**perms):
    """Comme has_permissions, mais accepte aussi les membres autorisés avec <aav>perms."""
    base = commands.has_permissions(**perms).predicate

    async def predicate(ctx):
        if (ctx.guild and ctx.guild.id == MAIN_SERVER_ID and ctx.command
                and ctx.command.name in rules_of(ctx.author.id).get("allow", ())):
            return True
        return await base(ctx)
    return commands.check(predicate)


def can_act_on(ctx, target) -> bool:
    """On ne sanctionne pas quelqu'un de rang égal ou supérieur en passant par le bot."""
    if ctx.author.id in (OWNER_ID, ctx.guild.owner_id):
        return True
    if target.id in (OWNER_ID, ctx.guild.owner_id, bot.user.id):
        return False
    return ctx.author.top_role > target.top_role


@bot.before_invoke
async def check_target(ctx):
    if ctx.guild and ctx.command and ctx.command.name in TARGET_COMMANDS:
        for value in (*ctx.args, *ctx.kwargs.values()):
            if isinstance(value, discord.Member) and not can_act_on(ctx, value):
                raise HierarchyError()

# ==========================================
# STATUS
# ==========================================

STATUS_CHANNELS = {
    "logs": LOG_CHANNEL_ID, "backup-json": BACKUP_JSON_CHANNEL_ID, "logs achats": PURCHASE_LOG_CHANNEL_ID,
    "top acheteurs": PURCHASE_LEADERBOARD_CHANNEL_ID, "total raised": TOTAL_RAISED_VOICE_CHANNEL_ID,
    "scoreboard donations": DONATION_SCOREBOARD_CHANNEL_ID, "règlement": VERIFY_CHANNEL_ID,
    "vérif Roblox": ROBLOX_VERIFY_CHANNEL_ID, "historique vérif": VERIF_HISTORY_LOG_CHANNEL_ID,
    "arrivées invitations": INVITE_ARRIVAL_CHANNEL_ID, "départs invitations": INVITE_DEPART_CHANNEL_ID,
    "automod": AUTOMOD_LOG_CHANNEL_ID, "cashouts": INVITE_CASHOUT_CHANNEL_ID, "warns": WARN_DISPLAY_CHANNEL_ID, "bans": BAN_LOG_CHANNEL_ID,
    "kicks": KICK_LOG_CHANNEL_ID, "mutes": MUTE_LOG_CHANNEL_ID, "tempbans": TEMPBAN_LOG_CHANNEL_ID,
    "tempmutes": TEMPMUTE_LOG_CHANNEL_ID, "membres": MEMBER_LOG_CHANNEL_ID, "messages": MESSAGES_LOG_CHANNEL_ID,
    "actions admin": ADMIN_ACTIONS_LOG_CHANNEL_ID, "actions manuelles": MANUAL_LOG_CHANNEL_ID,
    "sauvegarde rôles": ROLE_BACKUP_CHANNEL_ID, "raids": RAID_LOG_CHANNEL_ID, "niveaux": LEVEL_UP_CHANNEL_ID,
    "compteur en ligne": ONLINE_COUNTER_CHANNEL_ID, "funds UGC": FUNDS_UGC_CHANNEL_ID,
    "funds Clothing": FUNDS_CLOTHING_CHANNEL_ID,
}
STATUS_ROLES = {
    "Membre": ROLE_VERIFIED_ID, "Non-vérifié": ROLE_UNVERIFIED_ID, "Muted": MUTED_ROLE_ID,
    "Raider": RAIDER_ROLE_ID, "Roblox lié": ROLE_ROBLOX_LINKED_ID,
    **{f"niveau {n}": i for n, i in LEVEL_ROLES.items()},
    **{f"{n} invitations": i for n, i in INVITE_LEVEL_ROLES.items()},
}
STATUS_PERMISSIONS = {
    "manage_roles": "Gérer les rôles", "manage_channels": "Gérer les salons", "manage_messages": "Gérer les messages",
    "ban_members": "Bannir", "kick_members": "Expulser", "manage_guild": "Gérer le serveur",
    "view_audit_log": "Voir les logs du serveur", "manage_webhooks": "Gérer les webhooks",
}
BOT_STARTED_AT = time.time()


def server_problems(guild) -> list:
    """Salons introuvables, rôles absents ou trop hauts, permissions manquantes."""
    problems = []
    perms = guild.me.guild_permissions
    missing = [label for p, label in STATUS_PERMISSIONS.items() if not getattr(perms, p)]
    if missing:
        problems.append("Permissions manquantes : " + ", ".join(missing))
    lost, locked = [], []
    for label, cid in STATUS_CHANNELS.items():
        chan = guild.get_channel(cid)
        if chan is None:
            lost.append(label)
            continue
        p = chan.permissions_for(guild.me)
        if not p.view_channel or (isinstance(chan, discord.TextChannel) and not p.send_messages):
            locked.append(label)
    if lost:
        problems.append("Salons introuvables : " + ", ".join(lost))
    if locked:
        problems.append("Salons sans accès pour le bot : " + ", ".join(locked))
    absent, high = [], []
    for label, rid in STATUS_ROLES.items():
        role = guild.get_role(rid)
        if role is None:
            absent.append(label)
        elif role >= guild.me.top_role:
            high.append(label)
    if absent:
        problems.append("Rôles introuvables : " + ", ".join(absent))
    if high:
        problems.append("Rôles au-dessus de celui du bot (il ne peut pas les donner) : " + ", ".join(high))
    return problems


def ago(stamp) -> str:
    return f"<t:{int(stamp)}:R>" if stamp else "pas encore"


@bot.command()
async def TestError(ctx):
    """Provoque une erreur volontaire pour vérifier les rapports de bugs."""
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    bug_reports.clear()
    raise RuntimeError("erreur de test volontaire (TestError), rien n'est cassé")


@bot.command()
async def status(ctx):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    embed = discord.Embed(title="🩺 État de Botixirya", timestamp=discord.utils.utcnow())
    problems = 0

    embed.add_field(
        name="🤖 Bot",
        value=f"Version : **{BOT_VERSION}**\nDémarré {ago(BOT_STARTED_AT)}\nLatence : {round(bot.latency * 1000)} ms",
        inline=True)

    try:
        start = time.perf_counter()
        await store.db.command("ping")
        ms = round((time.perf_counter() - start) * 1000)
        mongo = f"✅ Connecté ({ms} ms)"
        try:
            stats = await store.db.command("dbStats")
            used = (stats.get("dataSize", 0) + stats.get("indexSize", 0)) / 1048576
            mongo += f"\nUtilisé : {used:.1f} / 512 Mo"
        except Exception:
            pass
        mongo += f"\nEn attente : {len(store.dirty)} collection(s)"
    except Exception as e:
        problems += 1
        mongo = f"❌ Injoignable (`{type(e).__name__}`)"
    embed.add_field(name="🗄️ MongoDB", value=mongo, inline=True)

    last = backup_meta.get("last")
    today = discord.utils.utcnow().strftime("%Y-%m-%d")
    yesterday = (discord.utils.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
    fresh = last in (today, yesterday)
    problems += not fresh
    embed.add_field(name="💾 Dernière copie", value=f"{'✅' if fresh else '❌'} {last or 'aucune'}", inline=True)

    lines = []
    for label in ("UGC", "Clothing"):
        st = purchase_status.get(label, {})
        if st.get("error"):
            problems += 1
            lines.append(f"❌ **{label}** : `{st['error']}` {ago(st.get('error_at'))} (dernier succès : {ago(st.get('ok'))})")
        elif st.get("ok"):
            lines.append(f"✅ **{label}** : lu {ago(st['ok'])}, dernière vente vue : {ago(st.get('sale'))}")
        else:
            lines.append(f"⏳ **{label}** : pas encore lu depuis le démarrage")
    embed.add_field(name="🛒 Ventes Roblox", value="\n".join(lines), inline=False)

    if cookie_status["ok"] is None:
        cookie = "⏳ Pas encore vérifié"
    elif cookie_status["ok"]:
        cookie = f"✅ Valide, vérifié {ago(cookie_status['at'])}"
    else:
        problems += 1
        cookie = f"❌ {cookie_status['detail']} ({ago(cookie_status['at'])})"
    embed.add_field(name="🍪 Cookie Roblox", value=cookie, inline=True)

    secrets = []
    for label, good in (("OAuth Roblox", bool(ROBLOX_CLIENT_SECRET)),
                        ("Donations", bool(DONATION_SECRET) and DONATION_SECRET != "change_moi")):
        problems += not good
        secrets.append(f"{'✅' if good else '❌'} {label}")
    embed.add_field(name="🔑 Réglages Koyeb", value="\n".join(secrets), inline=True)

    stopped = [l.coro.__name__ for l in ALL_LOOPS if not l.is_running()]
    problems += bool(stopped)
    embed.add_field(
        name="⚙️ Tâches automatiques",
        value=f"❌ Arrêtées : {', '.join(stopped)}"[:1000] if stopped else f"✅ {len(ALL_LOOPS)} actives",
        inline=True)

    modes = {"on": "✅ Automod actif", "test": "🧪 Automod en test", "off": "❌ Automod désactivé"}
    raid_text = f"🛡️ **Mode raid actif**, fin {ago(raid_mode['until'])}" if raid_mode_active() else "✅ Pas de raid en cours"
    embed.add_field(
        name="🛡️ Protection",
        value=f"{raid_text}\n{modes[automod_settings['mode']]}\nEn quarantaine : {len(quarantined_users)} · Liste blanche : {len(safe_users)}",
        inline=False)

    guild = bot.get_guild(MAIN_SERVER_ID)
    found = server_problems(guild) if guild else ["Serveur principal introuvable"]
    problems += len(found)
    embed.add_field(
        name="🏠 Serveur",
        value="\n".join(f"⚠️ {p}" for p in found)[:1000] if found else "✅ Salons, rôles et permissions OK",
        inline=False)

    embed.color = discord.Color.green() if not problems else discord.Color.orange()
    embed.description = "✅ Tout va bien." if not problems else f"⚠️ **{problems}** point(s) à vérifier."
    await ctx.send(embed=embed)

# ==========================================
# GESTION DES DONNÉES
# ==========================================

async def save_counting():
    await store.sync("state")

async def send_log(content):
    channel = bot.get_channel(LOG_CHANNEL_ID)
    if channel:
        await channel.send(content)

# ==========================================
# ENREGISTREMENT (MONGODB)
# ==========================================

async def save_bans():
    await store.sync("bans")

async def save_giveaways():
    await store.sync("giveaways")

async def save_invite_data() -> bool:
    # Soldes, cashouts et membres déjà invités : tout ou rien (transaction)
    return await store.sync("invite_balances", "invite_cashouts", "invited_by", "already_invited")

async def save_already_invited():
    await store.sync("already_invited")

# ==========================================
# MUTE — HELPERS
# ==========================================

def is_muted(user_id: int, guild_id: int) -> bool:
    return f"{guild_id}:{user_id}" in mutes_data

def had_verified_before_mute(member: discord.Member) -> bool:
    """Le membre avait-il le rôle Membre avant son mute ? (mutes antérieurs à ce système : compte Roblox lié)"""
    record = mutes_data.get(f"{member.guild.id}:{member.id}")
    if record is not None:
        return record.get("had_verified", False)
    return str(member.id) in roblox_links

async def apply_mute(member: discord.Member, reason: str):
    """Ajoute Muted et retire Membre, en mémorisant si le membre l'avait. Lève une exception en cas d'échec."""
    guild = member.guild
    muted_role = guild.get_role(MUTED_ROLE_ID)
    verified_role = guild.get_role(ROLE_VERIFIED_ID)
    key = f"{guild.id}:{member.id}"
    has_verified = bool(verified_role and verified_role in member.roles)
    created = key not in mutes_data
    if created:
        already = muted_role in member.roles
        mutes_data[key] = {"had_verified": had_verified_before_mute(member) if already else has_verified}
    elif has_verified:
        mutes_data[key]["had_verified"] = True
    try:
        await member.add_roles(muted_role, reason=reason)
    except Exception:
        if created:
            mutes_data.pop(key, None)
        raise
    await store.sync("mutes")
    if has_verified:
        await member.remove_roles(verified_role, reason=reason)

async def lift_mute(member: discord.Member, reason: str):
    """Retire Muted et ne rend Membre que si le membre l'avait avant."""
    automod_muted_at.pop((member.guild.id, member.id), None)
    automod_recent.pop((member.guild.id, member.id), None)
    guild = member.guild
    muted_role = guild.get_role(MUTED_ROLE_ID)
    verified_role = guild.get_role(ROLE_VERIFIED_ID)
    key = f"{guild.id}:{member.id}"
    was_muted = key in mutes_data or (muted_role is not None and muted_role in member.roles)
    give_back = was_muted and had_verified_before_mute(member)
    if str(member.id) in quarantined_users:
        # En quarantaine : Membre sera rendu avec les autres rôles, pas maintenant
        if give_back and ROLE_VERIFIED_ID not in quarantined_users[str(member.id)]:
            quarantined_users[str(member.id)].append(ROLE_VERIFIED_ID)
        mutes_data.pop(key, None)
        tempmute_data.pop(key, None)
        if muted_role and muted_role in member.roles:
            await member.remove_roles(muted_role, reason=reason)
        await store.sync("mutes", "tempmutes", "quarantine")
        return
    # Membre est rendu en premier : si la suite échoue, un nouvel essai reste possible
    if give_back and verified_role and verified_role not in member.roles:
        await member.add_roles(verified_role, reason=reason)
    if muted_role and muted_role in member.roles:
        await member.remove_roles(muted_role, reason=reason)
    mutes_data.pop(key, None)
    tempmute_data.pop(key, None)
    await store.sync("mutes", "tempmutes")

# ==========================================
# SYSTÈME D'INVITATIONS — SUIVI DES INVITATIONS
# ==========================================

async def refresh_invite_cache(guild):
    """À appeler au démarrage (on_ready) : construit l'instantané initial des invitations du serveur."""
    cache_entry = {}
    try:
        invites = await guild.invites()
        for inv in invites:
            cache_entry[inv.code] = {"uses": inv.uses, "inviter_id": inv.inviter.id if inv.inviter else None}
    except discord.Forbidden:
        await send_log(
            f"⚠️ **Invitations** : permission `Gérer le serveur` manquante sur **{guild.name}** — "
            f"le suivi des invitations ne fonctionnera pas sur ce serveur."
        )
    except Exception:
        pass

    try:
        vanity = await guild.vanity_invite()
        if vanity:
            cache_entry["__vanity__"] = {"uses": vanity.uses, "inviter_id": None}
    except Exception:
        pass

    invite_cache[guild.id] = cache_entry

async def find_inviter(guild):
    """
    Détermine l'ID de l'utilisateur qui vient d'inviter un nouveau membre, en comparant
    l'état des invitations juste avant/après son arrivée. Retourne None si indéterminable
    (ex : lien "Découverte" de Discord, invitation supprimée sans qu'on ait pu la relier).
    Limite connue : si deux invitations différentes sont utilisées à la même seconde,
    seule la première trouvée est retenue (cas très rare en pratique).
    """
    gid = guild.id
    old_snapshot = dict(invite_cache.get(gid, {}))
    try:
        new_invites = await guild.invites()
    except Exception:
        new_invites = []
    new_map = {inv.code: inv for inv in new_invites}

    inviter_id = None

    # Cas 1 : une invitation existante a un compteur d'utilisation plus élevé qu'avant
    for code, new_inv in new_map.items():
        old = old_snapshot.get(code)
        if old and new_inv.uses > old.get("uses", 0):
            inviter_id = new_inv.inviter.id if new_inv.inviter else None
            break

    # Cas 2 : une invitation à usage unique a disparu entre les deux instantanés
    if inviter_id is None:
        for code, old in old_snapshot.items():
            if code == "__vanity__":
                continue
            if code not in new_map:
                inviter_id = old.get("inviter_id")
                break

    # Cas 3 : filet de sécurité — suppression de l'invitation détectée par on_invite_delete
    # juste avant qu'on ait pu comparer nous-mêmes (course entre les deux événements)
    if inviter_id is None:
        recent = recently_deleted_invites.get(gid, {})
        now = time.time()
        for code, info in list(recent.items()):
            if now - info["deleted_at"] <= 15:
                inviter_id = info["inviter_id"]
                recent.pop(code, None)
                break

    # Mise à jour de l'instantané pour la prochaine arrivée
    new_cache = {inv.code: {"uses": inv.uses, "inviter_id": inv.inviter.id if inv.inviter else None} for inv in new_invites}
    try:
        vanity = await guild.vanity_invite()
        if vanity:
            new_cache["__vanity__"] = {"uses": vanity.uses, "inviter_id": None}
    except Exception:
        pass
    invite_cache[gid] = new_cache

    return inviter_id

# ==========================================
# SYSTÈME DE WARNS / BIG WARNS
# ==========================================

async def save_warn_data():
    await store.sync("warns")

async def apply_bigwarn_sanction(member: discord.Member, big_warn_level: int, reason: str, moderator: discord.Member):
    """
    Applique la sanction correspondant au palier de big warn atteint (1, 2 ou 3),
    en s'appuyant sur les systèmes de tempmute/tempban déjà existants du bot.
    Retourne un texte descriptif de la sanction appliquée.
    """
    guild = member.guild
    key = f"{guild.id}:{member.id}"

    if big_warn_level == 1:
        seconds = BIGWARN_MUTE_1
        if guild.get_role(MUTED_ROLE_ID):
            try:
                await apply_mute(member, f"[Big Warn 1/3] {reason}")
            except Exception:
                pass
        tempmute_data[key] = {
            "user_id": member.id, "guild_id": guild.id, "end_time": time.time() + seconds,
            "reason": f"Big Warn 1/3 : {reason}", "moderator_id": moderator.id, "username": str(member)
        }
        await save_tempmutes()
        return f"🔇 Mute temporaire de **{human_time(seconds)}** appliqué (Big Warn 1/3)."

    elif big_warn_level == 2:
        seconds = BIGWARN_MUTE_2
        if guild.get_role(MUTED_ROLE_ID):
            try:
                await apply_mute(member, f"[Big Warn 2/3] {reason}")
            except Exception:
                pass
        tempmute_data[key] = {
            "user_id": member.id, "guild_id": guild.id, "end_time": time.time() + seconds,
            "reason": f"Big Warn 2/3 : {reason}", "moderator_id": moderator.id, "username": str(member)
        }
        await save_tempmutes()
        return f"🔇 Mute temporaire de **{human_time(seconds)}** appliqué (Big Warn 2/3)."

    elif big_warn_level >= 3:
        seconds = BIGWARN_BAN
        try:
            await member.ban(reason=f"[Big Warn 3/3] {reason}")
        except Exception as e:
            return f"⚠️ Big Warn 3/3 atteint mais le ban a échoué : {e}"

        tempban_data[key] = {
            "user_id": member.id, "guild_id": guild.id, "end_time": time.time() + seconds,
            "reason": f"Big Warn 3/3 : {reason}", "moderator_id": moderator.id, "username": str(member)
        }
        await save_tempbans()

        # Reset complet du cycle pour cet utilisateur — le cycle repart de zéro une fois qu'il revient
        entry = warn_data.get(key)
        if entry:
            entry["warns"] = 0
            entry["big_warns"] = 0
            await save_warn_data()

        await track_action(guild, moderator.id, "sanctions")
        return f"🔨 **Ban temporaire de {human_time(seconds)}** appliqué (Big Warn 3/3). Le cycle de warns a été réinitialisé."

    return None

@tasks.loop(hours=1)
async def check_warn_expiry():
    """Fait expirer les warns simples (30j sans avoir atteint 3) et les big warns (90j sans nouveau big warn)."""
    now = time.time()
    changed = False
    for key, entry in list(warn_data.items()):
        if entry.get("warns", 0) > 0 and now - entry.get("last_warn_at", 0) > WARN_SIMPLE_EXPIRY_DAYS * 86400:
            entry["warns"] = 0
            changed = True
        if 0 < entry.get("big_warns", 0) < 3 and now - entry.get("last_bigwarn_at", 0) > BIGWARN_EXPIRY_DAYS * 86400:
            entry["big_warns"] = 0
            changed = True
    if changed:
        await save_warn_data()

# ==========================================
# SYSTÈME DE SUIVI DES ACHATS ROBLOX — ENREGISTREMENT
# ==========================================

async def save_purchase_data():
    # Détails, totaux acheteurs, déduplication et Total Raised : tout ou rien (transaction)
    await store.sync("purchases", "purchase_counts", "purchase_items", "state")

# ==========================================
# SYSTÈME DE SUIVI DES ACHATS ROBLOX — LOGIQUE
# ==========================================

def format_robux_compact(amount) -> str:
    """1000 -> '1.0K' (1 décimale) · 1 000 000 -> '1.00M' (2 décimales)."""
    amount = float(amount)
    if amount >= 1_000_000:
        return f"{amount / 1_000_000:.2f}M"
    elif amount >= 1_000:
        return f"{amount / 1_000:.1f}K"
    else:
        return f"{amount:.0f}"

async def fetch_roblox_avatar_url(roblox_id: str):
    """Récupère l'URL de la photo de profil (avatar-headshot) d'un utilisateur Roblox — API publique, sans auth."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://thumbnails.roblox.com/v1/users/avatar-headshot",
                params={"userIds": roblox_id, "size": "150x150", "format": "Png", "isCircular": "false"},
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                results = data.get("data", [])
                if results:
                    return results[0].get("imageUrl")
    except Exception:
        pass
    return None

def purchase_key(tx: dict) -> str:
    """Identifiant unique d'une vente : id s'il est réel, sinon idHash, sinon une empreinte de la vente."""
    if tx.get("id"):
        return str(tx["id"])
    if tx.get("idHash"):
        return str(tx["idHash"])
    raw = json.dumps([tx.get("created"), tx.get("agent"), tx.get("details"), tx.get("currency")], sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

async def log_purchase(tx: dict, group_label: str):
    """Journalise un achat détecté : embed visuel + mise à jour des agrégats acheteur/total."""
    global total_raised

    agent = tx.get("agent", {}) or {}
    details = tx.get("details", {}) or {}
    currency = tx.get("currency", {}) or {}

    tx_id = purchase_key(tx)
    buyer_id = str(agent.get("id", "?"))
    buyer_name = agent.get("name", "Inconnu")
    item_id = details.get("id")
    item_name = details.get("name", "Objet inconnu")
    item_type = details.get("type", "Asset")
    amount = currency.get("amount", 0)
    created_at = tx.get("created", discord.utils.utcnow().isoformat())

    purchase_data[tx_id] = compact_purchase(buyer_id, item_id, amount, group_label, created_at)
    if item_id is not None:
        purchase_items[str(item_id)] = {"n": item_name, "t": item_type}

    entry = purchase_counts.get(buyer_id, {"username": buyer_name, "purchase_count": 0, "total_spent": 0})
    entry["username"] = buyer_name
    entry["purchase_count"] = entry.get("purchase_count", 0) + 1
    entry["total_spent"] = entry.get("total_spent", 0) + amount
    purchase_counts[buyer_id] = entry
    store.touch("purchase_counts", buyer_id)

    total_raised += amount
    purchase_status.setdefault(group_label, {})["sale"] = time.time()

    chan = bot.get_channel(PURCHASE_LOG_CHANNEL_ID)
    if chan:
        avatar_url = await fetch_roblox_avatar_url(buyer_id)
        item_url = f"https://www.roblox.com/catalog/{item_id}" if item_id else None
        item_display = f"[{item_name}]({item_url})" if item_url else item_name

        embed = discord.Embed(title="🛒 Nouvel achat", color=discord.Color.green(), timestamp=discord.utils.utcnow())
        if avatar_url:
            embed.set_thumbnail(url=avatar_url)
        embed.add_field(name="Acheteur", value=f"**{buyer_name}**", inline=True)
        embed.add_field(name="ID Roblox", value=f"`{buyer_id}`", inline=True)
        embed.add_field(name="Groupe", value=group_label, inline=True)
        embed.add_field(name="Objet", value=item_display, inline=True)
        embed.add_field(name="Montant", value=f"**{amount}** Robux", inline=True)
        embed.add_field(
            name="Profil",
            value=f"[Voir sur Roblox](https://www.roblox.com/users/{buyer_id}/profile)",
            inline=True
        )
        try:
            await chan.send(embed=embed)
        except Exception:
            pass    # l'achat est compté même si son message n'a pas pu être envoyé

def build_purchase_leaderboard_embeds(guild):
    reverse_links = {}
    for discord_id, info in roblox_links.items():
        rid = info.get("roblox_id")
        if rid:
            reverse_links[str(rid)] = discord_id

    all_sorted = sorted(purchase_counts.items(), key=lambda x: x[1].get("total_spent", 0), reverse=True)
    medals = ["🥇", "🥈", "🥉"]

    linked_entries = [(rid, data) for rid, data in all_sorted if rid in reverse_links]
    embed_discord = discord.Embed(title="🏆 Top acheteurs — Membres Discord liés", color=discord.Color.gold())
    if linked_entries:
        lines = []
        for i, (rid, data) in enumerate(linked_entries[:15]):
            discord_id = reverse_links[rid]
            member = guild.get_member(int(discord_id))
            mention = member.mention if member else f"<@{discord_id}>"
            medal = medals[i] if i < 3 else f"`#{i + 1}`"
            lines.append(
                f"{medal} {mention} — **{format_robux_compact(data.get('total_spent', 0))}** Robux "
                f"({data.get('purchase_count', 0)} achat(s))"
            )
        embed_discord.description = "\n".join(lines)
    else:
        embed_discord.description = "*Aucun achat enregistré pour le moment.*"

    embed_all = discord.Embed(title="🏆 Top acheteurs — Tous (pseudo Roblox)", color=discord.Color.blurple())
    if all_sorted:
        lines = []
        for i, (rid, data) in enumerate(all_sorted[:15]):
            medal = medals[i] if i < 3 else f"`#{i + 1}`"
            lines.append(
                f"{medal} **{data.get('username', rid)}** — **{format_robux_compact(data.get('total_spent', 0))}** Robux "
                f"({data.get('purchase_count', 0)} achat(s))"
            )
        embed_all.description = "\n".join(lines)
    else:
        embed_all.description = "*Aucun achat enregistré pour le moment.*"

    return embed_discord, embed_all

async def refresh_purchase_leaderboards():
    chan = bot.get_channel(PURCHASE_LEADERBOARD_CHANNEL_ID)
    if not chan:
        return
    guild = chan.guild
    embed_discord, embed_all = build_purchase_leaderboard_embeds(guild)

    for key, embed in (("discord", embed_discord), ("all", embed_all)):
        msg_id = purchase_leaderboard_message_ids.get(key)
        msg = None
        if msg_id:
            try:
                msg = await chan.fetch_message(msg_id)
                await msg.edit(embed=embed)
            except:
                msg = None
        if not msg:
            msg = await chan.send(embed=embed)
            purchase_leaderboard_message_ids[key] = msg.id

    await save_purchase_data()

def parse_robux(text: str):
    """'1250000', '1 250 000', '12.5K' ou '1,25M' -> entier. None si invalide."""
    text = re.sub(r"[\s_]", "", text).upper()
    m = re.fullmatch(r"(\d+)(?:[.,](\d+))?([KM])?", text)
    if not m or (m.group(2) and not m.group(3)):
        return None     # 1.250 ou 1,250 sans K/M est ambigu : refusé
    factor = {"K": 1_000, "M": 1_000_000}.get(m.group(3), 1)
    value = int(m.group(1)) * factor
    if m.group(2):
        value += int(m.group(2)) * factor // 10 ** len(m.group(2))
    return value if value <= 10 ** 15 else None

PURCHASE_GROUP_PAUSE = 20       # secondes entre la lecture des deux groupes (limite de requêtes Roblox)
PURCHASE_RETRY_MAX = 2          # nouveaux essais après un HTTP 429, dans le même passage
PURCHASE_429_BEFORE_ALERT = 6   # passages consécutifs en 429 avant d'alerter (environ 30 min)
purchase_alerts = {}            # {groupe: dernière erreur signalée}
purchase_429_count = {}         # {groupe: nombre de passages consécutifs en 429}

async def alert_purchase_error(group_label: str, detail: str):
    purchase_status.setdefault(group_label, {}).update(error=detail, error_at=time.time())
    if detail == "HTTP 429":
        # Limitation temporaire de Roblox : les ventes sont rattrapées au passage suivant
        purchase_429_count[group_label] = purchase_429_count.get(group_label, 0) + 1
        if purchase_429_count[group_label] < PURCHASE_429_BEFORE_ALERT:
            return
    else:
        purchase_429_count.pop(group_label, None)
    if purchase_alerts.get(group_label) != detail:
        purchase_alerts[group_label] = detail
        await send_log(f"⚠️ <@{OWNER_ID}> **Achats {group_label}** : lecture des ventes impossible (`{detail}`). "
                       f"Le Total Raised n'augmente pas tant que ce n'est pas réglé.")

def retry_after_seconds(resp) -> float:
    try:
        wait = float(resp.headers.get("Retry-After", ""))
    except ValueError:
        wait = 30
    return min(max(wait, 5), 60)

async def check_group_purchases_for(group_id: int, group_label: str, session: aiohttp.ClientSession, headers: dict):
    """Récupère les ventes récentes d'un groupe Roblox et journalise celles qui n'ont pas déjà été traitées."""
    payload = None
    try:
        for attempt in range(PURCHASE_RETRY_MAX + 1):
            async with session.get(
                f"https://economy.roblox.com/v2/groups/{group_id}/transactions",
                params={"transactionType": "Sale", "limit": "100", "sortOrder": "Desc"},
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                status = resp.status
                if status == 200:
                    payload = await resp.json()
                    break
                wait = retry_after_seconds(resp)
            if status != 429 or attempt == PURCHASE_RETRY_MAX:
                await alert_purchase_error(group_label, f"HTTP {status}")
                return False
            await asyncio.sleep(wait)
    except Exception as e:
        await alert_purchase_error(group_label, type(e).__name__)
        return False
    purchase_alerts.pop(group_label, None)
    purchase_429_count.pop(group_label, None)
    purchase_status.setdefault(group_label, {}).update(ok=time.time(), error=None)

    transactions = payload.get("data", [])
    if not transactions:
        return False

    ids_for_group = purchase_processed_ids.setdefault(group_label, [])
    is_first_run = len(ids_for_group) == 0

    new_ones = [tx for tx in transactions if purchase_key(tx) not in ids_for_group]
    if not new_ones:
        return False

    # Premier démarrage pour CE groupe : on enregistre juste le point de départ, rien à journaliser rétroactivement
    if is_first_run:
        for tx in transactions:
            ids_for_group.append(purchase_key(tx))
        del ids_for_group[:-PURCHASE_PROCESSED_IDS_CAP]
        return True

    # Les plus anciennes d'abord pour un ordre chronologique correct dans les logs
    for tx in reversed(new_ones):
        ids_for_group.append(purchase_key(tx))     # avant le log : jamais compté deux fois
        await log_purchase(tx, group_label)

    del ids_for_group[:-PURCHASE_PROCESSED_IDS_CAP]
    return True

@tasks.loop(minutes=5)
async def check_group_purchases():
    cookie = os.getenv("ROBLOX_COOKIE", "")
    if not cookie:
        return  # déjà signalé par update_roblox_funds, pas la peine de dupliquer l'alerte

    headers = {
        "Cookie": f".ROBLOSECURITY={cookie}",
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Referer": "https://www.roblox.com"
    }

    async with aiohttp.ClientSession() as session:
        csrf_token = None
        try:
            async with session.post(
                "https://auth.roblox.com/v2/logout",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                csrf_token = resp.headers.get("x-csrf-token")
        except:
            pass
        if csrf_token:
            headers["X-CSRF-TOKEN"] = csrf_token

        changed_ugc = await check_group_purchases_for(ROBLOX_GROUP_UGC, "UGC", session, headers)
        await asyncio.sleep(PURCHASE_GROUP_PAUSE)
        changed_clothing = await check_group_purchases_for(ROBLOX_GROUP_CLOTHING, "Clothing", session, headers)

    if changed_ugc or changed_clothing:
        await save_purchase_data()
        await refresh_purchase_leaderboards()

@tasks.loop(minutes=10)
async def update_total_raised_counter():
    chan = bot.get_channel(TOTAL_RAISED_VOICE_CHANNEL_ID)
    if not chan:
        return
    new_name = f"💵 Total Raised : {format_robux_compact(total_raised)}"
    if chan.name != new_name:
        try:
            await chan.edit(name=new_name, reason="Botixirya : mise à jour du total raised")
        except Exception as e:
            await send_log(f"⚠️ **Total Raised** : impossible de renommer le salon — `{e}`")

# ==========================================
# TEMPBAN / TEMPMUTE / TICKETS / TABLEAU — ENREGISTREMENT
# ==========================================

async def save_tempbans():
    await store.sync("tempbans")

async def save_tempmutes():
    await store.sync("tempmutes")

async def save_ticket_configs():
    await store.sync("tickets")

async def save_table():
    await store.sync("table", "state")

def render_table(guild) -> str:
    if not table_data:
        return "```\nAucune entrée dans le tableau.\n```"

    rows = []
    for uid, entry in table_data.items():
        member = guild.get_member(int(uid))
        name = member.display_name if member else f"ID:{uid}"
        rows.append([
            name,
            entry.get("profession", "—"),
            str(entry.get("value", 0)),
            str(entry.get("total_value", 0)),
            entry.get("last_modified", "—")
        ])

    headers = ["Utilisateur", "Profession", "Valeur", "Total", "Dernière màj"]
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(cell))

    def make_row(cells):
        return "│ " + " │ ".join(c.ljust(col_widths[i]) for i, c in enumerate(cells)) + " │"

    def make_sep(left, mid, right, fill="─"):
        return left + (fill * (col_widths[0] + 2)) + "".join(
            mid + (fill * (w + 2)) for w in col_widths[1:]
        ) + right

    lines = []
    lines.append(make_sep("┌", "┬", "┐"))
    lines.append(make_row(headers))
    lines.append(make_sep("├", "┼", "┤"))
    for row in rows:
        lines.append(make_row(row))
    lines.append(make_sep("└", "┴", "┘"))

    return "```\n" + "\n".join(lines) + "\n```"

# ==========================================
# SYSTÈME D'XP / NIVEAUX
# ==========================================

def save_xp():
    """L'XP est regroupée et enregistrée toutes les XP_FLUSH_SECONDS secondes."""
    store.mark("xp")

def get_level(xp: int) -> int:
    return int(math.sqrt(xp / 100))

def xp_for_level(level: int) -> int:
    return level * level * 100

def xp_progress(xp: int):
    level = get_level(xp)
    current_floor = xp_for_level(level)
    next_floor = xp_for_level(level + 1)
    return level, xp - current_floor, next_floor - current_floor

async def check_level_up(guild, member, old_level: int, new_level: int):
    if new_level <= old_level:
        return

    # Donne tous les rôles dus, y compris ceux manqués à cause de l'ancien bug de daily
    awarded = []
    for lvl_threshold, role_id in sorted(LEVEL_ROLES.items()):
        if lvl_threshold <= new_level:
            role = guild.get_role(role_id)
            if role and role not in member.roles:
                try:
                    await member.add_roles(role, reason=f"Niveau {lvl_threshold} atteint")
                    awarded.append((lvl_threshold, role))
                except Exception:
                    pass

    if awarded:
        chan = bot.get_channel(LEVEL_UP_CHANNEL_ID)
        if chan:
            lvl_threshold, role = awarded[-1]
            await chan.send(
                f"🎉 {member.mention} a atteint le **niveau {lvl_threshold}** "
                f"et obtient le rôle {role.mention} !"
            )

async def check_invite_role_up(guild, inviter_id: int, old_count: int, new_count: int):
    if new_count <= old_count or in_quarantine(inviter_id):
        return

    member = guild.get_member(inviter_id)
    if not member:
        try:
            member = await guild.fetch_member(inviter_id)
        except:
            return

    # Donne tous les rôles dus, y compris les paliers déjà dépassés avant cette correction
    awarded = []
    for threshold, role_id in sorted(INVITE_LEVEL_ROLES.items()):
        if threshold <= new_count:
            role = guild.get_role(role_id)
            if role and role not in member.roles:
                try:
                    await member.add_roles(role, reason=f"{threshold} invitations atteintes")
                    awarded.append((threshold, role))
                except Exception:
                    pass

    if awarded:
        chan = bot.get_channel(INVITE_ARRIVAL_CHANNEL_ID)
        if chan:
            threshold, role = awarded[-1]
            await chan.send(
                f"🏆 {member.mention} a atteint **{threshold} invitations** et obtient le rôle {role.mention} !"
            )

async def refresh_table_message(guild):
    global table_message_id
    if not table_channel_id:
        return
    chan = bot.get_channel(table_channel_id)
    if not chan:
        return

    embed = discord.Embed(
        title="💰 Tableau de rémunération",
        description=render_table(guild),
        color=discord.Color.gold()
    )
    embed.set_footer(text=f"Mis à jour le {discord.utils.utcnow().strftime('%d/%m/%Y à %H:%M')} UTC")

    if table_message_id:
        try:
            msg = await chan.fetch_message(table_message_id)
            await msg.edit(embed=embed)
            return
        except:
            pass

    msg = await chan.send(embed=embed)
    table_message_id = msg.id
    await save_table()

# ==========================================
# SYSTÈME DE DONATIONS ROBLOX
# ==========================================

async def save_donations():
    await store.sync("donations")

def build_scoreboard_embed():
    sorted_donors = sorted(
        donations_data.items(),
        key=lambda x: x[1].get("total", 0),
        reverse=True
    )

    p1 = sorted_donors[0] if len(sorted_donors) > 0 else None
    p2 = sorted_donors[1] if len(sorted_donors) > 1 else None
    p3 = sorted_donors[2] if len(sorted_donors) > 2 else None

    def fmt_podium(entry):
        if not entry:
            return "*Personne*\n—"
        total = f"{entry.get('total', 0):,}".replace(",", " ")
        return f"**{entry.get('username', '???')}**\n💰 {total} Robux"

    embed = discord.Embed(color=discord.Color.gold())
    embed.description = (
        "```\n"
        "╔══════════════════════════════════════╗\n"
        "║     🏆  TOPBOARD DES DONATIONS  🏆    ║\n"
        "║           Aavixyria Donations          ║\n"
        "╚══════════════════════════════════════╝\n"
        "```"
    )

    embed.add_field(name="🥈 2ème Place", value=fmt_podium(p2[1] if p2 else None), inline=True)
    embed.add_field(name="🥇 1ère Place", value=fmt_podium(p1[1] if p1 else None), inline=True)
    embed.add_field(name="🥉 3ème Place", value=fmt_podium(p3[1] if p3 else None), inline=True)
    embed.add_field(name="\u200b", value="━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", inline=False)

    if len(sorted_donors) > 3:
        lines = []
        for i, (uid, entry) in enumerate(sorted_donors[3:15], start=4):
            total = f"{entry.get('total', 0):,}".replace(",", " ")
            lines.append(f"> `#{i}` ┊ **{entry.get('username', uid)}** — 💰 {total} Robux")
        embed.add_field(name="🎖️ Autres donateurs", value="\n".join(lines), inline=False)
    else:
        embed.add_field(name="🎖️ Autres donateurs", value="> *Aucun autre donateur pour le moment.*", inline=False)

    embed.add_field(name="\u200b", value="━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", inline=False)
    embed.set_footer(text="💝  Merci énormément pour vos donations  💝")
    return embed


async def refresh_scoreboard():
    global scoreboard_message_id
    chan = bot.get_channel(DONATION_SCOREBOARD_CHANNEL_ID)
    if not chan:
        return

    embed = build_scoreboard_embed()

    if scoreboard_message_id:
        try:
            msg = await chan.fetch_message(scoreboard_message_id)
            await msg.edit(embed=embed)
            return
        except discord.NotFound:
            pass
        except discord.HTTPException:
            return  # erreur passagère : ne pas reposter un second scoreboard

    msg = await chan.send(embed=embed)
    scoreboard_message_id = msg.id
    await store.sync("state")

# ==========================================
# ANTI-RAID
# ==========================================

RAID_RULES = {
    # limit actions en window secondes par la même personne => quarantaine
    "suppressions": {"limit": RAID_THRESHOLD, "window": RAID_WINDOW, "label": "suppressions de salons ou de rôles"},
    "sanctions":    {"limit": 5, "window": 180, "label": "bans ou kicks en masse"},
    "webhooks":     {"limit": 3, "window": 600, "label": "créations de webhooks"},
    "bots":         {"limit": 2, "window": 600, "label": "ajouts de bots non autorisés"},
}
PRUNE_LIMIT = 5                 # membres expulsés d'un coup (purge Discord) => quarantaine
JOIN_RAID_LIMIT = 10            # arrivées...
JOIN_RAID_WINDOW = 60           # ...en autant de secondes => alerte
JOIN_RAID_AUTO = False          # True : active aussi le mode raid tout seul. False : alerte seulement
JOIN_ALERT_DELAY = 600          # au plus une alerte toutes les 10 minutes
RAID_MODE_MINUTES = 15          # durée du mode raid automatique
RAID_MIN_ACCOUNT_DAYS = 7       # pendant le mode raid, les comptes plus jeunes sont expulsés
DANGEROUS_PERMISSIONS = ("administrator", "manage_guild", "manage_roles", "manage_channels",
                         "manage_webhooks", "ban_members", "kick_members")

action_tracker = {}             # {(guild_id, user_id, règle): [timestamps]}
recent_webhooks = {}            # {(guild_id, user_id): [webhook_id]}
webhook_everyone = {}           # {webhook_id: [timestamps]}
quarantine_in_progress = set()
join_alert = {"at": 0}
join_tracker = []               # [(timestamp, user_id, âge du compte en jours)]


def is_trusted(guild, user_id) -> bool:
    """Le bot, le propriétaire et la liste blanche ne sont jamais sanctionnés automatiquement."""
    return user_id in (bot.user.id, OWNER_ID, guild.owner_id) or user_id in safe_users


def in_quarantine(user_id) -> bool:
    return str(user_id) in quarantined_users


async def raid_alert(text: str, ping: bool = False):
    chan = bot.get_channel(RAID_LOG_CHANNEL_ID) or bot.get_channel(LOG_CHANNEL_ID)
    if chan:
        try:
            await chan.send((f"<@{OWNER_ID}> " if ping else "") + text[:1900])
        except discord.HTTPException:
            pass


def quarantine_roles(guild, member) -> list:
    """Rôles autorisés en quarantaine : Raider, et ceux gérés par Discord (impossibles à retirer)."""
    raider_role = guild.get_role(RAIDER_ROLE_ID)
    roles = [r for r in member.roles if r.managed]
    return roles + ([raider_role] if raider_role else [])


async def block_channels(guild, member, reason: str):
    for channel in guild.channels:
        try:
            await channel.set_permissions(
                member, send_messages=False, read_messages=False,
                manage_channels=False, manage_roles=False, reason=reason)
        except Exception:
            pass


async def quarantine_user(guild, member, reason: str = "anti-raid automatique", manual: bool = False) -> bool:
    """Retire tous les rôles (sauvegardés), donne Raider et coupe l'accès aux salons. True si c'est fait."""
    if is_trusted(guild, member.id) or str(member.id) in quarantine_in_progress:
        return False
    uid = str(member.id)
    quarantine_in_progress.add(uid)
    try:
        # Les rôles sauvegardés ne sont jamais écrasés par ceux d'une personne déjà en quarantaine
        already = uid in quarantined_users
        if not already:
            quarantined_users[uid] = [
                r.id for r in member.roles
                if r != guild.default_role and not r.managed and r.id != RAIDER_ROLE_ID
            ]
        saved = quarantined_users[uid]
        failure = None
        try:
            await member.edit(roles=quarantine_roles(guild, member), reason=f"Quarantaine : {reason}"[:500])
        except Exception as e:
            failure = e
        await store.sync("quarantine")

        # Le rôle d'un bot ne peut pas lui être retiré : s'il reste dangereux, on l'expulse
        kicked = False
        if member.bot and any(getattr(r.permissions, p) for r in member.roles if r.managed or failure
                              for p in DANGEROUS_PERMISSIONS):
            try:
                await guild.kick(member, reason=f"Quarantaine d'un bot : {reason}"[:500])
                kicked, failure = True, None
            except Exception as e:
                failure = e

        role_backup_chan = bot.get_channel(ROLE_BACKUP_CHANNEL_ID)
        if role_backup_chan and not already:
            embed = discord.Embed(
                title="💾 Sauvegarde de rôles",
                color=discord.Color.red() if manual else discord.Color.orange(),
                description=(
                    f"**Utilisateur** : {member.mention} (`{member.id}`)\n"
                    f"**Rôles sauvegardés** : {len(saved)}\n"
                    f"**Raison** : {reason}\n"
                    f"*La personne doit être sur le serveur pour récupérer ses rôles.*"
                )
            )
            await role_backup_chan.send(
                content=f"ROLE_BACKUP|{guild.id}|{member.id}|{','.join(map(str, saved[:60])) or 'aucun'}",
                embed=embed,
                view=RestoreRolesView(guild.id, member.id)
            )

        tag = "🤖 **BOT**" if member.bot else "👤 **Utilisateur**"
        if failure:
            await raid_alert(
                f"🆘 **QUARANTAINE INCOMPLÈTE** : {member.mention} (`{member.id}`) — {reason}\n"
                f"Je n'ai pas pu retirer ses rôles : le mien est trop bas, ou il me manque une permission. "
                f"**Retire-les à la main tout de suite.**", ping=True)
        else:
            await raid_alert(
                f"{'🔒 **Quarantaine manuelle**' if manual else '🚨 **TENTATIVE DE RAID DÉTECTÉE**'}\n"
                f"{tag} : {member.mention} (`{member.id}`)\n"
                f"Raison : {reason}\n"
                + ("Bot expulsé du serveur." if kicked else
                   f"Rôles retirés : {len(saved)} — accès aux salons révoqué.\n"
                   f"Bouton de restauration dans <#{ROLE_BACKUP_CHANNEL_ID}>."), ping=not manual)
        if not kicked:
            await block_channels(guild, member, f"Quarantaine : {reason}"[:500])
        return failure is None
    finally:
        quarantine_in_progress.discard(uid)


async def quarantine_by_id(guild, user_id: int, reason: str):
    """Met en quarantaine même si la personne a déjà quitté le serveur (appliquée à son retour)."""
    if is_trusted(guild, user_id):
        return
    member = guild.get_member(user_id)
    if not member:
        try:
            member = await guild.fetch_member(user_id)
        except discord.NotFound:
            if not in_quarantine(user_id):
                quarantined_users[str(user_id)] = []
                await store.sync("quarantine")
                await raid_alert(f"🚨 **RAID** : <@{user_id}> (`{user_id}`) — {reason}\n"
                                 f"Déjà parti(e) du serveur : quarantaine appliquée s'il/elle revient.", ping=True)
            return
        except discord.HTTPException:
            return
    await quarantine_user(guild, member, reason)


async def track_action(guild, user_id: int, kind: str) -> bool:
    """Compte une action sensible. True si elle déclenche la quarantaine de son auteur."""
    if exempt(guild, user_id, kind):
        return False
    now = time.time()
    limit, window = rule_value(user_id, f"{kind}.limite"), rule_value(user_id, f"{kind}.temps")
    key = (guild.id, user_id, kind)
    recent = [t for t in action_tracker.get(key, []) if now - t < window] + [now]
    action_tracker[key] = recent
    if len(recent) < limit:
        return False
    action_tracker.pop(key, None)
    await quarantine_by_id(guild, user_id, f"{RAID_RULES[kind]['label']} ({limit} en moins de {human_time(window)})")
    return True


async def enforce_quarantine(before, after):
    """Quelqu'un (ou un autre bot) a changé les rôles d'une personne en quarantaine : on les retire."""
    guild = after.guild
    allowed = {r.id for r in quarantine_roles(guild, after)} | {guild.default_role.id}
    extra = [r for r in after.roles if r.id not in allowed]
    raider_role = guild.get_role(RAIDER_ROLE_ID)
    if not extra and (raider_role is None or raider_role in after.roles):
        return
    await asyncio.sleep(1)
    author_id = None
    try:
        async for entry in guild.audit_logs(limit=5, action=discord.AuditLogAction.member_role_update):
            if entry.target and entry.target.id == after.id and time.time() - entry.created_at.timestamp() < 15:
                author_id = entry.user_id
                break
    except Exception:
        pass
    if author_id in (OWNER_ID, bot.user.id) or not in_quarantine(after.id):
        return
    try:
        await after.edit(roles=quarantine_roles(guild, after), reason="Quarantaine maintenue")
        who = f"<@{author_id}>" if author_id else "quelqu'un"
        await raid_alert(f"🔒 **Quarantaine maintenue** : {who} a modifié les rôles de {after.mention} (`{after.id}`). "
                         f"Rôles retirés : {', '.join(r.name for r in extra) or 'aucun'}. "
                         f"Pour le/la libérer : `{COMMAND_PREFIX}safe` ou le bouton dans <#{ROLE_BACKUP_CHANNEL_ID}>.")
    except Exception as e:
        await raid_alert(f"🆘 **Quarantaine** : impossible de remettre {after.mention} en quarantaine (`{type(e).__name__}`).", ping=True)


async def release_quarantine(guild, user_id: int, reason: str, fallback_roles=()):
    """
    Rend ses rôles à une personne en quarantaine. Elle DOIT être sur le serveur : sinon rien ne change
    et ses rôles restent sauvegardés. Retourne (réussi, message).
    """
    try:
        member = await guild.fetch_member(user_id)      # vérification réelle, pas le cache
    except discord.NotFound:
        return False, ("❌ Cette personne n'est pas sur le serveur : impossible de lui rendre ses rôles.\n"
                       "Ils restent sauvegardés, réessaie quand elle sera revenue.")
    except discord.HTTPException:
        return False, "⚠️ Discord ne répond pas, réessaie dans un instant."

    uid = str(user_id)
    recorded = uid in quarantined_users
    if not recorded and not any(r.id == RAIDER_ROLE_ID for r in member.roles):
        return False, "ℹ️ Cette personne n'est pas en quarantaine."
    saved = list(quarantined_users[uid]) if recorded else list(fallback_roles)

    # Le mute est géré à part : terminé pendant la quarantaine => Membre ; encore actif => Muted
    ids = [i for i in saved if i not in (MUTED_ROLE_ID, RAIDER_ROLE_ID)]
    mute = mutes_data.get(f"{guild.id}:{user_id}")
    if mute is not None:
        if ROLE_VERIFIED_ID in ids:
            ids.remove(ROLE_VERIFIED_ID)
            mute["had_verified"] = True
        ids.append(MUTED_ROLE_ID)
    if not set(ids) & {ROLE_VERIFIED_ID, ROLE_ROBLOX_LINKED_ID, ROLE_UNVERIFIED_ID, MUTED_ROLE_ID} and not member.bot:
        ids.append(ROLE_UNVERIFIED_ID)      # doit pouvoir passer la vérification

    give, refused = [], []
    for rid in dict.fromkeys(ids):
        role = guild.get_role(rid)
        if role is None or role.managed or role == guild.default_role:
            continue
        (give if role < guild.me.top_role else refused).append(role)

    quarantined_users.pop(uid, None)        # avant l'ajout des rôles, sinon ils seraient retirés aussitôt
    try:
        await member.edit(roles=[r for r in member.roles if r.managed] + give, reason=reason[:500])
    except Exception as e:
        if recorded:
            quarantined_users[uid] = saved
        return False, f"❌ Impossible de rendre les rôles (`{type(e).__name__}`) : vérifie que mon rôle est assez haut."
    await store.sync("quarantine", "mutes")

    for channel in guild.channels:
        try:
            overwrite = channel.overwrites_for(member)
            if overwrite.send_messages is False or overwrite.read_messages is False:
                await channel.set_permissions(member, overwrite=None)
        except Exception:
            pass

    await reapply_channel_rules(guild, member)
    text = f"✅ {member.mention} est sorti(e) de quarantaine ({len(give)} rôle(s) rendu(s))."
    if refused:
        text += f"\n⚠️ Rôles au-dessus du mien, à rendre à la main : {', '.join(r.name for r in refused)}."
    await raid_alert(f"🔓 {text}\nPar : {reason}")
    return True, text

# ==========================================
# ANTI-RAID — LOGS DU SERVEUR EN DIRECT
# ==========================================

async def handle_webhook_created(guild, actor_id: int, webhook_id: int):
    if exempt(guild, actor_id, "webhooks"):
        return
    key = (guild.id, actor_id)
    recent_webhooks[key] = (recent_webhooks.get(key, []) + [webhook_id])[-20:]
    actor = guild.get_member(actor_id)
    await raid_alert(f"🪝 **Webhook créé** par <@{actor_id}> (`{actor_id}`). Vérifie que c'est normal.")
    if actor and actor.bot:
        return      # beaucoup de bots créent des webhooks normalement : alerte seulement
    if await track_action(guild, actor_id, "webhooks"):
        removed = 0
        try:
            for hook in await guild.webhooks():
                if hook.id in recent_webhooks.get(key, []):
                    await hook.delete(reason="Anti-raid : webhooks en masse")
                    removed += 1
        except Exception:
            pass
        recent_webhooks.pop(key, None)
        await raid_alert(f"🪝 {removed} webhook(s) créé(s) par <@{actor_id}> supprimé(s).")


async def handle_bot_added(guild, actor_id: int, bot_id: int):
    if exempt(guild, actor_id, "bots") or bot_id in safe_users:
        return
    kicked = False
    for wait in (0, 2, 5):      # le bot peut mettre un instant à apparaître
        await asyncio.sleep(wait)
        try:
            await guild.kick(discord.Object(bot_id), reason="Anti-raid : bot ajouté sans autorisation du propriétaire")
            kicked = True
            break
        except discord.HTTPException:
            continue
    await raid_alert(
        f"🤖 **Bot ajouté sans autorisation** : <@{bot_id}> (`{bot_id}`) par <@{actor_id}> (`{actor_id}`).\n"
        + ("Il a été expulsé. Pour l'accepter, ajoute-le toi-même." if kicked else
           "🆘 Je n'ai pas pu l'expulser : **fais-le à la main.**"), ping=True)
    await track_action(guild, actor_id, "bots")


@bot.event
async def on_audit_log_entry_create(entry):
    guild, actor_id, action = entry.guild, entry.user_id, entry.action
    if actor_id is None or actor_id == bot.user.id:
        return      # les commandes du bot sont comptées au nom de la personne qui les tape
    A = discord.AuditLogAction
    if action in (A.channel_delete, A.role_delete):
        await track_action(guild, actor_id, "suppressions")
    elif action in (A.ban, A.kick):
        await track_action(guild, actor_id, "sanctions")
    elif action == A.member_prune:
        removed = getattr(entry.extra, "members_removed", 0) or 0
        if removed >= rule_value(actor_id, "purge.limite") and not exempt(guild, actor_id, "purge"):
            await quarantine_by_id(guild, actor_id, f"purge de {removed} membres")
    elif action == A.webhook_create and entry.target:
        await handle_webhook_created(guild, actor_id, entry.target.id)
    elif action == A.bot_add and entry.target:
        await handle_bot_added(guild, actor_id, entry.target.id)

# ==========================================
# ANTI-RAID — ARRIVÉES MASSIVES (MODE RAID)
# ==========================================

def raid_mode_active() -> bool:
    return time.time() < raid_mode.get("until", 0)


async def start_raid_mode(minutes: int, reason: str):
    raid_mode["until"] = time.time() + minutes * 60
    await store.sync("state")
    await raid_alert(
        f"🛡️ **MODE RAID ACTIVÉ** pour {minutes} min — {reason}\n"
        f"• comptes de moins de {RAID_MIN_ACCOUNT_DAYS} jours expulsés à l'arrivée\n"
        f"• vérification suspendue\n• invitations non rémunérées\n"
        f"Pour l'arrêter : `{COMMAND_PREFIX}raidmode off`", ping=True)


async def raid_kick(member):
    try:
        await member.send(
            f"🛡️ **{member.guild.name}** subit une vague d'arrivées. Ton compte étant récent, tu ne peux pas "
            f"rejoindre pour le moment. Réessaie dans environ une heure.")
    except Exception:
        pass
    try:
        await member.kick(reason="Mode raid : compte récent")
        await raid_alert(f"👢 Mode raid : {member} (`{member.id}`) expulsé (compte trop récent).")
        return True
    except Exception as e:
        await raid_alert(f"⚠️ Mode raid : impossible d'expulser {member.mention} (`{type(e).__name__}`).")
        return False


async def register_join(member, age_days: int):
    """Signale une vague d'arrivées (et active le mode raid si JOIN_RAID_AUTO)."""
    if member.guild.id != MAIN_SERVER_ID:
        return
    now = time.time()
    join_tracker.append((now, member.id, age_days))
    join_tracker[:] = [j for j in join_tracker if now - j[0] < JOIN_RAID_WINDOW]
    if len(join_tracker) < JOIN_RAID_LIMIT:
        return
    if raid_mode_active():
        if raid_mode["until"] < now + RAID_MODE_MINUTES * 60 - 60:
            raid_mode["until"] = now + RAID_MODE_MINUTES * 60
            await store.sync("state")
        return
    if not JOIN_RAID_AUTO:
        if now - join_alert["at"] >= JOIN_ALERT_DELAY:
            join_alert["at"] = now
            await raid_alert(f"👥 **Vague d'arrivées** : {len(join_tracker)} en moins de {JOIN_RAID_WINDOW} s. Rien n'a été bloqué. "
                             f"Si c'est un raid : `{COMMAND_PREFIX}raidmode on`.")
        return
    wave = list(join_tracker)
    raid_mode["until"] = now + RAID_MODE_MINUTES * 60      # tout de suite, avant toute attente
    await start_raid_mode(RAID_MODE_MINUTES, f"{len(wave)} arrivées en moins de {JOIN_RAID_WINDOW} s")
    inviters = {}
    for _, uid, _ in wave:
        who = invite_data.get("invited_by", {}).get(str(uid))
        if who:
            inviters[who] = inviters.get(who, 0) + 1
    if inviters:
        top = sorted(inviters.items(), key=lambda x: -x[1])[:5]
        await raid_alert("Inviteurs de la vague : " + ", ".join(f"<@{i}> ({n})" for i, n in top) +
                         f"\nSoldes à corriger si besoin : `{COMMAND_PREFIX}AdjustInviteBalance`.")
    for _, uid, age in wave:
        target = member.guild.get_member(uid)
        if target and uid != member.id and age < RAID_MIN_ACCOUNT_DAYS and not is_trusted(member.guild, uid):
            await raid_kick(target)


@tasks.loop(seconds=30)
async def check_raid_mode():
    if raid_mode.get("until") and not raid_mode_active():
        raid_mode["until"] = 0
        await store.sync("state")
        await raid_alert("✅ **Mode raid terminé** : la vérification et les invitations fonctionnent de nouveau.")

# ==========================================
# VIEWS — RESTAURATION DE RÔLES (anti-raid)
# ==========================================

class RestoreRolesView(discord.ui.View):
    def __init__(self, guild_id: int, user_id: int):
        super().__init__(timeout=None)
        btn = discord.ui.Button(
            label="🔓 Restaurer les rôles",
            style=discord.ButtonStyle.success,
            custom_id=f"restore_roles:{guild_id}:{user_id}"
        )
        btn.callback = self.restore_callback
        self.add_item(btn)

    async def restore_callback(self, interaction: discord.Interaction):
        if interaction.user.id != OWNER_ID:
            return await interaction.response.send_message("❌ Réservé au propriétaire.", ephemeral=True)

        parts = interaction.data["custom_id"].split(":")
        if len(parts) < 3:
            return await interaction.response.send_message("❌ Données invalides.", ephemeral=True)
        guild = bot.get_guild(int(parts[1]))
        if not guild:
            return await interaction.response.send_message("❌ Serveur introuvable.", ephemeral=True)

        # Anciens messages (avant l'enregistrement dans MongoDB) : rôles écrits dans le message
        fallback = []
        p = (interaction.message.content or "").strip().split("|")
        if p[0] == "ROLE_BACKUP" and len(p) >= 4:
            fallback = [int(r) for r in p[3].split(",") if r.strip().isdigit()]

        await interaction.response.defer(ephemeral=True, thinking=True)
        done, text = await release_quarantine(guild, int(parts[2]), f"restauration par {interaction.user}", fallback)
        if done:
            try:
                await interaction.message.edit(view=None)
            except Exception:
                pass
        await interaction.followup.send(text, ephemeral=True)

# ==========================================
# VIEWS — VÉRIFICATION & GIVEAWAY
# ==========================================

class VerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="I have read the rules ✅", style=discord.ButtonStyle.success, custom_id="verify_user")
    async def verify(self, interaction: discord.Interaction, button: discord.ui.Button):
        if in_quarantine(interaction.user.id):
            return await interaction.response.send_message("🔒 You are in quarantine: contact the server owner.", ephemeral=True)
        if raid_mode_active():
            return await interaction.response.send_message(
                "🛡️ Verification is paused for a few minutes (too many people joining at once). Please try again a bit later.", ephemeral=True)
        linked_role     = interaction.guild.get_role(ROLE_ROBLOX_LINKED_ID)
        verified_role   = interaction.guild.get_role(ROLE_VERIFIED_ID)
        unverified_role = interaction.guild.get_role(ROLE_UNVERIFIED_ID)

        if verified_role and verified_role in interaction.user.roles:
            return await interaction.response.send_message(
                "✅ You are already a member of the server!", ephemeral=True
            )
        if linked_role and linked_role in interaction.user.roles:
            return await interaction.response.send_message(
                f"🎮 You already accepted the rules!\nGo to <#{ROBLOX_VERIFY_CHANNEL_ID}> to link your Roblox account.", ephemeral=True
            )

        try:
            if linked_role:
                await interaction.user.add_roles(linked_role, reason="Règlement accepté")
            if unverified_role and unverified_role in interaction.user.roles:
                await interaction.user.remove_roles(unverified_role, reason="Règlement accepté")
        except Exception as e:
            return await interaction.response.send_message("❌ Something went wrong. Please contact the staff.", ephemeral=True)

        # Log dans verif-history
        verif_chan = bot.get_channel(VERIF_HISTORY_LOG_CHANNEL_ID)
        if verif_chan:
            embed = discord.Embed(
                title="📋 Règlement accepté",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            embed.add_field(name="Utilisateur", value=f"{interaction.user.mention} (`{interaction.user.id}`)", inline=True)
            embed.add_field(name="Pseudo",      value=str(interaction.user),                                   inline=True)
            await verif_chan.send(embed=embed)

        await interaction.response.send_message(
            f"✅ Rules accepted! Now go to <#{ROBLOX_VERIFY_CHANNEL_ID}> to link your Roblox account.",
            ephemeral=True
        )


class RobloxVerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Link my Roblox account 🎮", style=discord.ButtonStyle.blurple, custom_id="roblox_link_btn")
    async def roblox_link(self, interaction: discord.Interaction, button: discord.ui.Button):
        if in_quarantine(interaction.user.id):
            return await interaction.response.send_message("🔒 You are in quarantine: contact the server owner.", ephemeral=True)
        if raid_mode_active():
            return await interaction.response.send_message(
                "🛡️ Verification is paused for a few minutes (too many people joining at once). Please try again a bit later.", ephemeral=True)
        linked_role   = interaction.guild.get_role(ROLE_ROBLOX_LINKED_ID)
        verified_role = interaction.guild.get_role(ROLE_VERIFIED_ID)

        if verified_role and verified_role in interaction.user.roles:
            return await interaction.response.send_message(
                "✅ Your Roblox account is already linked, you are a member!", ephemeral=True
            )
        if linked_role and linked_role not in interaction.user.roles:
            return await interaction.response.send_message(
                f"❌ You need to read and accept the rules first in <#{VERIFY_CHANNEL_ID}>.", ephemeral=True
            )

        state = str(uuid.uuid4())
        oauth_states[state] = {
            "user_id":    interaction.user.id,
            "expires_at": time.time() + 600
        }

        oauth_url = (
            f"https://apis.roblox.com/oauth/v1/authorize"
            f"?client_id={ROBLOX_CLIENT_ID}"
            f"&redirect_uri={ROBLOX_REDIRECT_URI}"
            f"&response_type=code"
            f"&scope=openid+profile"
            f"&state={state}"
        )

        embed = discord.Embed(
            title="🔗 Link your Roblox account",
            description=(
                "Click the button below to link your Roblox account.\n\n"
                "You will be sent to the official Roblox website to approve the connection.\n"
                "When it's done, come back to Discord!"
            ),
            color=discord.Color.blurple()
        )
        link_view = discord.ui.View()
        link_view.add_item(discord.ui.Button(
            label="Connect with Roblox",
            url=oauth_url,
            style=discord.ButtonStyle.link,
            emoji="🎮"
        ))
        await interaction.response.send_message(embed=embed, view=link_view, ephemeral=True)


class GiveawayView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="Participer ! 🎉", style=discord.ButtonStyle.blurple, custom_id="join_gw")
    async def join_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        gw_id = str(interaction.message.id)
        if gw_id not in giveaway_data or giveaway_data[gw_id]['ended']:
            return await interaction.response.send_message("Terminé.", ephemeral=True)
        if interaction.user.id in giveaway_data[gw_id]['participants']:
            return await interaction.response.send_message("Déjà inscrit !", ephemeral=True)
        giveaway_data[gw_id]['participants'].append(interaction.user.id)
        await save_giveaways()
        await interaction.response.send_message("Inscrit !", ephemeral=True)

    @discord.ui.button(label="Reroll 🎲", style=discord.ButtonStyle.gray, custom_id="reroll_gw")
    async def reroll_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return
        gw_id = str(interaction.message.id)
        if gw_id in giveaway_data and giveaway_data[gw_id]['participants']:
            winner = random.choice(giveaway_data[gw_id]['participants'])
            await interaction.channel.send(f"🎲 Nouveau gagnant : <@{winner}>")
            await interaction.response.send_message("Fait.", ephemeral=True)

    @discord.ui.button(label="Annuler ❌", style=discord.ButtonStyle.danger, custom_id="delete_gw")
    async def delete_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return
        gw_id = str(interaction.message.id)
        giveaway_data.pop(gw_id, None)
        await save_giveaways()
        await interaction.message.delete()

class ConfirmPaymentView(discord.ui.View):
    """Bouton de confirmation de paiement pour une demande de cashout d'invitations.
    Le message n'est jamais supprimé : il est simplement modifié pour conserver un log permanent."""

    def __init__(self, request_id: str):
        super().__init__(timeout=None)
        btn = discord.ui.Button(
            label="✅ Confirmer le paiement",
            style=discord.ButtonStyle.success,
            custom_id=f"confirm_payment:{request_id}"
        )
        btn.callback = self.confirm_callback
        self.add_item(btn)

    async def confirm_callback(self, interaction: discord.Interaction):
        if interaction.user.id != OWNER_ID:
            return await interaction.response.send_message("❌ Réservé au propriétaire.", ephemeral=True)

        request_id = interaction.data["custom_id"].split(":", 1)[1]
        cashouts = invite_data.setdefault("cashouts", {})
        record = cashouts.get(request_id)
        if not record:
            return await interaction.response.send_message("❌ Demande de cashout introuvable.", ephemeral=True)
        if record.get("status") == "paid":
            return await interaction.response.send_message("ℹ️ Ce paiement a déjà été confirmé.", ephemeral=True)

        paid_at = discord.utils.utcnow().strftime("%d/%m/%Y à %H:%M UTC")
        record["status"] = "paid"
        record["paid_by"] = interaction.user.id
        record["paid_at"] = paid_at
        if not await save_invite_data():
            record["status"], record["paid_by"], record["paid_at"] = "pending", None, None
            return await interaction.response.send_message(
                "⚠️ Base de données indisponible : confirmation non enregistrée, réessaie.", ephemeral=True)

        embed = interaction.message.embeds[0]
        status_text = f"✅ Payé le {paid_at} par {interaction.user.mention}"
        field_names = [f.name for f in embed.fields]
        if "Statut" in field_names:
            embed.set_field_at(field_names.index("Statut"), name="Statut", value=status_text, inline=False)
        else:
            embed.add_field(name="Statut", value=status_text, inline=False)
        embed.color = discord.Color.green()

        for child in self.children:
            child.disabled = True

        await interaction.message.edit(embed=embed, view=self)
        await interaction.response.send_message("✅ Paiement confirmé et journalisé.", ephemeral=True)

# ==========================================
# VIEWS — TICKETS
# ==========================================

class TicketCreateView(discord.ui.View):
    def __init__(self, ticket_id: str):
        super().__init__(timeout=None)
        self.ticket_id = ticket_id
        btn = discord.ui.Button(
            label="🎫 Create Ticket",
            style=discord.ButtonStyle.blurple,
            custom_id=f"create_ticket:{ticket_id}"
        )
        btn.callback = self.create_ticket_callback
        self.add_item(btn)

    async def create_ticket_callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user

        ticket_id = interaction.data["custom_id"].split(":", 1)[1]
        config = ticket_configs.get(ticket_id)
        if not config:
            return await interaction.response.send_message(
                "❌ Configuration du ticket introuvable.", ephemeral=True
            )

        ticket_channel_name = f"ticket-{ticket_id[:8]}-{user.name.lower().replace(' ', '-')}"
        existing = discord.utils.get(guild.text_channels, name=ticket_channel_name)
        if existing:
            return await interaction.response.send_message(
                f"❌ Tu as déjà un ticket ouvert : {existing.mention}", ephemeral=True
            )

        category = guild.get_channel(config["category_id"])

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }
        for role in guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        try:
            ticket_channel = await guild.create_text_channel(
                name=ticket_channel_name,
                category=category,
                overwrites=overwrites,
                topic=f"TICKET|{user.id}|{config['logs_channel_id']}",
                reason=f"Ticket créé par {user}"
            )
        except Exception as e:
            return await interaction.response.send_message(f"❌ Erreur création ticket : {e}", ephemeral=True)

        embed = discord.Embed(
            description=config["inside_ticket_message"],
            color=discord.Color.blurple()
        )
        embed.set_footer(text=f"Ticket #{ticket_id[:8]} — {user.display_name}")
        await ticket_channel.send(
            content=f"{user.mention}",
            embed=embed,
            view=CloseTicketView()
        )

        await interaction.response.send_message(
            f"✅ Ton ticket a été créé : {ticket_channel.mention}", ephemeral=True
        )


class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.danger, custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        guild = interaction.guild
        user = interaction.user

        topic = channel.topic or ""
        ticket_owner_id = None
        logs_channel_id = None

        if topic.startswith("TICKET|"):
            parts = topic.split("|")
            if len(parts) >= 3:
                try:
                    ticket_owner_id = int(parts[1])
                    logs_channel_id = int(parts[2])
                except:
                    pass

        is_admin = user.guild_permissions.administrator
        is_owner = user.id == OWNER_ID
        is_creator = user.id == ticket_owner_id

        if not (is_admin or is_owner or is_creator):
            return await interaction.response.send_message(
                "❌ Tu n'as pas la permission de fermer ce ticket.", ephemeral=True
            )

        await interaction.response.send_message("🔒 Fermeture du ticket en cours...")

        messages = []
        async for msg in channel.history(limit=500, oldest_first=True):
            if msg.author == guild.me and msg.components:
                continue
            if msg.content:
                messages.append(f"{msg.author.display_name}:\n{msg.content}\n")

        log_content = "\n".join(messages) if messages else "(aucun message)"

        if logs_channel_id:
            logs_chan = bot.get_channel(logs_channel_id)
            if logs_chan:
                txt_bytes = log_content.encode("utf-8")
                txt_file = discord.File(
                    fp=io.BytesIO(txt_bytes),
                    filename=f"ticket-{channel.name}-{int(time.time())}.txt"
                )
                ticket_owner_mention = f"<@{ticket_owner_id}>" if ticket_owner_id else channel.name
                await logs_chan.send(
                    content=(
                        f"📁 **Ticket fermé** — ticket de {ticket_owner_mention}\n"
                        f"Fermé par : {user.mention}\n"
                        f"Voici les logs de la conversation :"
                    ),
                    file=txt_file
                )

        await asyncio.sleep(3)
        try:
            await channel.delete(reason=f"Ticket fermé par {user}")
        except:
            pass

# ==========================================
# TÂCHES PÉRIODIQUES
# ==========================================

@tasks.loop(seconds=30)
async def check_giveaways():
    now = time.time()
    changed = False
    for msg_id, gw in list(giveaway_data.items()):
        if not gw['ended'] and now >= gw['end_time']:
            gw['ended'] = True
            changed = True
            channel = bot.get_channel(gw['channel_id'])
            if not channel:
                continue
            participants = gw.get('participants', [])
            winners_count = gw.get('winners_count', 1)
            if not participants:
                try:
                    await channel.send("🎉 Le giveaway est terminé mais **personne n'a participé** !")
                except:
                    pass
                continue
            winners = random.sample(participants, min(winners_count, len(participants)))
            winners_mentions = ", ".join(f"<@{w}>" for w in winners)
            try:
                embed = discord.Embed(title="🎉 Giveaway terminé !", color=discord.Color.gold())
                embed.add_field(name="Prix",       value=gw['prize'],       inline=True)
                embed.add_field(name="Gagnant(s)", value=winners_mentions,  inline=False)
                await channel.send(content=f"🎊 Félicitations {winners_mentions} !", embed=embed)
            except:
                pass
    if changed:
        await save_giveaways()

@tasks.loop(seconds=60)
async def check_bans():
    now = time.time()
    to_remove = []

    for key, ban_data in list(bans_data.items()):
        if ban_data.get('end_time') and now >= ban_data['end_time']:
            guild = bot.get_guild(ban_data['guild_id'])
            if guild:
                try:
                    user = await bot.fetch_user(ban_data['user_id'])
                    await guild.unban(user, reason="Expiration du ban temporaire")
                    log_chan = bot.get_channel(BAN_LOG_CHANNEL_ID)
                    if log_chan:
                        await log_chan.send(
                            f"⏱️ **Unban automatique** : <@{ban_data['user_id']}> "
                            f"(`{ban_data['user_id']}`) — ban expiré."
                        )
                except:
                    pass
                to_remove.append(key)

    if to_remove:
        for key in to_remove:
            bans_data.pop(key, None)
        await save_bans()

@tasks.loop(seconds=30)
async def check_tempbans():
    """Vérifie les tempbans expirés et débannit automatiquement."""
    now = time.time()
    to_remove = []

    for key, info in list(tempban_data.items()):
        if now >= info["end_time"]:
            guild = bot.get_guild(info["guild_id"])
            if guild:
                try:
                    user = await bot.fetch_user(info["user_id"])
                    await guild.unban(user, reason="TempBan expiré — unban automatique")

                    log_chan = bot.get_channel(TEMPBAN_LOG_CHANNEL_ID)
                    if log_chan:
                        from datetime import datetime, timezone
                        embed = discord.Embed(
                            title="⏱️ TempBan expiré — Unban automatique",
                            color=discord.Color.green()
                        )
                        embed.add_field(
                            name="Utilisateur",
                            value=f"{info.get('username', str(user))} (`{user.id}`)",
                            inline=True
                        )
                        embed.add_field(
                            name="Raison initiale",
                            value=info.get("reason", "—"),
                            inline=True
                        )
                        embed.add_field(
                            name="Banni par",
                            value=f"<@{info.get('moderator_id', 0)}>",
                            inline=True
                        )
                        embed.set_footer(
                            text=f"Unban automatique — {datetime.now(timezone.utc).strftime('%d/%m/%Y à %H:%M')} UTC"
                        )
                        await log_chan.send(embed=embed)
                except Exception:
                    pass
            to_remove.append(key)

    if to_remove:
        for key in to_remove:
            tempban_data.pop(key, None)
        await save_tempbans()

@tasks.loop(seconds=30)
async def check_tempmutes():
    """Vérifie les tempmutes expirés et unmute automatiquement."""
    now = time.time()
    to_remove = []

    for key, info in list(tempmute_data.items()):
        if now >= info["end_time"]:
            guild = bot.get_guild(info["guild_id"])
            if guild:
                member = guild.get_member(info["user_id"])
                if not member:
                    try:
                        member = await guild.fetch_member(info["user_id"])
                    except discord.NotFound:      # parti du serveur : le mute est terminé
                        record = mutes_data.pop(key, None)
                        saved = quarantined_users.get(str(info["user_id"]))
                        if saved is not None and record and record.get("had_verified") and ROLE_VERIFIED_ID not in saved:
                            saved.append(ROLE_VERIFIED_ID)
                            await store.sync("quarantine")
                        to_remove.append(key)
                        continue
                    except discord.HTTPException:
                        continue                  # erreur passagère : on réessaie dans 30 s

                try:
                    await lift_mute(member, "TempMute expiré — unmute automatique")
                except discord.Forbidden:
                    pass
                except discord.HTTPException:
                    continue                      # erreur passagère : on réessaie dans 30 s

                try:
                    log_chan = bot.get_channel(TEMPMUTE_LOG_CHANNEL_ID)
                    if log_chan:
                        from datetime import datetime, timezone
                        embed = discord.Embed(
                            title="⏱️ TempMute expiré — Unmute automatique",
                            color=discord.Color.green()
                        )
                        embed.add_field(
                            name="Utilisateur",
                            value=f"{member.mention} (`{member.id}`)",
                            inline=True
                        )
                        embed.add_field(
                            name="Raison initiale",
                            value=info.get("reason", "—"),
                            inline=True
                        )
                        embed.add_field(
                            name="Muté par",
                            value=f"<@{info.get('moderator_id', 0)}>",
                            inline=True
                        )
                        embed.set_footer(
                            text=f"Unmute automatique — {datetime.now(timezone.utc).strftime('%d/%m/%Y à %H:%M')} UTC"
                        )
                        await log_chan.send(embed=embed)
                except Exception:
                    pass
            to_remove.append(key)

    if to_remove:
        for key in to_remove:
            tempmute_data.pop(key, None)
        await store.sync("tempmutes", "mutes")
@tasks.loop(minutes=5)
async def cleanup_oauth_states():
    now = time.time()
    expired = [s for s, d in list(oauth_states.items()) if now > d.get("expires_at", 0)]
    for state in expired:
        data = oauth_states.pop(state, None)
        if data:
            await notify_oauth_expired(data["user_id"])

@tasks.loop(minutes=20)
async def enforce_permissions():
    for guild in bot.guilds:
        unverified_role    = guild.get_role(ROLE_UNVERIFIED_ID)
        raider_role        = guild.get_role(RAIDER_ROLE_ID)
        muted_role         = guild.get_role(MUTED_ROLE_ID)
        roblox_linked_role = guild.get_role(ROLE_ROBLOX_LINKED_ID)

        for channel in guild.channels:
            channel_changed = False

            if unverified_role:
                is_unverified_exception = (
                    channel.id in PERM_PRE_VERIFICATION_EXCEPTION_CHANNELS
                    or channel.id == PERM_UNVERIFIED_EXCEPTION_CATEGORY
                    or getattr(channel, 'category_id', None) == PERM_UNVERIFIED_EXCEPTION_CATEGORY
                )
                if channel.id == ROBLOX_VERIFY_CHANNEL_ID:
                    target_ow = channel.overwrites_for(unverified_role)
                    if target_ow.read_messages is not False:
                        try:
                            await channel.set_permissions(
                                unverified_role,
                                read_messages=False,
                                send_messages=False,
                                reason="enforce_permissions : unverified bloqué dans roblox-verify"
                            )
                            channel_changed = True
                        except:
                            pass
                elif is_unverified_exception:
                    target_ow = channel.overwrites_for(unverified_role)
                    if target_ow.read_messages is not True:
                        try:
                            await channel.set_permissions(
                                unverified_role,
                                read_messages=True,
                                send_messages=True,
                                reason="enforce_permissions : exception non-vérifié"
                            )
                            channel_changed = True
                        except:
                            pass
                else:
                    target_ow = channel.overwrites_for(unverified_role)
                    if target_ow.read_messages is not False:
                        try:
                            await channel.set_permissions(
                                unverified_role,
                                read_messages=False,
                                send_messages=False,
                                reason="enforce_permissions : non-vérifié bloqué"
                            )
                            channel_changed = True
                        except:
                            pass

            if raider_role:
                target_ow = channel.overwrites_for(raider_role)
                if target_ow.read_messages is not False:
                    try:
                        await channel.set_permissions(
                            raider_role,
                            read_messages=False,
                            send_messages=False,
                            reason="enforce_permissions : raider bloqué"
                        )
                        channel_changed = True
                    except:
                        pass

            if muted_role:
                target_ow = channel.overwrites_for(muted_role)
                if target_ow.send_messages is not False:
                    try:
                        await channel.set_permissions(
                            muted_role,
                            send_messages=False,
                            reason="enforce_permissions : muted bloqué"
                        )
                        channel_changed = True
                    except:
                        pass

            if roblox_linked_role:
                is_linked_exception = (
                    channel.id == ROBLOX_VERIFY_CHANNEL_ID
                    or channel.id in PERM_PRE_VERIFICATION_EXCEPTION_CHANNELS
                )
                if is_linked_exception:
                    target_ow = channel.overwrites_for(roblox_linked_role)
                    if target_ow.read_messages is not True:
                        try:
                            await channel.set_permissions(
                                roblox_linked_role,
                                read_messages=True,
                                send_messages=True,
                                reason="enforce_permissions : roblox-lié autorisé (vérification / exception)"
                            )
                            channel_changed = True
                        except:
                            pass
                else:
                    target_ow = channel.overwrites_for(roblox_linked_role)
                    if target_ow.read_messages is not False:
                        try:
                            await channel.set_permissions(
                                roblox_linked_role,
                                read_messages=False,
                                send_messages=False,
                                reason="enforce_permissions : roblox-lié bloqué hors vérification"
                            )
                            channel_changed = True
                        except:
                            pass

            # Petite pause seulement si on a effectivement modifié ce salon, pour ménager les rate limits Discord
            if channel_changed:
                await asyncio.sleep(0.3)

        await asyncio.sleep(0.5)

@tasks.loop(minutes=10)
async def update_online_counter():
    """
    Renomme le salon vocal ONLINE_COUNTER_CHANNEL_ID avec le nombre de membres en ligne.
    Nécessite l'intent 'presences' activé ici ET dans le Discord Developer Portal.
    Intervalle de 10 minutes pour respecter la limite Discord de renommage des salons.
    """
    chan = bot.get_channel(ONLINE_COUNTER_CHANNEL_ID)
    if not chan:
        return
    guild = chan.guild
    online_count = sum(
        1 for m in guild.members
        if not m.bot and m.status != discord.Status.offline
    )
    new_name = f"🟢・En ligne : {online_count}"
    if chan.name != new_name:
        try:
            await chan.edit(name=new_name, reason="Botixirya : mise à jour du compteur en ligne")
        except Exception as e:
            await send_log(f"⚠️ **Compteur en ligne** : impossible de renommer le salon — `{e}`")

async def send_funds_error(msg: str):
    channel = bot.get_channel(LOG_CHANNEL_ID)
    if channel:
        await channel.send(f"<@{OWNER_ID}> {msg}")

@tasks.loop(minutes=6)
async def update_roblox_funds():
    global funds_ugc_message_id, funds_clothing_message_id

    cookie = os.getenv("ROBLOX_COOKIE", "")
    if not cookie:
        cookie_status.update(ok=False, at=time.time(), detail="ROBLOX_COOKIE manquant")
        await send_funds_error("⚠️ **Roblox Funds** : Variable d'environnement `ROBLOX_COOKIE` manquante.")
        return

    headers = {
        "Cookie": f".ROBLOSECURITY={cookie}",
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Referer": "https://www.roblox.com"
    }

    groups = [
        (ROBLOX_GROUP_UGC,      FUNDS_UGC_CHANNEL_ID,      "Aavixyria UGC",      "funds_ugc_message_id"),
        (ROBLOX_GROUP_CLOTHING, FUNDS_CLOTHING_CHANNEL_ID, "Aavixyria Clothing", "funds_clothing_message_id"),
    ]

    async with aiohttp.ClientSession() as session:

        try:
            async with session.get(
                "https://users.roblox.com/v1/users/authenticated",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as auth_resp:
                if auth_resp.status == 200:
                    cookie_status.update(ok=True, at=time.time(), detail="")
                if auth_resp.status == 401:
                    cookie_status.update(ok=False, at=time.time(), detail="invalide ou expiré (401)")
                    await send_funds_error(
                        "❌ **Roblox Funds** : Cookie invalide ou expiré (HTTP 401).\n"
                        "Renouvelez la variable `ROBLOX_COOKIE` dans Koyeb."
                    )
                    return
        except Exception as e:
            await send_funds_error(f"⚠️ **Roblox Funds** : Impossible de vérifier le cookie — `{e}`")
            return

        csrf_token = None
        try:
            async with session.post(
                "https://auth.roblox.com/v2/logout",
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                csrf_token = resp.headers.get("x-csrf-token")
        except:
            pass

        if csrf_token:
            headers["X-CSRF-TOKEN"] = csrf_token

        for group_id, channel_id, label, msg_attr in groups:
            url = f"https://economy.roblox.com/v1/groups/{group_id}/currency"
            try:
                async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        robux = data.get("robux", 0)
                        new_name = f"💵·{label}: {robux:,} Robux".replace(",", " ")
                    elif resp.status == 401:
                        await send_funds_error(
                            f"⚠️ **Roblox Funds — {label}** : Cookie invalide ou expiré (HTTP 401)."
                        )
                        continue
                    elif resp.status == 403:
                        try:
                            body = await resp.json()
                            errors = body.get("errors", [])
                            detail = ", ".join(
                                f"code {e.get('code')} : {e.get('message')}" for e in errors
                            ) if errors else str(body)
                        except:
                            detail = await resp.text()
                        await send_funds_error(
                            f"⚠️ **Roblox Funds — {label}** : HTTP 403 — `{detail[:400]}`"
                        )
                        continue
                    else:
                        try:
                            body = await resp.text()
                        except:
                            body = "(corps illisible)"
                        await send_funds_error(
                            f"⚠️ **Roblox Funds — {label}** : HTTP `{resp.status}` — `{body[:200]}`"
                        )
                        continue
            except asyncio.TimeoutError:
                await send_funds_error(f"⚠️ **Roblox Funds — {label}** : Timeout.")
                continue
            except Exception as e:
                await send_funds_error(f"⚠️ **Roblox Funds — {label}** : Erreur — `{e}`")
                continue

            chan = bot.get_channel(channel_id)
            if not chan:
                await send_funds_error(f"⚠️ **Roblox Funds — {label}** : Salon `{channel_id}` introuvable.")
                continue
            try:
                await chan.edit(name=new_name, reason="Botixirya : mise à jour funds Roblox")
            except Exception as e:
                await send_funds_error(f"⚠️ **Roblox Funds — {label}** : Impossible de renommer — `{e}`")

# ==========================================
# ÉVÉNEMENTS
# ==========================================

@bot.event
async def on_ready():
    role_backup_chan = bot.get_channel(ROLE_BACKUP_CHANNEL_ID)
    if role_backup_chan:
        async for msg in role_backup_chan.history(limit=200):
            if msg.author.id == bot.user.id and msg.content.startswith("ROLE_BACKUP|"):
                parts = msg.content.split("|")
                if len(parts) >= 3:
                    try:
                        g_id = int(parts[1])
                        u_id = int(parts[2])
                        bot.add_view(RestoreRolesView(g_id, u_id), message_id=msg.id)
                    except:
                        pass

    if not flush_store.is_running():
        flush_store.start()
    await refresh_scoreboard()
    for guild in bot.guilds:
        await refresh_invite_cache(guild)
    await refresh_purchase_leaderboards()

    if not daily_json_backup.is_running():
        daily_json_backup.start()
    if not check_giveaways.is_running():
        check_giveaways.start()
    if not check_bans.is_running():
        check_bans.start()
    if not enforce_permissions.is_running():
        enforce_permissions.start()
    if not update_roblox_funds.is_running():
        update_roblox_funds.start()
    if not check_tempbans.is_running():
        check_tempbans.start()
    if not check_tempmutes.is_running():
        check_tempmutes.start()
    if not cleanup_oauth_states.is_running():
        cleanup_oauth_states.start()
    if not update_online_counter.is_running():
        update_online_counter.start()
    if not check_warn_expiry.is_running():
        check_warn_expiry.start()
    if not check_group_purchases.is_running():
        check_group_purchases.start()
    if not update_total_raised_counter.is_running():
        update_total_raised_counter.start()
    if not check_raid_mode.is_running():
        check_raid_mode.start()

    await send_log(f"✅ **Botixirya** prêt (version : {BOT_VERSION}). Score : `{current_count}` | Configs tickets : `{len(ticket_configs)}`")

@bot.event
async def on_message(message):
    global current_count, last_user_id, active_counting_channel
    if message.author == bot.user or not message.guild:
        return

    has_everyone = message.mention_everyone or "@everyone" in message.content or "@here" in message.content
    if has_everyone and not exempt(message.guild, message.author.id, "everyone"):
        now = time.time()
        try:
            await message.delete()
        except Exception:
            pass

        if message.webhook_id:
            hits = [t for t in webhook_everyone.get(message.webhook_id, []) if now - t < EVERYONE_WINDOW] + [now]
            webhook_everyone[message.webhook_id] = hits
            if len(hits) >= WEBHOOK_EVERYONE_LIMIT:
                webhook_everyone.pop(message.webhook_id, None)
                try:
                    for hook in await message.guild.webhooks():
                        if hook.id == message.webhook_id:
                            await hook.delete(reason="Anti-raid : @everyone répétés")
                            await raid_alert(f"🪝 **Webhook supprimé** (`{hook.name}`) : @everyone répétés dans {message.channel.mention}.", ping=True)
                except Exception:
                    await raid_alert(f"🆘 Un webhook envoie des @everyone dans {message.channel.mention} et je ne peux pas le supprimer.", ping=True)
            return

        gid, uid = str(message.guild.id), str(message.author.id)
        window = rule_value(message.author.id, "everyone.temps")
        hits = [t for t in everyone_tracker.setdefault(gid, {}).get(uid, []) if now - t < window] + [now]
        everyone_tracker[gid][uid] = hits
        limit = rule_value(message.author.id, "everyone.limite")
        if len(hits) >= limit:
            everyone_tracker[gid][uid] = []
            await quarantine_by_id(message.guild, message.author.id, "mentions @everyone répétées")
        elif EVERYONE_WARN:
            await automod_log(message, "everyone", f"{len(hits)} sur {limit} avant quarantaine", "Supprimé + averti(e)")
            try:
                await message.channel.send(
                    f"⚠️ {message.author.mention} les mentions everyone et here sont interdites. "
                    f"Si tu recommences, tu risques la quarantaine.", delete_after=10)
            except discord.HTTPException:
                pass
        return

    if message.webhook_id:
        return
    if await automod_check(message):
        return

    member = message.author
    verified_role = message.guild.get_role(ROLE_VERIFIED_ID)
    if verified_role and verified_role in getattr(member, "roles", []):
        uid = str(member.id)
        now = time.time()
        if now - xp_cooldowns.get(uid, 0) >= XP_COOLDOWN:
            from datetime import datetime, timezone
            xp_cooldowns[uid] = now
            gained = random.randint(XP_MIN, XP_MAX)
            entry = xp_data.get(uid, {"xp": 0, "level": 0, "streak": 0, "last_daily": None, "xp_today": 0, "last_xp_date": None})
            old_level = entry.get("level", 0)
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            if entry.get("last_xp_date") != today:
                entry["xp_today"] = 0
                entry["last_xp_date"] = today
            entry["xp"] = entry.get("xp", 0) + gained
            entry["xp_today"] = entry.get("xp_today", 0) + gained
            entry["level"] = get_level(entry["xp"])
            xp_data[uid] = entry
            save_xp()
            await check_level_up(message.guild, member, old_level, entry["level"])

    if message.channel.id == active_counting_channel:
        content = message.content.strip()
        if content.isdigit():
            number = int(content)
            if number == current_count + 1 and message.author.id != last_user_id:
                current_count = number
                last_user_id = message.author.id
                await save_counting()
                await message.add_reaction("✅")
            else:
                current_count = 0
                last_user_id = None
                await save_counting()
                await message.add_reaction("❌")
                await message.channel.send("⚠️ Suite cassée ! Retour à 1.")

    await bot.process_commands(message)

@bot.event
async def on_invite_create(invite):
    gid = invite.guild.id
    invite_cache.setdefault(gid, {})[invite.code] = {
        "uses": invite.uses,
        "inviter_id": invite.inviter.id if invite.inviter else None
    }

@bot.event
async def on_invite_delete(invite):
    gid = invite.guild.id
    cached = invite_cache.get(gid, {}).pop(invite.code, None)
    inviter_id = cached.get("inviter_id") if cached else (invite.inviter.id if invite.inviter else None)
    if inviter_id:
        recently_deleted_invites.setdefault(gid, {})[invite.code] = {
            "inviter_id": inviter_id,
            "deleted_at": time.time()
        }

@bot.event
async def on_member_join(member):
    if member.bot:
        return

    joined_age = (discord.utils.utcnow() - member.created_at).days
    quarantined = in_quarantine(member.id)
    await register_join(member, joined_age)
    raid = raid_mode_active() and member.guild.id == MAIN_SERVER_ID
    if raid and not quarantined and joined_age < RAID_MIN_ACCOUNT_DAYS and not is_trusted(member.guild, member.id):
        await find_inviter(member.guild)    # garde le suivi des invitations à jour, sans rien créditer
        if await raid_kick(member):
            return

    await asyncio.sleep(0.5)
    if quarantined:
        # Quitter puis revenir ne fait pas sortir de quarantaine
        raider_role = member.guild.get_role(RAIDER_ROLE_ID)
        try:
            if raider_role:
                await member.add_roles(raider_role, reason="Quarantaine toujours active (retour sur le serveur)")
            await raid_alert(f"🔒 {member.mention} (`{member.id}`) est revenu(e) : **quarantaine remise**. Ses rôles restent sauvegardés.")
        except Exception as e:
            await raid_alert(f"🆘 {member.mention} (`{member.id}`) est revenu(e) et je n'ai pas pu remettre la quarantaine (`{type(e).__name__}`).", ping=True)
        await block_channels(member.guild, member, "Quarantaine (retour sur le serveur)")
        await find_inviter(member.guild)
        return

    unverified_role = member.guild.get_role(ROLE_UNVERIFIED_ID)
    if unverified_role:
        try:
            await member.add_roles(unverified_role, reason="Arrivée sur le serveur")
        except Exception as e:
            await send_log(f"⚠️ Impossible d'attribuer Unverified à {member.mention} : {e}")

    # Remet Muted si la personne a quitté puis rejoint pendant son mute
    mute_key = f"{member.guild.id}:{member.id}"
    expired = mute_key in tempmute_data and tempmute_data[mute_key]["end_time"] <= time.time()
    if (mute_key in mutes_data or mute_key in tempmute_data) and not expired:
        mutes_data[mute_key] = {"had_verified": False}   # devra refaire la vérification
        await store.sync("mutes")
        muted_role = member.guild.get_role(MUTED_ROLE_ID)
        if muted_role:
            try:
                await member.add_roles(muted_role, reason="Mute toujours actif (retour sur le serveur)")
            except Exception as e:
                await send_log(f"⚠️ Impossible de remettre Muted à {member.mention} : {e}")

    log_chan = bot.get_channel(MEMBER_LOG_CHANNEL_ID)
    if log_chan:
        account_age = (discord.utils.utcnow() - member.created_at).days
        age_flag = " — ⚠️ **COMPTE RÉCENT**" if account_age < 7 else ""
        embed = discord.Embed(
            title="📥 Nouveau membre",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Utilisateur",    value=f"{member.mention} (`{member.id}`)",                inline=False)
        embed.add_field(name="Compte créé le", value=member.created_at.strftime("%d/%m/%Y à %H:%M UTC"), inline=True)
        embed.add_field(name="Âge du compte",  value=f"{account_age} jour(s){age_flag}",                inline=True)
        embed.set_footer(text=f"Membres : {member.guild.member_count}")
        await log_chan.send(embed=embed)

    # --- Système d'invitations ---
    invited_str = str(member.id)
    already_seen = invited_str in already_invited_ids
    inviter_id = await find_inviter(member.guild)
    account_age_days = (discord.utils.utcnow() - member.created_at).days
    account_too_young = account_age_days < INVITE_MIN_ACCOUNT_AGE_DAYS or raid     # rien n'est crédité en mode raid

    if inviter_id:
        invite_data.setdefault("invited_by", {})[invited_str] = inviter_id

    arrival_chan = None if raid else bot.get_channel(INVITE_ARRIVAL_CHANNEL_ID)

    if inviter_id and not already_seen and not account_too_young:
        balances = invite_data.setdefault("balances", {})
        entry = balances.get(str(inviter_id), {"count": 0, "balance": 0, "total_earned": 0})
        entry["count"] = entry.get("count", 0) + 1
        entry["balance"] = entry.get("balance", 0) + INVITE_REWARD_PER_INVITE
        entry["total_earned"] = entry.get("total_earned", 0) + INVITE_REWARD_PER_INVITE
        balances[str(inviter_id)] = entry
        already_invited_ids.add(invited_str)
        await save_invite_data()
        await check_invite_role_up(member.guild, inviter_id, entry["count"] - 1, entry["count"])

        if arrival_chan:
            msg = random.choice(INVITE_WELCOME_CREDITED).format(invited=member.mention, inviter=f"<@{inviter_id}>")
            await arrival_chan.send(msg)
    elif inviter_id and not already_seen and account_too_young:
        # Compte trop récent : invitation non créditée cette fois, mais pas bloquée définitivement —
        # si la personne revient plus tard une fois son compte assez ancien, l'invitation pourra compter.
        await save_invite_data()
        await send_log(
            f"🚫 **Invitation non créditée** : {member.mention} (`{member.id}`) a un compte de "
            f"{account_age_days} jour(s) (minimum {INVITE_MIN_ACCOUNT_AGE_DAYS}j requis). "
            f"Inviteur potentiel : <@{inviter_id}>.{' (mode raid actif)' if raid else ''}"
        )
        if arrival_chan:
            msg = random.choice(INVITE_WELCOME_UNKNOWN).format(invited=member.mention)
            await arrival_chan.send(msg)
    elif inviter_id and already_seen:
        await save_invite_data()  # on garde le mapping invited_by à jour même sans rémunération
        if arrival_chan:
            msg = random.choice(INVITE_WELCOME_ALREADY_SEEN).format(invited=member.mention)
            await arrival_chan.send(msg)
    else:
        if not already_seen:
            already_invited_ids.add(invited_str)
            await save_already_invited()
        if arrival_chan:
            msg = random.choice(INVITE_WELCOME_UNKNOWN).format(invited=member.mention)
            await arrival_chan.send(msg)
@bot.event
async def on_member_remove(member):
    if member.bot:
        return
    await asyncio.sleep(0.5)
    try:
        async for entry in member.guild.audit_logs(limit=1, action=discord.AuditLogAction.kick):
            if (time.time() - entry.created_at.timestamp() < 5
                    and entry.target.id == member.id
                    and entry.user.id != bot.user.id):
                manual_log = bot.get_channel(MANUAL_LOG_CHANNEL_ID)
                if manual_log:
                    embed = discord.Embed(title="👢 Kick manuel", color=discord.Color.orange(), timestamp=discord.utils.utcnow())
                    embed.add_field(name="Utilisateur", value=f"{member} (`{member.id}`)", inline=True)
                    embed.add_field(name="Modérateur",  value=f"{entry.user.mention} (`{entry.user.id}`)", inline=True)
                    embed.add_field(name="Raison",      value=entry.reason or "—", inline=False)
                    await manual_log.send(embed=embed)
            break
    except Exception:
        pass
    log_chan = bot.get_channel(MEMBER_LOG_CHANNEL_ID)
    if log_chan:
        time_on_server = "Inconnu"
        if member.joined_at:
            delta = discord.utils.utcnow() - member.joined_at
            days  = delta.days
            hours = delta.seconds // 3600
            time_on_server = f"{days}j {hours}h" if days else f"{hours}h"

        roles = [r.name for r in member.roles if r != member.guild.default_role]
        roles_str = ", ".join(roles[:15]) if roles else "Aucun"

        embed = discord.Embed(
            title="📤 Membre parti",
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Utilisateur",         value=f"{member} (`{member.id}`)", inline=False)
        embed.add_field(name="Temps sur le serveur", value=time_on_server,             inline=True)
        embed.add_field(name="Rôles",               value=roles_str,                   inline=False)
        embed.set_footer(text=f"Membres : {member.guild.member_count}")
        await log_chan.send(embed=embed)

    # --- Système d'invitations ---
    invite_depart_chan = None if raid_mode_active() else bot.get_channel(INVITE_DEPART_CHANNEL_ID)
    if invite_depart_chan:
        known_inviter_id = invite_data.get("invited_by", {}).get(str(member.id))
        if known_inviter_id:
            await invite_depart_chan.send(
                f"📤 {member} (invité par <@{known_inviter_id}>) vient de quitter le serveur."
            )
        else:
            await invite_depart_chan.send(f"📤 {member} vient de quitter le serveur.")

    # --- Flush des données "identité" désormais obsolètes (garde XP, invitations, donations, etc.) ---
    uid = str(member.id)
    if uid in roblox_links and not in_quarantine(uid):
        del roblox_links[uid]
        await save_roblox_links()

@bot.event
async def on_message_delete(message):
    if message.author.bot or not message.guild:
        return
    if message.id in automod_deleted:
        return  # déjà signalé par l'automod
    # Ne pas logger les messages dans les salons mémoire du bot
    if message.channel.id in MEMORY_CHANNELS:
        return

    log_chan = bot.get_channel(MESSAGES_LOG_CHANNEL_ID)
    if not log_chan:
        return

    content = message.content or "*(contenu non disponible — embed ou fichier)*"
    if len(content) > 1000:
        content = content[:1000] + "…"

    embed = discord.Embed(
        title="🗑️ Message supprimé",
        color=discord.Color.red(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Auteur",  value=f"{message.author.mention} (`{message.author.id}`)", inline=True)
    embed.add_field(name="Salon",   value=message.channel.mention,                             inline=True)
    embed.add_field(name="Contenu", value=content,                                             inline=False)
    if message.attachments:
        embed.add_field(
            name="Pièces jointes",
            value="\n".join(a.filename for a in message.attachments),
            inline=False
        )
    await log_chan.send(embed=embed)

@bot.event
async def on_message_edit(before, after):
    if before.author.bot or not before.guild:
        return
    if before.content == after.content:
        return  # Changement d'embed uniquement, pas de contenu

    if await automod_check(after, edited=True):
        return

    if before.channel.id in MEMORY_CHANNELS:
        return

    log_chan = bot.get_channel(MESSAGES_LOG_CHANNEL_ID)
    if not log_chan:
        return

    before_content = before.content or "*(non disponible)*"
    after_content  = after.content  or "*(non disponible)*"
    if len(before_content) > 500:
        before_content = before_content[:500] + "…"
    if len(after_content) > 500:
        after_content = after_content[:500] + "…"

    embed = discord.Embed(
        title="✏️ Message modifié",
        color=discord.Color.orange(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Auteur", value=f"{before.author.mention} (`{before.author.id}`)", inline=True)
    embed.add_field(name="Salon",  value=before.channel.mention,                            inline=True)
    embed.add_field(name="Lien",   value=f"[Aller au message]({after.jump_url})",           inline=True)
    embed.add_field(name="Avant",  value=before_content, inline=False)
    embed.add_field(name="Après",  value=after_content,  inline=False)
    await log_chan.send(embed=embed)
@bot.event
async def on_member_ban(guild, user):
    await asyncio.sleep(0.5)
    log_chan = bot.get_channel(MANUAL_LOG_CHANNEL_ID)
    if not log_chan:
        return
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
        if time.time() - entry.created_at.timestamp() > 5:
            return
        if entry.user.id == bot.user.id:
            return
        embed = discord.Embed(title="🔨 Ban manuel", color=discord.Color.dark_red(), timestamp=discord.utils.utcnow())
        embed.add_field(name="Utilisateur", value=f"{user} (`{user.id}`)", inline=True)
        embed.add_field(name="Modérateur",  value=f"{entry.user.mention} (`{entry.user.id}`)", inline=True)
        embed.add_field(name="Raison",      value=entry.reason or "—", inline=False)
        await log_chan.send(embed=embed)
        return

@bot.event
async def on_member_unban(guild, user):
    await asyncio.sleep(0.5)
    log_chan = bot.get_channel(MANUAL_LOG_CHANNEL_ID)
    if not log_chan:
        return
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.unban):
        if time.time() - entry.created_at.timestamp() > 5:
            return
        if entry.user.id == bot.user.id:
            return
        embed = discord.Embed(title="✅ Unban manuel", color=discord.Color.green(), timestamp=discord.utils.utcnow())
        embed.add_field(name="Utilisateur", value=f"{user} (`{user.id}`)", inline=True)
        embed.add_field(name="Modérateur",  value=f"{entry.user.mention} (`{entry.user.id}`)", inline=True)
        await log_chan.send(embed=embed)
        return

@bot.event
async def on_member_update(before, after):
    if in_quarantine(after.id) and before.roles != after.roles:
        await enforce_quarantine(before, after)

    muted_role   = after.guild.get_role(MUTED_ROLE_ID)
    was_muted    = muted_role in before.roles if muted_role else False
    is_muted_now = muted_role in after.roles  if muted_role else False
    timeout_changed = before.timed_out_until != after.timed_out_until

    if not (was_muted != is_muted_now or timeout_changed):
        return

    # Suit les ajouts/retraits manuels du rôle Muted (sauf quarantaine, qui retire tous les rôles)
    mute_key = f"{after.guild.id}:{after.id}"
    if is_muted_now and not was_muted and mute_key not in mutes_data:
        mutes_data[mute_key] = {"had_verified": any(r.id == ROLE_VERIFIED_ID for r in before.roles)}
        await store.sync("mutes")
    elif was_muted and not is_muted_now and mute_key in mutes_data and str(after.id) not in quarantined_users:
        mutes_data.pop(mute_key, None)
        tempmute_data.pop(mute_key, None)
        await store.sync("mutes", "tempmutes")

    await asyncio.sleep(0.5)
    log_chan = bot.get_channel(MANUAL_LOG_CHANNEL_ID)
    if not log_chan:
        return

    if was_muted != is_muted_now:
        async for entry in after.guild.audit_logs(limit=1, action=discord.AuditLogAction.member_role_update):
            if time.time() - entry.created_at.timestamp() > 5:
                break
            if entry.user.id == bot.user.id:
                break
            title = "🔇 Mute manuel" if is_muted_now else "🔊 Unmute manuel"
            color = discord.Color.orange() if is_muted_now else discord.Color.teal()
            embed = discord.Embed(title=title, color=color, timestamp=discord.utils.utcnow())
            embed.add_field(name="Utilisateur", value=f"{after.mention} (`{after.id}`)", inline=True)
            embed.add_field(name="Modérateur",  value=f"{entry.user.mention} (`{entry.user.id}`)", inline=True)
            await log_chan.send(embed=embed)
            break

    if timeout_changed and after.timed_out_until:
        async for entry in after.guild.audit_logs(limit=1, action=discord.AuditLogAction.member_update):
            if time.time() - entry.created_at.timestamp() > 5:
                break
            if entry.user.id == bot.user.id:
                break
            embed = discord.Embed(title="⏱️ Timeout manuel", color=discord.Color.orange(), timestamp=discord.utils.utcnow())
            embed.add_field(name="Utilisateur", value=f"{after.mention} (`{after.id}`)", inline=True)
            embed.add_field(name="Modérateur",  value=f"{entry.user.mention} (`{entry.user.id}`)", inline=True)
            embed.add_field(name="Expire le",   value=after.timed_out_until.strftime("%d/%m/%Y à %H:%M UTC"), inline=True)
            await log_chan.send(embed=embed)
            break
@bot.after_invoke
async def log_admin_action(ctx):
    """Trace automatiquement toutes les commandes admin/modo dans admin-actions-logs."""
    if not ctx.command or ctx.command.name not in LOGGED_ADMIN_COMMANDS:
        return
    if not ctx.guild:
        return

    log_chan = bot.get_channel(ADMIN_ACTIONS_LOG_CHANNEL_ID)
    if not log_chan:
        return

    full_msg = ctx.message.content
    if len(full_msg) > 800:
        full_msg = full_msg[:800] + "…"

    embed = discord.Embed(
        title="🛠️ Commande admin utilisée",
        color=discord.Color.blue(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Commande",   value=f"`{ctx.prefix}{ctx.command.name}`",              inline=True)
    embed.add_field(name="Utilisateur", value=f"{ctx.author.mention} (`{ctx.author.id}`)",    inline=True)
    embed.add_field(name="Salon",       value=ctx.channel.mention,                            inline=True)
    embed.add_field(name="Message complet", value=f"```{full_msg}```",                        inline=False)
    embed.set_footer(text=f"Serveur : {ctx.guild.name}")
    await log_chan.send(embed=embed)

# ==========================================
# COMMANDES
# ==========================================

@bot.command()
async def help(ctx):
    user = ctx.author

    blocked_role_ids = {MUTED_ROLE_ID, RAIDER_ROLE_ID, ROLE_UNVERIFIED_ID}
    user_role_ids = {r.id for r in user.roles}
    if user_role_ids & blocked_role_ids:
        return

    is_owner = (user.id == OWNER_ID)
    is_membre = (ROLE_VERIFIED_ID in user_role_ids)

    embed = discord.Embed(title="📜 Aide Botixirya", color=discord.Color.blue())

    embed.add_field(name="🛡️ Système", value=(
        f"**{COMMAND_PREFIX}ping** : Affiche la latence.\n"
        f"**{COMMAND_PREFIX}score** : Affiche le score actuel."
    ), inline=False)
    embed.add_field(name="🎮 Fun", value=(
        f"**{COMMAND_PREFIX}rps @user** : Pierre/Feuille/Ciseaux.\n"
        f"**{COMMAND_PREFIX}tictactoe @user** : Morpion interactif.\n"
        f"**{COMMAND_PREFIX}pendu** : Jeu du pendu.\n"
        f"**{COMMAND_PREFIX}slots** : Machine à sous (1 fois/{human_time(SLOTS_COOLDOWN)}).\n"
        f"**{COMMAND_PREFIX}roll [faces]** : Lance un dé à N faces.\n"
        f"**{COMMAND_PREFIX}coinflip** : Pile ou face.\n"
        f"**{COMMAND_PREFIX}8ball [question]** : La boule magique.\n"
        f"**{COMMAND_PREFIX}roulette** : 1/6 de te faire muter {human_time(ROULETTE_MUTE)}.\n"
        f"**{COMMAND_PREFIX}ship @user1 @user2** : Compatibilité entre deux membres.\n"
        f"**{COMMAND_PREFIX}howgay @user** : Gaymètre (pour rire)."
    ), inline=False)
    embed.add_field(name="📊 Rang & Activité", value=(
        f"**{COMMAND_PREFIX}rank (@user)** : Ton niveau et ta progression.\n"
        f"**{COMMAND_PREFIX}leaderboard** : Top 10 membres.\n"
        f"**{COMMAND_PREFIX}top3** : Podium d'activité du jour.\n"
        f"**{COMMAND_PREFIX}daily** : Récompense quotidienne (reset à minuit).\n"
        f"**{COMMAND_PREFIX}streak (@user)** : Streak de daily consécutifs."
    ), inline=False)
    embed.add_field(name="🎮 Roblox", value=(
        f"**{COMMAND_PREFIX}profile (@user / pseudo)** : Profil complet d'un membre (Roblox, niveau, invitations). Sans argument = ton propre profil.\n"
        f"**{COMMAND_PREFIX}unlink** : Délie ton compte Roblox et supprime ta liaison (tu perds le rôle Membre jusqu'à ta prochaine liaison)."
    ), inline=False)
    embed.add_field(name="💸 Donations", value=(
        f"**{COMMAND_PREFIX}RobuxLeaderBoard** : Affiche le topboard complet dans le salon courant.\n"
        f"**{COMMAND_PREFIX}RobuxDonatedProfile @user** : Profil de donation d'un membre (si dans le topboard)."
    ), inline=False)
    embed.add_field(name="📨 Invitations", value=(
        f"**{COMMAND_PREFIX}invites (@user)** : Ton nombre d'invitations et ton solde. Sans argument = toi-même.\n"
        f"**{COMMAND_PREFIX}inviteleaderboard** : Top 10 des inviteurs.\n"
        f"**{COMMAND_PREFIX}cashout [montant]** : Demande le paiement d'un montant (min. {INVITE_CASHOUT_MINIMUM} Robux)."
    ), inline=False)

    is_admin = ctx.author.guild_permissions.administrator or is_owner
    staff = discord.Embed(title="🛠️ Aide — Staff", color=discord.Color.dark_blue())
    if is_admin:
        staff.add_field(name="⚙️ Admin", value=(
            f"**{COMMAND_PREFIX}setcountchannel** : Définit le salon de comptage.\n"
            f"**{COMMAND_PREFIX}setscore [nb]** : Modifie manuellement le score.\n"
            f"**{COMMAND_PREFIX}lock / unlock** : Verrouille ou déverrouille le salon.\n"
            f"**{COMMAND_PREFIX}restore** : Recrée le salon actuel.\n"
            f"**{COMMAND_PREFIX}giveaway [min] [gagnants] [prix] [condition]** : Lance un giveaway.\n"
            f"**{COMMAND_PREFIX}TicketCreatingChannel [category_id] [logs_id] [Message] [InsideMessage] [channel_id]** : Point de création de tickets."
        ), inline=False)
        staff.add_field(name="🔨 Modération", value=(
            f"**{COMMAND_PREFIX}msgdel [nb] (@user)** : Supprime des messages.\n"
            f"**{COMMAND_PREFIX}ban @user [min] [raison]** : Bannit (0 = permanent).\n"
            f"**{COMMAND_PREFIX}tempban @user [durée] [raison]** : Ban temporaire.\n"
            f"  └ Durée : `10m` = 10 min · `2h` = 2 heures · `7d` = 7 jours\n"
            f"**{COMMAND_PREFIX}pardon @user** : Débannit.\n"
            f"**{COMMAND_PREFIX}kick @user [raison]** : Expulse.\n"
            f"**{COMMAND_PREFIX}mute @user [raison]** : Mute permanent.\n"
            f"**{COMMAND_PREFIX}tempmute @user [durée] [raison]** : Mute temporaire.\n"
            f"  └ Durée : `10m` = 10 min · `2h` = 2 heures · `7d` = 7 jours\n"
            f"**{COMMAND_PREFIX}unmute @user** : Unmute."
        ), inline=False)
        staff.add_field(name="⚠️ Warns", value=(
            f"**{COMMAND_PREFIX}warn @user [raison]** : Avertissement simple ({WARNS_PER_BIGWARN} = 1 big warn auto).\n"
            f"**{COMMAND_PREFIX}bigwarn @user [raison]** : Big warn direct (nécessite Ban Members).\n"
            f"**{COMMAND_PREFIX}warnings @user** : Voir l'historique des warns d'un membre.\n"
            f"**{COMMAND_PREFIX}unwarn @user** : Retire le dernier warn simple.\n"
            f"**{COMMAND_PREFIX}unbigwarn @user** : Retire le dernier big warn (ne défait pas la sanction).\n"
            f"  └ Big Warn 1 = mute {human_time(BIGWARN_MUTE_1)} · 2 = mute {human_time(BIGWARN_MUTE_2)} · 3 = ban {human_time(BIGWARN_BAN)} + reset du cycle."
        ), inline=False)

    if is_owner:
        staff.add_field(name="👑 Owner — Général", value=(
            f"**{COMMAND_PREFIX}kill** : Éteint le bot.\n"
            f"**{COMMAND_PREFIX}quarantine (@user)** : Met en quarantaine ; sans argument, affiche la liste.\n"
            f"**{COMMAND_PREFIX}safe @user** : Lève la quarantaine (la personne doit être sur le serveur) + whiteliste.\n"
            f"**{COMMAND_PREFIX}removesafe @user** : Remet sous surveillance anti-raid.\n"
            f"**{COMMAND_PREFIX}PermsConfig (@user)** : Panneau graphique (protections, limites, commandes, rôles, salons).\n"
            f"**{COMMAND_PREFIX}perms / config** : La même chose en texte.\n"
            f"**{COMMAND_PREFIX}raidmode (on/off) (min)** : Mode raid.\n"
            f"**{COMMAND_PREFIX}automod (on/test/off)** : Réglages de l'automod.\n"
            f"→ Restauration des rôles via bouton dans <#{ROLE_BACKUP_CHANNEL_ID}>."
        ), inline=False)
        staff.add_field(name="💰 Owner — Tableau de rémunération", value=(
            f"**{COMMAND_PREFIX}SetTableChannel** : Définit le salon d'affichage.\n"
            f"**{COMMAND_PREFIX}AddTableLine @user [valeur] [profession]** : Ajoute une ligne.\n"
            f"**{COMMAND_PREFIX}SetTableValue @user [valeur]** : Met à jour (TotalValue += valeur).\n"
            f"**{COMMAND_PREFIX}RemoveTableValue @user** : Retire un utilisateur.\n"
            f"**{COMMAND_PREFIX}GetTableUserValue @user (colonne)** : Affiche les données.\n"
            f"→ Colonnes : `value`, `total`, `profession`, `time`"
        ), inline=False)
        staff.add_field(name="💸 Owner — Donations", value=(
            f"**{COMMAND_PREFIX}RemoveTopBoardRobux [pseudo] [montant]** : Retire des Robux du total d'un donateur.\n"
            f"**{COMMAND_PREFIX}SetTotalRaised [montant]** : Définit le Total Raised (ex : `1250000`, `1.25M`)."
        ), inline=False)
        staff.add_field(name="📨 Owner — Invitations", value=(
            f"**{COMMAND_PREFIX}AdjustInviteBalance @user [montant] [raison]** : Ajuste le solde d'un membre (+/-).\n"
            f"**{COMMAND_PREFIX}ResetInviteFlag @user** : Permet à un ID de compter à nouveau comme nouvelle invitation.\n"
            f"→ Confirmation des paiements via bouton dans <#{INVITE_CASHOUT_CHANNEL_ID}>."
        ), inline=False)
        staff.add_field(name="🎮 Owner — Liaison Roblox manuelle", value=(
            f"**{COMMAND_PREFIX}ManualLink @user <pseudo_ou_id_roblox>**\n"
            f"→ Lie manuellement un compte Discord à un compte Roblox, sans passer par le flux "
            f"OAuth habituel (utile si la vérification automatique pose problème).\n"
            f"→ Accepte soit le **pseudo Roblox** (ex: `SuperJoueur123`), soit l'**ID numérique** "
            f"(ex: `123456789`) — le bot va chercher l'info correspondante via l'API Roblox.\n"
            f"→ Attribue automatiquement le rôle **Membre**, retire Non-vérifié / Roblox-lié si présents, "
            f"et journalise l'action dans <#{VERIF_HISTORY_LOG_CHANNEL_ID}>.\n"
            f"→ Un compte Roblox ne peut être lié qu'à un seul Discord à la fois : la commande refuse "
            f"si le compte Roblox est déjà lié ailleurs.\n"
            f"→ Exemple : `{COMMAND_PREFIX}ManualLink @Jean SuperJoueur123`"
        ), inline=False)
        staff.add_field(name="💾 Owner — Backup & Setup", value=(
            f"**{COMMAND_PREFIX}backup** : Copie le serveur principal → backup *(backup only)*.\n"
            f"**{COMMAND_PREFIX}COMMANDSON** : Active toutes les commandes sur le serveur backup.\n"
            f"**{COMMAND_PREFIX}status** : État du bot (base, copies, ventes, cookie).\n"
            f"**{COMMAND_PREFIX}TestError** : Teste l'envoi des rapports de bugs.\n"
            f"**{COMMAND_PREFIX}BackupNow** : Fait une copie tout de suite.\n"
            f"**{COMMAND_PREFIX}BackupList** : Liste des copies.\n"
            f"**{COMMAND_PREFIX}BackupRestore [numéro]** : Restaure une copie (avec confirmation).\n"
            f"**{COMMAND_PREFIX}setupverify** : Envoie le bouton du règlement.\n"
            f"**{COMMAND_PREFIX}setuprobloxverify** : Envoie le message de vérification Roblox dans le salon dédié."
        ), inline=False)

    await ctx.send(embed=embed)
    if staff.fields:
        await ctx.send(embed=staff)

# --- Système ---

@bot.command()
async def setupverify(ctx):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    chan = bot.get_channel(VERIFY_CHANNEL_ID)
    if not chan:
        return await ctx.send("❌ Salon du règlement introuvable.")

    embed = discord.Embed(
        title="📋 Rules",
        description="Read the rules, then click the button below to accept them.",
        color=discord.Color.green()
    )
    await chan.send(embed=embed, view=VerifyView())
    await ctx.send(f"✅ Bouton du règlement envoyé dans {chan.mention}.", delete_after=5)

@bot.command()
async def setuprobloxverify(ctx):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    chan = bot.get_channel(ROBLOX_VERIFY_CHANNEL_ID)
    if not chan:
        return await ctx.send("❌ Salon de vérification introuvable.")

    embed = discord.Embed(
        title="🎮 Roblox verification",
        description=(
            "To access the server, you need to link your Roblox account.\n\n"
            "Click the button below to start.\n"
            "You will be sent to the official Roblox website to approve the connection.\n\n"
            "When it's done, you automatically get the **Member** role. ✅\n"
            f"You can unlink at any time with `{COMMAND_PREFIX}unlink`."
        ),
        color=discord.Color.blurple()
    )
    await chan.send(embed=embed, view=RobloxVerifyView())
    await ctx.send(f"✅ Message de vérification envoyé dans {chan.mention}.", delete_after=5)

@bot.command()
async def ManualLink(ctx, user: discord.Member, *, roblox_identifier: str):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    if in_quarantine(user.id):
        return await ctx.send(f"❌ {user.mention} est en quarantaine : libère-le/la d'abord avec `{COMMAND_PREFIX}safe`.")

    async with ctx.typing():
        roblox_id, roblox_username = await resolve_roblox_user(roblox_identifier)

    if not roblox_id:
        return await ctx.send(
            f"❌ Impossible de trouver un compte Roblox correspondant à `{roblox_identifier}`.\n"
            f"Vérifie l'orthographe du pseudo, ou utilise directement l'ID numérique Roblox."
        )

    # Un compte Roblox ne peut être lié qu'à un seul membre Discord à la fois
    for uid, data in roblox_links.items():
        if data.get("roblox_id") == roblox_id and int(uid) != user.id:
            existing_member = ctx.guild.get_member(int(uid))
            existing_mention = existing_member.mention if existing_member else f"`{uid}`"
            return await ctx.send(
                f"❌ Le compte Roblox **{roblox_username}** (`{roblox_id}`) est déjà lié à {existing_mention}.\n"
                f"Un compte Roblox ne peut être lié qu'à un seul membre Discord à la fois."
            )

    linked_at = discord.utils.utcnow().strftime("%d/%m/%Y à %H:%M")
    roblox_links[str(user.id)] = {
        "roblox_id": roblox_id,
        "roblox_username": roblox_username,
        "linked_at": linked_at
    }
    await save_roblox_links()

    linked_role     = ctx.guild.get_role(ROLE_ROBLOX_LINKED_ID)
    verified_role   = ctx.guild.get_role(ROLE_VERIFIED_ID)
    unverified_role = ctx.guild.get_role(ROLE_UNVERIFIED_ID)

    try:
        if is_muted(user.id, ctx.guild.id):
            mutes_data[f"{ctx.guild.id}:{user.id}"]["had_verified"] = True   # rendu à la fin du mute
            await store.sync("mutes")
        elif verified_role:
            await user.add_roles(verified_role, reason=f"Liaison Roblox manuelle par {ctx.author}")
        if linked_role and linked_role in user.roles:
            await user.remove_roles(linked_role, reason="Liaison Roblox manuelle")
        if unverified_role and unverified_role in user.roles:
            await user.remove_roles(unverified_role, reason="Liaison Roblox manuelle")
    except Exception as e:
        return await ctx.send(
            f"⚠️ Liaison enregistrée (`{roblox_username}` → {user.mention}) mais erreur lors de "
            f"l'attribution des rôles : {e}"
        )

    verif_chan = bot.get_channel(VERIF_HISTORY_LOG_CHANNEL_ID)
    if verif_chan:
        embed = discord.Embed(
            title="🔧 Compte Roblox lié manuellement",
            color=discord.Color.blurple(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="Discord",   value=f"{user.mention} (`{user.id}`)", inline=True)
        embed.add_field(name="Roblox",    value=f"**{roblox_username}**",       inline=True)
        embed.add_field(name="Roblox ID", value=f"`{roblox_id}`",               inline=True)
        embed.add_field(name="Lié par",   value=ctx.author.mention,             inline=True)
        embed.add_field(
            name="Profil Roblox",
            value=f"[Voir sur Roblox](https://www.roblox.com/users/{roblox_id}/profile)",
            inline=True
        )
        await verif_chan.send(embed=embed)

    try:
        await user.send(
            f"✅ **Ton compte Roblox a été lié manuellement par un membre du staff.**\n"
            f"Roblox : **{roblox_username}**\n"
            f"Bienvenue dans notre communauté !"
        )
    except:
        pass

    await ctx.send(
        f"✅ {user.mention} a été lié manuellement au compte Roblox **{roblox_username}** (`{roblox_id}`).\n"
        f"Rôle Membre attribué."
    )


async def unlink_member(member: discord.Member, reason: str):
    """
    Supprime la liaison Roblox d'un membre, retire Membre et rend le rôle du salon de vérification
    pour qu'il puisse se relier. Retourne (liaison supprimée ou None, erreur de rôles ou None).
    """
    data = roblox_links.pop(str(member.id), None)
    if data is None:
        return None, None
    await save_roblox_links()       # en cas d'échec : retenté automatiquement

    guild = member.guild
    key = f"{guild.id}:{member.id}"
    if key in mutes_data:
        mutes_data[key]["had_verified"] = False   # pas de rôle Membre rendu à la fin du mute
        await store.sync("mutes")

    verified_role = guild.get_role(ROLE_VERIFIED_ID)
    linked_role   = guild.get_role(ROLE_ROBLOX_LINKED_ID)
    try:
        if verified_role and verified_role in member.roles:
            await member.remove_roles(verified_role, reason=reason)
        if linked_role and linked_role not in member.roles:
            await member.add_roles(linked_role, reason=reason)
    except Exception as e:
        return data, e
    return data, None


class UnlinkConfirmView(discord.ui.View):
    def __init__(self, author_id: int):
        super().__init__(timeout=60)
        self.author_id = author_id
        self.used = False
        self.message = None

    async def interaction_check(self, interaction):
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("❌ This button is not for you.", ephemeral=True)
            return False
        return True

    async def on_timeout(self):
        if self.message and not self.used:
            try:
                await self.message.edit(content="⌛ Cancelled (no answer). Nothing changed.", embed=None, view=None)
            except discord.HTTPException:
                pass

    @discord.ui.button(label="Unlink my account", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction, button):
        if self.used:
            return await interaction.response.send_message("⏳ Already in progress.", ephemeral=True)
        self.used = True
        self.stop()
        member = interaction.user
        if in_quarantine(member.id):
            return await interaction.response.edit_message(
                content="🔒 You are in quarantine: contact the server owner.", embed=None, view=None)

        data, role_error = await unlink_member(member, "Liaison Roblox supprimée par le membre (unlink)")
        if data is None:
            return await interaction.response.edit_message(
                content="ℹ️ No Roblox account is linked to your Discord account.", embed=None, view=None)
        username = data.get("roblox_username", "?")

        verif_chan = bot.get_channel(VERIF_HISTORY_LOG_CHANNEL_ID)
        if verif_chan:
            embed = discord.Embed(title="🔓 Compte Roblox délié", color=discord.Color.orange(),
                                  timestamp=discord.utils.utcnow())
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.add_field(name="Discord",   value=f"{member.mention} (`{member.id}`)", inline=True)
            embed.add_field(name="Roblox",    value=f"**{username}**",                   inline=True)
            embed.add_field(name="Roblox ID", value=f"`{data.get('roblox_id', '?')}`",  inline=True)
            embed.add_field(name="Par",       value="Le membre lui-même (`unlink`)",     inline=True)
            try:
                await verif_chan.send(embed=embed)
            except discord.HTTPException:
                pass

        if role_error is not None:
            await send_log(f"⚠️ <@{OWNER_ID}> **Unlink** : liaison de {member.mention} supprimée, mais rôles "
                           f"non modifiés (`{type(role_error).__name__}`). À corriger à la main.")
            return await interaction.response.edit_message(
                content=(f"🔓 Your Roblox account **{username}** has been unlinked and your link data was deleted.\n"
                         f"⚠️ I could not update your roles: the staff has been notified."),
                embed=None, view=None)

        await interaction.response.edit_message(
            content=(
                f"🔓 **Your Roblox account `{username}` has been unlinked.** Your link data was deleted.\n"
                f"You no longer have the **Member** role. To come back, go to <#{ROBLOX_VERIFY_CHANNEL_ID}> "
                f"and click \"Link my Roblox account 🎮\".\n"
                f"To also remove the app's access on Roblox: Roblox settings → authorized apps."
            ),
            embed=None, view=None)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction, button):
        self.used = True
        self.stop()
        await interaction.response.edit_message(content="✅ Cancelled, your account stays linked.", embed=None, view=None)


@bot.command()
async def unlink(ctx):
    """Délie son propre compte Roblox (avec confirmation)."""
    if not ctx.guild:
        return await ctx.send("❌ Use this command on the server.")
    if in_quarantine(ctx.author.id):
        return await ctx.send("🔒 You are in quarantine: contact the server owner.")
    data = roblox_links.get(str(ctx.author.id))
    if not data:
        return await ctx.send("ℹ️ No Roblox account is linked to your Discord account.")

    embed = discord.Embed(
        title="🔓 Unlink your Roblox account?",
        description=(
            f"Linked Roblox account: **{data.get('roblox_username', '?')}**\n\n"
            "If you confirm:\n"
            "• your Roblox link is **deleted** from our data;\n"
            "• you **lose the Member role** and access to the server;\n"
            f"• you can link again at any time from <#{ROBLOX_VERIFY_CHANNEL_ID}>.\n\n"
            "Your XP, invites and donations are kept."
        ),
        color=discord.Color.orange())
    view = UnlinkConfirmView(ctx.author.id)
    view.message = await ctx.send(embed=embed, view=view)

@bot.command()
async def kill(ctx):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    await ctx.send("💀 Extinction...")
    await asyncio.sleep(2)
    await bot.close()
    sys.exit()

@bot.command()
async def ping(ctx):
    await ctx.send(f"🏓 {round(bot.latency * 1000)}ms")

@bot.command()
async def score(ctx):
    await ctx.send(f"Score actuel : **{current_count}**")

@bot.command()
@staff_check(administrator=True)
async def setcountchannel(ctx):
    global active_counting_channel
    active_counting_channel = ctx.channel.id
    await save_counting()
    await ctx.send("✅ Salon de comptage défini.")

@bot.command()
@staff_check(administrator=True)
async def setscore(ctx, number: int):
    global current_count, last_user_id
    current_count = number
    last_user_id = None
    await save_counting()
    await ctx.send(f"✅ Score fixé à {number}.")

@bot.command()
@staff_check(administrator=True)
async def lock(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send("🔒 Salon verrouillé.")

@bot.command()
@staff_check(administrator=True)
async def unlock(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=True)
    await ctx.send("🔓 Salon déverrouillé.")

@bot.command()
@staff_check(administrator=True)
async def restore(ctx):
    new = await ctx.channel.clone()
    await ctx.channel.delete()
    await new.send("✨ Salon restauré.")
    await track_action(ctx.guild, ctx.author.id, "suppressions")

@bot.command()
@staff_check(administrator=True)
async def giveaway(ctx, *, args):
    m = re.findall(r'\[(.*?)\]', args)
    if len(m) < 4:
        return await ctx.send(
            f"❌ Format incorrect. Usage :\n"
            f"`{COMMAND_PREFIX}giveaway [minutes] [nb_gagnants] [prix] [condition]`"
        )
    try:
        minutes = int(m[0])
        winners_count = int(m[1])
    except ValueError:
        return await ctx.send("❌ `[minutes]` et `[nb_gagnants]` doivent être des nombres entiers.")

    prize = m[2]
    condition = m[3]
    end = time.time() + (minutes * 60)

    embed = discord.Embed(title="🎉 GIVEAWAY", color=discord.Color.gold())
    embed.add_field(name="Prix", value=prize, inline=False)
    embed.add_field(name="Condition", value=condition, inline=False)
    msg = await ctx.send(embed=embed, view=GiveawayView(bot))

    giveaway_data[str(msg.id)] = {
        "channel_id": ctx.channel.id,
        "prize": prize,
        "condition": condition,
        "winners_count": winners_count,
        "end_time": end,
        "participants": [],
        "ended": False
    }
    await save_giveaways()

# --- Modération ---

@bot.command()
@staff_check(manage_messages=True)
async def msgdel(ctx, number: int, user: discord.Member = None):
    await ctx.message.delete()

    to_delete = []
    async for msg in ctx.channel.history(limit=500):
        if user is None or msg.author == user:
            to_delete.append(msg)
        if len(to_delete) >= number:
            break

    now = discord.utils.utcnow()
    recent = [m for m in to_delete if (now - m.created_at).total_seconds() < 1209600]
    old = [m for m in to_delete if (now - m.created_at).total_seconds() >= 1209600]

    for i in range(0, len(recent), 100):
        try:
            await ctx.channel.delete_messages(recent[i:i+100])
        except:
            pass

    for m in old:
        try:
            await m.delete()
            await asyncio.sleep(0.7)
        except:
            pass

    mention = f" de {user.mention}" if user else ""
    confirm = await ctx.send(f"🗑️ {len(to_delete)} message(s){mention} supprimé(s).")
    await asyncio.sleep(4)
    await confirm.delete()

@bot.command()
@staff_check(ban_members=True)
async def ban(ctx, user: discord.Member, duration: int, *, reason: str = "Aucune raison fournie"):
    end_time = time.time() + duration * 60 if duration > 0 else None

    try:
        await user.ban(reason=reason)
    except Exception as e:
        return await ctx.send(f"❌ Erreur : {e}")

    key = f"{ctx.guild.id}:{user.id}"
    bans_data[key] = {
        "user_id": user.id,
        "guild_id": ctx.guild.id,
        "reason": reason,
        "end_time": end_time,
        "moderator": ctx.author.id
    }
    await save_bans()

    duration_str = f"{duration} minute(s)" if duration > 0 else "permanent"
    log_chan = bot.get_channel(BAN_LOG_CHANNEL_ID)
    if log_chan:
        await log_chan.send(
            f"🔨 **Ban** : {user} (`{user.id}`)\n"
            f"👮 Par : {ctx.author.mention}\n"
            f"⏱️ Durée : {duration_str}\n"
            f"📝 Raison : {reason}"
        )
    await ctx.send(f"🔨 {user.mention} banni ({duration_str}). Raison : {reason}")
    await track_action(ctx.guild, ctx.author.id, "sanctions")

@bot.command()
@staff_check(ban_members=True)
async def tempban(ctx, user: discord.Member, duration: str, *, reason: str = "Aucune raison fournie"):
    """
    Ban temporaire.
    Durée : 10m (minutes) · 2h (heures) · 7d (jours)
    Exemple : <aav>tempban @user 2h Spam
    """
    seconds = parse_duration(duration)
    if seconds is None:
        return await ctx.send(
            f"❌ Format de durée invalide.\n"
            f"Utilise : `{COMMAND_PREFIX}tempban @user <durée> [raison]`\n"
            f"Exemples : `10m` · `2h` · `7d`"
        )

    duration_str = format_duration(seconds)
    end_time     = time.time() + seconds

    try:
        await user.ban(reason=f"[TempBan {duration_str}] {reason}")
    except Exception as e:
        return await ctx.send(f"❌ Erreur lors du ban : {e}")

    key = f"{ctx.guild.id}:{user.id}"
    tempban_data[key] = {
        "user_id":      user.id,
        "guild_id":     ctx.guild.id,
        "end_time":     end_time,
        "reason":       reason,
        "moderator_id": ctx.author.id,
        "username":     str(user)
    }
    await save_tempbans()

    log_chan = bot.get_channel(TEMPBAN_LOG_CHANNEL_ID)
    if log_chan:
        from datetime import datetime, timezone
        expire_str = datetime.fromtimestamp(end_time, tz=timezone.utc).strftime("%d/%m/%Y à %H:%M UTC")
        embed = discord.Embed(title="🔨 TempBan", color=discord.Color.red())
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="👤 Utilisateur",  value=f"{user} (`{user.id}`)",  inline=True)
        embed.add_field(name="⏱️ Durée",        value=f"**{duration_str}**",    inline=True)
        embed.add_field(name="📅 Expire le",    value=expire_str,               inline=True)
        embed.add_field(name="👮 Modérateur",   value=ctx.author.mention,       inline=True)
        embed.add_field(name="📝 Raison",       value=reason,                   inline=False)
        await log_chan.send(embed=embed)

    await ctx.send(
        f"🔨 **{user}** a été banni temporairement pour **{duration_str}**.\n"
        f"📝 Raison : {reason}"
    )
    await track_action(ctx.guild, ctx.author.id, "sanctions")

@bot.command()
@staff_check(ban_members=True)
async def pardon(ctx, user: discord.User):
    try:
        await ctx.guild.unban(user, reason=f"Pardonné par {ctx.author}")
    except Exception as e:
        return await ctx.send(f"❌ Erreur : {e}")

    key = f"{ctx.guild.id}:{user.id}"
    if key in bans_data:
        del bans_data[key]
        await save_bans()

    # Retire aussi du tempban si présent
    if key in tempban_data:
        del tempban_data[key]
        await save_tempbans()

    log_chan = bot.get_channel(BAN_LOG_CHANNEL_ID)
    if log_chan:
        await log_chan.send(f"✅ **Unban** : {user} (`{user.id}`) pardonné par {ctx.author.mention}")
    await ctx.send(f"✅ {user} a été débanni.")

@bot.command()
@staff_check(kick_members=True)
async def kick(ctx, user: discord.Member, *, reason: str = "Aucune raison fournie"):
    try:
        await user.kick(reason=reason)
    except Exception as e:
        return await ctx.send(f"❌ Erreur : {e}")

    log_chan = bot.get_channel(KICK_LOG_CHANNEL_ID)
    if log_chan:
        await log_chan.send(
            f"👢 **Kick** : {user} (`{user.id}`)\n"
            f"👮 Par : {ctx.author.mention}\n"
            f"📝 Raison : {reason}"
        )
    await ctx.send(f"👢 {user.mention} expulsé. Raison : {reason}")
    await track_action(ctx.guild, ctx.author.id, "sanctions")

@bot.command()
@staff_check(manage_roles=True)
async def mute(ctx, user: discord.Member, *, reason: str = "Aucune raison fournie"):
    muted_role = ctx.guild.get_role(MUTED_ROLE_ID)

    if not muted_role:
        return await ctx.send("❌ Rôle Muted introuvable.")

    try:
        await apply_mute(user, reason)
    except Exception as e:
        return await ctx.send(f"❌ Erreur : {e}")

    # Un mute permanent remplace un éventuel mute temporaire
    if tempmute_data.pop(f"{ctx.guild.id}:{user.id}", None):
        await save_tempmutes()

    log_chan = bot.get_channel(MUTE_LOG_CHANNEL_ID)
    if log_chan:
        await log_chan.send(
            f"🔇 **Mute** : {user} (`{user.id}`)\n"
            f"👮 Par : {ctx.author.mention}\n"
            f"📝 Raison : {reason}"
        )
    await ctx.send(f"🔇 {user.mention} mute. Raison : {reason}")

@bot.command()
@staff_check(manage_roles=True)
async def tempmute(ctx, user: discord.Member, duration: str, *, reason: str = "Aucune raison fournie"):
    """
    Mute temporaire.
    Durée : 10m (minutes) · 2h (heures) · 7d (jours)
    Exemple : <aav>tempmute @user 30m Spam vocal
    """
    seconds = parse_duration(duration)
    if seconds is None:
        return await ctx.send(
            f"❌ Format de durée invalide.\n"
            f"Utilise : `{COMMAND_PREFIX}tempmute @user <durée> [raison]`\n"
            f"Exemples : `10m` · `2h` · `7d`"
        )

    muted_role   = ctx.guild.get_role(MUTED_ROLE_ID)

    if not muted_role:
        return await ctx.send("❌ Rôle Muted introuvable.")

    duration_str = format_duration(seconds)
    end_time     = time.time() + seconds

    try:
        await apply_mute(user, f"[TempMute {duration_str}] {reason}")
    except Exception as e:
        return await ctx.send(f"❌ Erreur lors du mute : {e}")

    key = f"{ctx.guild.id}:{user.id}"
    tempmute_data[key] = {
        "user_id":      user.id,
        "guild_id":     ctx.guild.id,
        "end_time":     end_time,
        "reason":       reason,
        "moderator_id": ctx.author.id,
        "username":     str(user)
    }
    await save_tempmutes()

    log_chan = bot.get_channel(TEMPMUTE_LOG_CHANNEL_ID)
    if log_chan:
        from datetime import datetime, timezone
        expire_str = datetime.fromtimestamp(end_time, tz=timezone.utc).strftime("%d/%m/%Y à %H:%M UTC")
        embed = discord.Embed(title="🔇 TempMute", color=discord.Color.orange())
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="👤 Utilisateur",  value=f"{user.mention} (`{user.id}`)", inline=True)
        embed.add_field(name="⏱️ Durée",        value=f"**{duration_str}**",           inline=True)
        embed.add_field(name="📅 Expire le",    value=expire_str,                      inline=True)
        embed.add_field(name="👮 Modérateur",   value=ctx.author.mention,              inline=True)
        embed.add_field(name="📝 Raison",       value=reason,                          inline=False)
        await log_chan.send(embed=embed)

    await ctx.send(
        f"🔇 **{user}** a été muté temporairement pour **{duration_str}**.\n"
        f"📝 Raison : {reason}"
    )

@bot.command()
@staff_check(manage_roles=True)
async def unmute(ctx, user: discord.Member):
    muted_role = ctx.guild.get_role(MUTED_ROLE_ID)

    if not muted_role:
        return await ctx.send("❌ Rôle Muted introuvable.")

    try:
        await lift_mute(user, f"Unmute par {ctx.author}")
    except Exception as e:
        return await ctx.send(f"❌ Erreur : {e}")

    await ctx.send(f"🔊 {user.mention} unmute.")

@bot.command()
async def safe(ctx, user: discord.User):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    try:
        member = await ctx.guild.fetch_member(user.id)
    except discord.NotFound:
        kept = " Ses rôles restent sauvegardés : réessaie quand il/elle sera revenu(e)." if in_quarantine(user.id) else ""
        return await ctx.send(f"❌ {user.mention} n'est pas sur le serveur.{kept}")

    if in_quarantine(user.id) or any(r.id == RAIDER_ROLE_ID for r in member.roles):
        async with ctx.typing():
            done, text = await release_quarantine(ctx.guild, user.id, f"{COMMAND_PREFIX}safe par {ctx.author}")
        await ctx.send(text)
        if not done:
            return
    safe_users.add(user.id)
    await store.sync("safe_users")
    await ctx.send(f"🛡️ {user.mention} est dans la liste blanche : l'anti-raid et l'automod l'ignorent.")
    await send_log(f"🛡️ **Safe** : {user.mention} whitelisté par {ctx.author.mention}")

@bot.command()
async def removesafe(ctx, user: discord.User):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    if user.id in safe_users:
        safe_users.discard(user.id)
        await store.sync("safe_users")
        await ctx.send(f"🔍 {user.mention} est à nouveau sous surveillance anti-raid.")
    else:
        await ctx.send(f"ℹ️ {user.mention} n'était pas dans la liste blanche.")

    await send_log(f"🔍 **RemoveSafe** : {user.mention} remis sous surveillance par {ctx.author.mention}")

# --- Tickets ---

@bot.command()
@staff_check(administrator=True)
async def TicketCreatingChannel(ctx, *, args):
    m = re.findall(r'\[(.*?)\]', args)
    if len(m) < 5:
        return await ctx.send(
            f"❌ Format incorrect. Usage :\n"
            f"`{COMMAND_PREFIX}TicketCreatingChannel [category_id] [logs_id] [Message du salon] [Message du ticket] [channel_id]`"
        )

    try:
        category_id = int(m[0])
        logs_channel_id = int(m[1])
        channel_message = m[2]
        inside_ticket_message = m[3]
        actual_channel_id = int(m[4])
    except ValueError:
        return await ctx.send("❌ Les IDs doivent être des nombres entiers.")

    category = ctx.guild.get_channel(category_id)
    if not category or not isinstance(category, discord.CategoryChannel):
        return await ctx.send(f"❌ Catégorie introuvable avec l'ID `{category_id}`.")

    actual_channel = ctx.guild.get_channel(actual_channel_id)
    if not actual_channel:
        return await ctx.send(f"❌ Salon introuvable avec l'ID `{actual_channel_id}`.")

    logs_channel = ctx.guild.get_channel(logs_channel_id)
    if not logs_channel:
        return await ctx.send(f"❌ Salon de logs introuvable avec l'ID `{logs_channel_id}`.")

    ticket_id = str(uuid.uuid4())

    config = {
        "ticket_id": ticket_id,
        "actual_channel_id": actual_channel_id,
        "category_id": category_id,
        "logs_channel_id": logs_channel_id,
        "channel_message": channel_message,
        "inside_ticket_message": inside_ticket_message
    }
    ticket_configs[ticket_id] = config
    await save_ticket_configs()

    view = TicketCreateView(ticket_id)
    bot.add_view(view)

    embed = discord.Embed(description=channel_message, color=discord.Color.blurple())
    embed.set_footer(text=f"Système de ticket — ID : {ticket_id[:8]}")
    await actual_channel.send(embed=embed, view=view)

    await ctx.send(
        f"✅ Système de tickets configuré dans {actual_channel.mention}.\n"
        f"Catégorie : `{category.name}` | Logs : {logs_channel.mention}\n"
        f"🆔 ID du ticket : `{ticket_id[:8]}`"
    )

# ==========================================
# COMMANDES TABLEAU DE RÉMUNÉRATION
# ==========================================

@bot.command()
async def SetTableChannel(ctx):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    global table_channel_id, table_message_id
    table_channel_id = ctx.channel.id
    table_message_id = None
    await save_table()
    await refresh_table_message(ctx.guild)
    await ctx.send(f"✅ Salon du tableau défini sur {ctx.channel.mention}.")

@bot.command()
async def AddTableLine(ctx, user: discord.Member, value: float, *, profession: str):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    from datetime import datetime, timezone
    uid = str(user.id)
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M")

    if uid in table_data:
        return await ctx.send(
            f"❌ {user.mention} est déjà dans le tableau. "
            f"Utilisez `{COMMAND_PREFIX}SetTableValue` pour modifier sa valeur."
        )

    table_data[uid] = {
        "profession": profession,
        "value": value,
        "total_value": value,
        "last_modified": now
    }
    await save_table()
    await refresh_table_message(ctx.guild)
    await ctx.send(f"✅ {user.mention} ajouté. Valeur : `{value}` | Total : `{value}` | Profession : `{profession}`")

@bot.command()
async def SetTableValue(ctx, user: discord.Member, value: float):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    from datetime import datetime, timezone
    uid = str(user.id)
    if uid not in table_data:
        return await ctx.send(
            f"❌ {user.mention} n'est pas dans le tableau. "
            f"Utilisez `{COMMAND_PREFIX}AddTableLine` pour l'ajouter."
        )

    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M")
    old_total = table_data[uid]["total_value"]
    table_data[uid]["value"] = value
    table_data[uid]["total_value"] = round(old_total + value, 2)
    table_data[uid]["last_modified"] = now

    await save_table()
    await refresh_table_message(ctx.guild)
    await ctx.send(
        f"✅ Valeur mise à jour pour {user.mention}.\n"
        f"Nouvelle valeur : `{value}` | Nouveau total : `{table_data[uid]['total_value']}`"
    )

@bot.command()
async def RemoveTableValue(ctx, user: discord.Member):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    uid = str(user.id)
    if uid not in table_data:
        return await ctx.send(f"❌ {user.mention} n'est pas dans le tableau.")

    del table_data[uid]
    await save_table()
    await refresh_table_message(ctx.guild)
    await ctx.send(f"✅ {user.mention} retiré du tableau.")

@bot.command()
async def GetTableUserValue(ctx, user: discord.Member, column: str = None):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    uid = str(user.id)
    if uid not in table_data:
        return await ctx.send(f"❌ {user.mention} n'est pas dans le tableau.")

    entry = table_data[uid]

    if column is None:
        embed = discord.Embed(title=f"📋 Données de {user.display_name}", color=discord.Color.gold())
        embed.add_field(name="Profession", value=entry.get("profession", "—"), inline=True)
        embed.add_field(name="Valeur actuelle", value=str(entry.get("value", 0)), inline=True)
        embed.add_field(name="Total cumulé", value=str(entry.get("total_value", 0)), inline=True)
        embed.add_field(name="Dernière màj", value=entry.get("last_modified", "—"), inline=True)
        embed.set_thumbnail(url=user.display_avatar.url)
        await ctx.send(embed=embed)
    else:
        col_map = {
            "value": ("Valeur actuelle", str(entry.get("value", 0))),
            "total": ("Total cumulé", str(entry.get("total_value", 0))),
            "profession": ("Profession", entry.get("profession", "—")),
            "time": ("Dernière màj", entry.get("last_modified", "—"))
        }
        col = column.lower()
        if col not in col_map:
            return await ctx.send("❌ Colonnes disponibles : `value`, `total`, `profession`, `time`")
        label, val = col_map[col]
        await ctx.send(f"📋 **{user.display_name}** — {label} : `{val}`")

# ==========================================
# COMMANDES ROBLOX & DONATIONS
# ==========================================

@bot.command()
async def profile(ctx, *, user_input: str = None):
    target_member = None

    if user_input is None:
        target_member = ctx.author
    else:
        try:
            converter = commands.MemberConverter()
            target_member = await converter.convert(ctx, user_input)
        except:
            user_lower = user_input.lower()
            for m in ctx.guild.members:
                if m.display_name.lower() == user_lower or m.name.lower() == user_lower:
                    target_member = m
                    break

    if not target_member:
        return await ctx.send(f"❌ Membre `{user_input}` introuvable.")

    uid = str(target_member.id)
    link_data = roblox_links.get(uid)

    embed = discord.Embed(
        title=f"📋 Profil de {target_member.display_name}",
        color=discord.Color.blurple()
    )
    embed.set_thumbnail(url=target_member.display_avatar.url)

    # --- Roblox ---
    if link_data:
        roblox_username = link_data.get("roblox_username", "Inconnu")
        roblox_id       = link_data.get("roblox_id", "?")
        linked_at       = link_data.get("linked_at", "Inconnu")
        embed.add_field(name="🎮 Pseudo Roblox", value=f"**{roblox_username}**", inline=True)
        embed.add_field(name="🆔 Roblox ID",     value=f"`{roblox_id}`",        inline=True)
        embed.add_field(name="📅 Lié le",        value=linked_at,               inline=True)
        embed.add_field(
            name="🔗 Profil Roblox",
            value=f"[Voir sur Roblox](https://www.roblox.com/users/{roblox_id}/profile)",
            inline=False
        )
    else:
        embed.add_field(name="🎮 Roblox", value="❌ Compte Roblox non lié.", inline=False)

    # --- Niveau / XP ---
    xp_entry = xp_data.get(uid, {"xp": 0, "level": 0})
    level = get_level(xp_entry.get("xp", 0))
    embed.add_field(
        name="📊 Niveau",
        value=f"**{level}** ({xp_entry.get('xp', 0):,} XP)".replace(",", " "),
        inline=True
    )

    # --- Invitations ---
    invite_entry = invite_data.get("balances", {}).get(uid, {"count": 0, "balance": 0, "total_earned": 0})
    embed.add_field(
        name="📨 Invitations",
        value=f"**{invite_entry.get('count', 0)}** validée(s)",
        inline=True
    )
    balance = invite_entry.get("balance", 0)
    cashable = "✅ Cashable" if balance >= INVITE_CASHOUT_MINIMUM else f"(min. {INVITE_CASHOUT_MINIMUM} Robux)"
    embed.add_field(
        name="💸 Robux à cash out",
        value=f"**{balance}** Robux {cashable}",
        inline=True
    )

    embed.set_footer(text="Liaison OAuth Roblox officielle ✅" if link_data else "Compte Roblox non lié — <aav>setuprobloxverify pour se lier")
    await ctx.send(embed=embed)

@bot.command()
async def SetTotalRaised(ctx, *, amount: str):
    global total_raised
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    value = parse_robux(amount)
    if value is None:
        return await ctx.send(
            f"❌ Montant invalide. Exemples : `{COMMAND_PREFIX}SetTotalRaised 1250000` · `12.5K` · `1.25M`"
        )

    old = total_raised
    total_raised = value
    if not await store.sync("state"):
        total_raised += old - value     # garde un achat éventuellement arrivé entre-temps
        return await ctx.send("⚠️ Base de données indisponible : total inchangé, réessaie plus tard.")

    await ctx.send(
        f"✅ Total Raised : **{old:,}** → **{value:,}** Robux.\n".replace(",", " ") +
        "Les prochaines ventes s'y ajouteront. Le salon vocal sera mis à jour sous 10 minutes environ."
    )

@bot.command()
async def RobuxLeaderBoard(ctx):
    embed = build_scoreboard_embed()
    await ctx.send(embed=embed)

@bot.command()
async def RemoveTopBoardRobux(ctx, username: str, amount: int):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    if amount <= 0:
        return await ctx.send("❌ Le montant doit être supérieur à 0.")

    target_uid = None
    for uid, entry in donations_data.items():
        if entry.get("username", "").lower() == username.lower():
            target_uid = uid
            break

    if not target_uid:
        return await ctx.send(f"❌ Aucun donateur nommé `{username}` dans le topboard.")

    old_total = donations_data[target_uid]["total"]
    new_total = max(0, old_total - amount)
    donations_data[target_uid]["total"] = new_total

    await save_donations()
    await refresh_scoreboard()

    embed = discord.Embed(title="✂️ Robux retirés du Topboard", color=discord.Color.orange())
    embed.add_field(name="Joueur Roblox", value=f"**{username}**", inline=True)
    embed.add_field(name="Retiré", value=f"**{amount:,}** Robux".replace(",", " "), inline=True)
    embed.add_field(name="", value="", inline=True)
    embed.add_field(name="Ancien total", value=f"**{old_total:,}** Robux".replace(",", " "), inline=True)
    embed.add_field(name="Nouveau total", value=f"**{new_total:,}** Robux".replace(",", " "), inline=True)
    embed.set_footer(text=f"Modifié par {ctx.author.display_name}")
    await ctx.send(embed=embed)

@bot.command()
async def RobuxDonatedProfile(ctx, *, user_input: str = None):
    if user_input is None:
        uid = None
        for donor_uid, entry in donations_data.items():
            if entry.get("username", "").lower() == ctx.author.display_name.lower() or entry.get("username", "").lower() == ctx.author.name.lower():
                uid = donor_uid
                break
        display_name = ctx.author.display_name
        avatar_url = ctx.author.display_avatar.url
    else:
        uid = None
        avatar_url = None
        display_name = user_input
        try:
            converter = commands.MemberConverter()
            member = await converter.convert(ctx, user_input)
            for donor_uid, entry in donations_data.items():
                if entry.get("username", "").lower() == member.display_name.lower() or entry.get("username", "").lower() == member.name.lower():
                    uid = donor_uid
                    break
            display_name = member.display_name
            avatar_url = member.display_avatar.url
        except:
            for donor_uid, entry in donations_data.items():
                if entry.get("username", "").lower() == user_input.lower():
                    uid = donor_uid
                    display_name = entry.get("username", user_input)
                    break

    if not uid or uid not in donations_data:
        return await reply_error(ctx, "ℹ️ Aucune donation trouvée pour ce membre.")

    entry = donations_data[uid]
    total = entry.get("total", 0)
    roblox_username = entry.get("username", display_name)

    sorted_donors = sorted(donations_data.items(), key=lambda x: x[1].get("total", 0), reverse=True)
    rank = next((i + 1 for i, (u, _) in enumerate(sorted_donors) if u == uid), "?")

    if rank == 1:
        medal = "🥇"
    elif rank == 2:
        medal = "🥈"
    elif rank == 3:
        medal = "🥉"
    elif isinstance(rank, int) and rank <= 10:
        medal = "🏅"
    else:
        medal = "💸"

    grand_total = sum(e.get("total", 0) for e in donations_data.values())
    percentage = round((total / grand_total) * 100, 1) if grand_total > 0 else 0

    bar_length = 20
    filled = int(bar_length * percentage / 100)
    bar = "█" * filled + "░" * (bar_length - filled)

    embed = discord.Embed(title=f"{medal} Profil Donation — {roblox_username}", color=discord.Color.gold())
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.add_field(name="💰 Total donné",   value=f"**{total:,}** Robux".replace(",", " "), inline=True)
    embed.add_field(name="🏆 Rang",          value=f"**#{rank}** sur {len(donations_data)}",  inline=True)
    embed.add_field(
        name="📊 Contribution",
        value=f"`{bar}` **{percentage}%**\ndu total des donations",
        inline=False
    )
    embed.set_footer(text="💝 Merci pour ton soutien à Aavixyria !")
    await ctx.send(embed=embed)

# ==========================================
# COMMANDES — SYSTÈME D'INVITATIONS
# ==========================================

@bot.command()
async def invites(ctx, member: discord.Member = None):
    target = member or ctx.author
    uid = str(target.id)
    entry = invite_data.get("balances", {}).get(uid, {"count": 0, "balance": 0, "total_earned": 0})

    embed = discord.Embed(title=f"📨 Invitations de {target.display_name}", color=discord.Color.blurple())
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.add_field(name="Invitations valides", value=f"**{entry.get('count', 0)}**", inline=True)
    embed.add_field(name="Solde actuel",        value=f"**{entry.get('balance', 0)}** Robux", inline=True)
    embed.add_field(name="Total gagné (historique)", value=f"**{entry.get('total_earned', 0)}** Robux", inline=True)
    embed.set_footer(text=f"Minimum pour cash out : {INVITE_CASHOUT_MINIMUM} Robux")
    await ctx.send(embed=embed)

@bot.command()
async def inviteleaderboard(ctx):
    balances = invite_data.get("balances", {})
    sorted_inviters = sorted(balances.items(), key=lambda x: x[1].get("count", 0), reverse=True)[:10]

    if not sorted_inviters:
        return await ctx.send("Aucune invitation enregistrée pour le moment.")

    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, (uid, entry) in enumerate(sorted_inviters):
        member = ctx.guild.get_member(int(uid))
        name = member.display_name if member else f"ID:{uid}"
        medal = medals[i] if i < 3 else f"`#{i+1}`"
        lines.append(
            f"{medal} **{name}** — {entry.get('count', 0)} invitation(s) · "
            f"{entry.get('balance', 0)} Robux en solde"
        )

    embed = discord.Embed(title="🏆 Leaderboard des invitations", color=discord.Color.gold())
    embed.description = "\n".join(lines)
    await ctx.send(embed=embed)

@bot.command()
async def cashout(ctx, amount: int):
    uid = str(ctx.author.id)
    balances = invite_data.setdefault("balances", {})
    entry = balances.get(uid, {"count": 0, "balance": 0, "total_earned": 0})
    current_balance = entry.get("balance", 0)

    if amount < INVITE_CASHOUT_MINIMUM:
        return await ctx.send(f"❌ Le montant minimum pour un cashout est de **{INVITE_CASHOUT_MINIMUM} Robux**.")
    if amount > current_balance:
        return await ctx.send(f"❌ Solde insuffisant. Ton solde actuel est de **{current_balance} Robux**.")

    entry["balance"] = current_balance - amount
    balances[uid] = entry

    request_id = str(uuid.uuid4())
    cashouts = invite_data.setdefault("cashouts", {})
    cashouts[request_id] = {
        "user_id": ctx.author.id,
        "username": str(ctx.author),
        "amount": amount,
        "status": "pending",
        "requested_at": discord.utils.utcnow().strftime("%d/%m/%Y à %H:%M UTC"),
        "paid_by": None,
        "paid_at": None
    }
    if not await save_invite_data():
        # Rien n'est débité ni envoyé si l'enregistrement échoue
        entry["balance"] = entry.get("balance", 0) + amount
        cashouts.pop(request_id, None)
        return await ctx.send("⚠️ Base de données indisponible : ta demande n'a pas été prise en compte, réessaie plus tard.")

    chan = bot.get_channel(INVITE_CASHOUT_CHANNEL_ID)
    if chan:
        embed = discord.Embed(title="💸 Demande de cashout", color=discord.Color.orange())
        embed.set_thumbnail(url=ctx.author.display_avatar.url)
        embed.add_field(name="Utilisateur", value=f"{ctx.author.mention} (`{ctx.author}`)", inline=True)
        embed.add_field(name="Montant",     value=f"**{amount}** Robux",                    inline=True)
        embed.add_field(name="Statut",      value="⏳ En attente de paiement",               inline=False)
        embed.set_footer(text=f"ID de la demande : {request_id[:8]}")
        await chan.send(embed=embed, view=ConfirmPaymentView(request_id))
        await ctx.send(
            f"✅ Demande de cashout de **{amount} Robux** envoyée dans {chan.mention}.\n"
            f"Solde restant : **{entry['balance']} Robux**."
        )
    else:
        await ctx.send("⚠️ Salon de cashout introuvable, mais la demande a été enregistrée.")

@bot.command()
async def AdjustInviteBalance(ctx, user: discord.Member, amount: int, *, reason: str = "Aucune raison fournie"):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    uid = str(user.id)
    balances = invite_data.setdefault("balances", {})
    entry = balances.get(uid, {"count": 0, "balance": 0, "total_earned": 0})
    entry["balance"] = max(0, entry.get("balance", 0) + amount)
    if amount > 0:
        entry["total_earned"] = entry.get("total_earned", 0) + amount
    balances[uid] = entry
    await save_invite_data()

    sign = "+" if amount >= 0 else ""
    await ctx.send(
        f"✅ Solde de {user.mention} ajusté de **{sign}{amount} Robux**.\n"
        f"Nouveau solde : **{entry['balance']} Robux**\n"
        f"Raison : {reason}"
    )

@bot.command()
async def ResetInviteFlag(ctx, user: discord.Member):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")

    uid = str(user.id)
    if uid in already_invited_ids:
        already_invited_ids.discard(uid)
        await save_already_invited()
        await ctx.send(
            f"✅ {user.mention} peut de nouveau être compté comme une nouvelle invitation "
            f"s'il rejoint le serveur à l'avenir."
        )
    else:
        await ctx.send(f"ℹ️ {user.mention} n'était pas dans la liste des membres déjà invités.")

# ==========================================
# COMMANDES — SYSTÈME DE WARNS / BIG WARNS
# ==========================================

@bot.command()
@staff_check(kick_members=True)
async def warn(ctx, user: discord.Member, *, reason: str = "Aucune raison fournie"):
    key = f"{ctx.guild.id}:{user.id}"
    entry = warn_data.get(key, {"warns": 0, "last_warn_at": 0, "big_warns": 0, "last_bigwarn_at": 0, "history": []})

    now = time.time()
    now_str = discord.utils.utcnow().strftime("%d/%m/%Y à %H:%M UTC")
    entry["warns"] = entry.get("warns", 0) + 1
    entry["last_warn_at"] = now
    entry.setdefault("history", []).append({
        "type": "warn", "reason": reason, "moderator_id": ctx.author.id, "at": now_str
    })

    escalated = False
    sanction_text = None
    if entry["warns"] >= WARNS_PER_BIGWARN:
        entry["warns"] -= WARNS_PER_BIGWARN
        entry["big_warns"] = entry.get("big_warns", 0) + 1
        entry["last_bigwarn_at"] = now
        entry["history"].append({
            "type": "bigwarn", "reason": f"Escalade automatique ({WARNS_PER_BIGWARN} warns) — {reason}",
            "moderator_id": ctx.author.id, "at": now_str
        })
        escalated = True

    warn_data[key] = entry
    await save_warn_data()

    if escalated:
        sanction_text = await apply_bigwarn_sanction(user, entry["big_warns"], reason, ctx.author)

    log_chan = bot.get_channel(WARN_DISPLAY_CHANNEL_ID)
    if log_chan:
        embed = discord.Embed(title="⚠️ Warn", color=discord.Color.orange() if escalated else discord.Color.yellow())
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="Utilisateur",   value=f"{user.mention} (`{user.id}`)", inline=True)
        embed.add_field(name="Modérateur",    value=ctx.author.mention,              inline=True)
        embed.add_field(name="Warns simples", value=f"{entry['warns']}/{WARNS_PER_BIGWARN}", inline=True)
        embed.add_field(name="Big warns",     value=f"{entry.get('big_warns', 0)}/3",        inline=True)
        embed.add_field(name="Raison",        value=reason,                          inline=False)
        if escalated:
            embed.add_field(
                name="⚠️ Escalade automatique",
                value=f"{WARNS_PER_BIGWARN} warns atteints → Big Warn déclenché.\n{sanction_text or ''}",
                inline=False
            )
        await log_chan.send(embed=embed)

    if escalated:
        await ctx.send(f"⚠️ {user.mention} a atteint {WARNS_PER_BIGWARN} warns → **Big Warn automatique** déclenché.\n{sanction_text}")
    else:
        await ctx.send(f"⚠️ {user.mention} averti ({entry['warns']}/{WARNS_PER_BIGWARN} avant big warn). Raison : {reason}")

@bot.command()
@staff_check(ban_members=True)
async def bigwarn(ctx, user: discord.Member, *, reason: str = "Aucune raison fournie"):
    key = f"{ctx.guild.id}:{user.id}"
    entry = warn_data.get(key, {"warns": 0, "last_warn_at": 0, "big_warns": 0, "last_bigwarn_at": 0, "history": []})

    now = time.time()
    entry["big_warns"] = entry.get("big_warns", 0) + 1
    entry["last_bigwarn_at"] = now
    entry.setdefault("history", []).append({
        "type": "bigwarn", "reason": reason, "moderator_id": ctx.author.id,
        "at": discord.utils.utcnow().strftime("%d/%m/%Y à %H:%M UTC")
    })

    warn_data[key] = entry
    await save_warn_data()

    sanction_text = await apply_bigwarn_sanction(user, entry["big_warns"], reason, ctx.author)

    log_chan = bot.get_channel(WARN_DISPLAY_CHANNEL_ID)
    if log_chan:
        embed = discord.Embed(title="🚨 Big Warn (direct)", color=discord.Color.dark_orange())
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="Utilisateur", value=f"{user.mention} (`{user.id}`)", inline=True)
        embed.add_field(name="Modérateur",  value=ctx.author.mention,              inline=True)
        embed.add_field(name="Big warns",   value=f"{entry['big_warns']}/3",       inline=True)
        embed.add_field(name="Raison",      value=reason,                          inline=False)
        embed.add_field(name="Sanction",    value=sanction_text or "—",            inline=False)
        await log_chan.send(embed=embed)

    await ctx.send(f"🚨 Big Warn direct appliqué à {user.mention} ({entry['big_warns']}/3).\n{sanction_text}")

@bot.command()
@staff_check(kick_members=True)
async def warnings(ctx, user: discord.Member):
    key = f"{ctx.guild.id}:{user.id}"
    entry = warn_data.get(key, {"warns": 0, "big_warns": 0, "history": []})

    embed = discord.Embed(title=f"⚠️ Historique de {user.display_name}", color=discord.Color.orange())
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.add_field(name="Warns simples", value=f"{entry.get('warns', 0)}/{WARNS_PER_BIGWARN}", inline=True)
    embed.add_field(name="Big warns",     value=f"{entry.get('big_warns', 0)}/3",               inline=True)

    history = entry.get("history", [])[-10:]
    if history:
        lines = []
        for h in reversed(history):
            tag = "🚨 Big Warn" if h["type"] == "bigwarn" else "⚠️ Warn"
            lines.append(f"{tag} — {h['at']} par <@{h['moderator_id']}>\n> {h['reason']}")
        embed.add_field(name="Historique récent (10 derniers)", value="\n\n".join(lines)[:1024], inline=False)
    else:
        embed.add_field(name="Historique", value="Aucun warn enregistré.", inline=False)

    await ctx.send(embed=embed)

@bot.command()
@staff_check(kick_members=True)
async def unwarn(ctx, user: discord.Member):
    key = f"{ctx.guild.id}:{user.id}"
    entry = warn_data.get(key)
    if not entry or entry.get("warns", 0) <= 0:
        return await ctx.send(f"ℹ️ {user.mention} n'a aucun warn simple à retirer.")

    entry["warns"] -= 1
    history = entry.get("history", [])
    for i in range(len(history) - 1, -1, -1):
        if history[i]["type"] == "warn":
            history.pop(i)
            break
    await save_warn_data()
    await ctx.send(f"✅ Un warn simple retiré à {user.mention}. Nouveau total : {entry['warns']}/{WARNS_PER_BIGWARN}.")

@bot.command()
@staff_check(ban_members=True)
async def unbigwarn(ctx, user: discord.Member):
    key = f"{ctx.guild.id}:{user.id}"
    entry = warn_data.get(key)
    if not entry or entry.get("big_warns", 0) <= 0:
        return await ctx.send(f"ℹ️ {user.mention} n'a aucun big warn à retirer.")

    entry["big_warns"] -= 1
    history = entry.get("history", [])
    for i in range(len(history) - 1, -1, -1):
        if history[i]["type"] == "bigwarn":
            history.pop(i)
            break
    await save_warn_data()
    await ctx.send(
        f"✅ Un big warn retiré à {user.mention}. Nouveau total : {entry['big_warns']}/3.\n"
        f"⚠️ La sanction déjà appliquée (mute/ban) n'est pas annulée automatiquement — utilise "
        f"`{COMMAND_PREFIX}unmute` ou `{COMMAND_PREFIX}pardon` si besoin."
    )

# ==========================================
# VIEW — PIERRE FEUILLE CISEAUX
# ==========================================

class RPSView(discord.ui.View):
    CHOICES = {"🪨": "Pierre", "📄": "Feuille", "✂️": "Ciseaux"}
    WINS = {"🪨": "✂️", "📄": "🪨", "✂️": "📄"}

    def __init__(self, challenger: discord.Member, opponent: discord.Member):
        super().__init__(timeout=60)
        self.challenger = challenger
        self.opponent = opponent
        self.picks = {}
        self.message = None

        for emoji in self.CHOICES:
            btn = discord.ui.Button(label=self.CHOICES[emoji], emoji=emoji, style=discord.ButtonStyle.secondary)
            btn.callback = self._make_callback(emoji)
            self.add_item(btn)

    def _make_callback(self, emoji):
        async def callback(interaction: discord.Interaction):
            user = interaction.user
            if user.id not in (self.challenger.id, self.opponent.id):
                return await interaction.response.send_message("Ce duel ne te concerne pas !", ephemeral=True)
            if user.id in self.picks:
                return await interaction.response.send_message("Tu as déjà choisi !", ephemeral=True)
            self.picks[user.id] = emoji
            await interaction.response.send_message(f"Tu as choisi {emoji} — en attente de l'adversaire...", ephemeral=True)

            if len(self.picks) == 2:
                c_pick = self.picks[self.challenger.id]
                o_pick = self.picks[self.opponent.id]
                if c_pick == o_pick:
                    result = "⚖️ **Égalité !**"
                elif self.WINS[c_pick] == o_pick:
                    result = f"🏆 **{self.challenger.display_name}** gagne ! ({c_pick} bat {o_pick})"
                else:
                    result = f"🏆 **{self.opponent.display_name}** gagne ! ({o_pick} bat {c_pick})"

                embed = discord.Embed(title="🪨📄✂️ Résultat", color=discord.Color.blurple())
                embed.add_field(name=self.challenger.display_name, value=c_pick, inline=True)
                embed.add_field(name="VS", value="⚔️", inline=True)
                embed.add_field(name=self.opponent.display_name, value=o_pick, inline=True)
                embed.description = result
                self.stop()
                await interaction.message.edit(embed=embed, view=None)
        return callback

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(view=self)
            except:
                pass

# ==========================================
# COMMANDES FUN & UTILES (MEMBRES)
# ==========================================

@bot.command()
async def rps(ctx, opponent: discord.Member):
    if opponent.bot or opponent == ctx.author:
        return await ctx.send("❌ Choisis un vrai adversaire !")
    embed = discord.Embed(
        title="🪨📄✂️ Pierre / Feuille / Ciseaux",
        description=(
            f"{ctx.author.mention} défie {opponent.mention} !\n"
            f"Les deux joueurs doivent cliquer sur leur choix (visible uniquement par eux)."
        ),
        color=discord.Color.blurple()
    )
    view = RPSView(ctx.author, opponent)
    msg = await ctx.send(embed=embed, view=view)
    view.message = msg

@bot.command()
async def roll(ctx, faces: int = 6):
    if faces < 2:
        return await ctx.send("❌ Le dé doit avoir au moins 2 faces.")
    if faces > 1000000:
        return await ctx.send("❌ Maximum 1 000 000 faces.")
    result = random.randint(1, faces)
    await ctx.send(f"🎲 {ctx.author.mention} lance un d{faces} et obtient **{result}** !")

@bot.command()
async def coinflip(ctx):
    result = random.choice(["🪙 **Pile !**", "🪙 **Face !**"])
    await ctx.send(f"{ctx.author.mention} — {result}")

@bot.command(name="8ball")
async def eightball(ctx, *, question: str):
    positives = [
        "Absolument !", "Sans aucun doute.", "Les signes pointent vers oui.",
        "Très certainement.", "Tu peux compter dessus.", "Oui, définitivement."
    ]
    neutres = [
        "Difficile à dire.", "Repose ta question plus tard.",
        "Je ne peux pas te le dire maintenant.", "Concentre-toi et redemande.",
        "Ne compte pas dessus... ou peut-être si ?"
    ]
    negatives = [
        "N'y compte pas.", "Mes sources disent non.",
        "Les perspectives ne sont pas bonnes.", "Très peu probable.", "Non."
    ]
    all_responses = [
        (positives, discord.Color.green()),
        (neutres, discord.Color.orange()),
        (negatives, discord.Color.red())
    ]
    pool, color = random.choice(all_responses)
    response = random.choice(pool)
    embed = discord.Embed(color=color)
    embed.add_field(name="🔮 Question", value=question, inline=False)
    embed.add_field(name="🎱 Réponse", value=response, inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def roulette(ctx):
    if random.randint(1, 6) == 1:
        muted_role = ctx.guild.get_role(MUTED_ROLE_ID)
        if muted_role:
            key = f"{ctx.guild.id}:{ctx.author.id}"
            if key in mutes_data or muted_role in ctx.author.roles:
                return await ctx.send(f"💀 **BANG !** {ctx.author.mention} est déjà muté !")
            try:
                await apply_mute(ctx.author, "Roulette russe")
            except Exception:
                if key not in mutes_data:
                    return await ctx.send(f"💀 **BANG !** ... mais je ne peux pas muter {ctx.author.mention}.")
            # Fin du mute gérée par check_tempmutes : fonctionne même après un redémarrage
            tempmute_data[key] = {
                "user_id": ctx.author.id, "guild_id": ctx.guild.id, "end_time": time.time() + ROULETTE_MUTE,
                "reason": "Roulette russe", "moderator_id": bot.user.id, "username": str(ctx.author)
            }
            await save_tempmutes()
            await ctx.send(
                f"💀 **BANG !** {ctx.author.mention} est muté pendant {human_time(ROULETTE_MUTE)}... "
                f"Pas de chance !"
            )
        else:
            await ctx.send(f"💀 **BANG !** {ctx.author.mention} aurait été muté... mais le rôle est introuvable !")
    else:
        await ctx.send(f"🔫 *clic* — {ctx.author.mention} a survécu ! (1 chance sur 6)")

# ==========================================
# COMMANDES RANG & LEADERBOARD
# ==========================================

@bot.command()
async def rank(ctx, member: discord.Member = None):
    target = member or ctx.author
    uid = str(target.id)
    entry = xp_data.get(uid, {"xp": 0, "level": 0})
    total_xp = entry["xp"]
    level, xp_in_level, xp_needed = xp_progress(total_xp)

    bar_length = 20
    filled = int(bar_length * xp_in_level / xp_needed) if xp_needed > 0 else bar_length
    bar = "█" * filled + "░" * (bar_length - filled)

    sorted_users = sorted(xp_data.items(), key=lambda x: x[1].get("xp", 0), reverse=True)
    rank_pos = next((i + 1 for i, (uid2, _) in enumerate(sorted_users) if uid2 == uid), "?")

    embed = discord.Embed(title=f"📊 Niveau de {target.display_name}", color=discord.Color.blurple())
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.add_field(name="Niveau",   value=f"**{level}**", inline=True)
    embed.add_field(name="XP Total", value=f"**{total_xp:,}**".replace(",", " "), inline=True)
    embed.add_field(name="Rang",     value=f"**#{rank_pos}**", inline=True)
    embed.add_field(
        name=f"Progression vers le niveau {level + 1}",
        value=f"`{bar}` {xp_in_level}/{xp_needed} XP",
        inline=False
    )

    next_role_level = next((lvl for lvl in sorted(LEVEL_ROLES) if lvl > level), None)
    if next_role_level:
        role = ctx.guild.get_role(LEVEL_ROLES[next_role_level])
        role_name = role.name if role else f"Niveau {next_role_level}"
        embed.add_field(name="Prochain rôle", value=f"{role_name} au niveau **{next_role_level}**", inline=False)

    await ctx.send(embed=embed)

@bot.command()
async def leaderboard(ctx):
    sorted_users = sorted(xp_data.items(), key=lambda x: x[1].get("xp", 0), reverse=True)[:10]

    if not sorted_users:
        return await ctx.send("Aucune donnée d'XP pour le moment.")

    embed = discord.Embed(title="🏆 Leaderboard", color=discord.Color.gold())
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, (uid, entry) in enumerate(sorted_users):
        member = ctx.guild.get_member(int(uid))
        name = member.display_name if member else f"ID:{uid}"
        medal = medals[i] if i < 3 else f"`#{i+1}`"
        lines.append(
            f"{medal} **{name}** — Niv. {entry.get('level', 0)} "
            f"({entry.get('xp', 0):,} XP)".replace(",", " ")
        )

    embed.description = "\n".join(lines)
    await ctx.send(embed=embed)

@bot.command()
async def daily(ctx):
    from datetime import datetime, timezone
    uid = str(ctx.author.id)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = xp_data.get(uid, {"xp": 0, "level": 0, "streak": 0, "last_daily": None, "xp_today": 0})

    if entry.get("last_daily") == today:
        return await ctx.send(
            f"⏳ {ctx.author.mention} Tu as déjà réclamé ta récompense aujourd'hui. Reviens demain !"
        )

    yesterday = (datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
                 .__class__.fromtimestamp(
                     datetime.now(timezone.utc).timestamp() - 86400, tz=timezone.utc
                 ).strftime("%Y-%m-%d"))
    last = entry.get("last_daily")
    if last == yesterday:
        entry["streak"] = entry.get("streak", 0) + 1
    else:
        entry["streak"] = 1

    streak = entry["streak"]
    bonus_xp = min(50 + (streak - 1) * 10, 200)
    old_level = entry.get("level", 0)
    if entry.get("last_xp_date") != today:
        entry["xp_today"] = 0
        entry["last_xp_date"] = today
    entry["xp"] = entry.get("xp", 0) + bonus_xp
    entry["level"] = get_level(entry["xp"])
    entry["last_daily"] = today
    entry["xp_today"] = entry.get("xp_today", 0) + bonus_xp
    xp_data[uid] = entry
    save_xp()
    await check_level_up(ctx.guild, ctx.author, old_level, entry["level"])

    embed = discord.Embed(title="🎁 Récompense quotidienne", color=discord.Color.green())
    embed.add_field(name="XP gagné",  value=f"+**{bonus_xp}** XP", inline=True)
    embed.add_field(name="🔥 Streak", value=f"**{streak}** jour(s)", inline=True)
    embed.add_field(name="XP Total",  value=f"**{entry['xp']:,}**".replace(",", " "), inline=True)
    if streak >= 7:
        embed.set_footer(text=f"🔥 Incroyable ! {streak} jours consécutifs !")
    await ctx.send(embed=embed)

@bot.command()
async def streak(ctx, member: discord.Member = None):
    from datetime import datetime, timezone
    target = member or ctx.author
    uid = str(target.id)
    entry = xp_data.get(uid, {})
    s = entry.get("streak", 0)
    last = entry.get("last_daily", "Jamais")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    claimed_today = last == today

    embed = discord.Embed(title=f"🔥 Streak de {target.display_name}", color=discord.Color.orange())
    embed.add_field(name="Jours consécutifs", value=f"**{s}** jour(s)", inline=True)
    embed.add_field(name="Dernier daily",     value=last,                inline=True)
    embed.add_field(
        name="Aujourd'hui",
        value="✅ Réclamé" if claimed_today else "❌ Pas encore réclamé",
        inline=True
    )
    embed.set_thumbnail(url=target.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command()
async def top3(ctx):
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    today_scores = []
    for uid, entry in xp_data.items():
        xp_today = entry.get("xp_today", 0) if entry.get("last_xp_date") == today else 0
        if xp_today > 0:
            member = ctx.guild.get_member(int(uid))
            if member:
                today_scores.append((member, xp_today))

    today_scores.sort(key=lambda x: x[1], reverse=True)
    top = today_scores[:3]

    if not top:
        return await ctx.send("Aucune activité enregistrée aujourd'hui pour le moment.")

    medals = ["🥇", "🥈", "🥉"]
    embed = discord.Embed(title="🏆 Top 3 du jour", color=discord.Color.gold())
    lines = [f"{medals[i]} **{m.display_name}** — {xp} XP aujourd'hui" for i, (m, xp) in enumerate(top)]
    embed.description = "\n".join(lines)
    await ctx.send(embed=embed)

@bot.command()
async def slots(ctx):
    uid = str(ctx.author.id)
    now = time.time()
    cooldown = SLOTS_COOLDOWN
    last_used = slots_cooldowns.get(uid, 0)
    remaining = cooldown - (now - last_used)

    if remaining > 0:
        mins = int(remaining // 60)
        secs = int(remaining % 60)
        return await ctx.send(
            f"⏳ {ctx.author.mention} Attends encore **{mins}m {secs}s** avant de rejouer !"
        )

    slots_cooldowns[uid] = now
    symbols = ["🍒", "🍋", "🍇", "⭐", "💎", "🔔"]
    weights = [35, 25, 20, 12, 5, 3]
    s1, s2, s3 = random.choices(symbols, weights=weights, k=3)

    if s1 == s2 == s3:
        if s1 == "💎":
            result = "💰 **JACKPOT DIAMANT !** +500 XP"
            xp_gain = 500
        elif s1 == "⭐":
            result = "🌟 **JACKPOT ÉTOILE !** +200 XP"
            xp_gain = 200
        elif s1 == "🔔":
            result = "🔔 **JACKPOT CLOCHE !** +150 XP"
            xp_gain = 150
        else:
            result = f"🎉 **Jackpot {s1} !** +100 XP"
            xp_gain = 100
    elif s1 == s2 or s2 == s3 or s1 == s3:
        result = "✨ **Paire !** +30 XP"
        xp_gain = 30
    else:
        result = "😬 Pas de chance... +5 XP de consolation"
        xp_gain = 5

    entry = xp_data.get(uid, {"xp": 0, "level": 0, "streak": 0, "last_daily": None, "xp_today": 0})
    old_level = entry.get("level", 0)
    entry["xp"] = entry.get("xp", 0) + xp_gain
    entry["level"] = get_level(entry["xp"])
    xp_data[uid] = entry
    save_xp()
    await check_level_up(ctx.guild, ctx.author, old_level, entry["level"])

    embed = discord.Embed(title="🎰 Machine à sous", color=discord.Color.gold())
    embed.description = f"# {s1} {s2} {s3}\n{result}"
    embed.set_footer(text=f"Prochain tour dans {human_time(SLOTS_COOLDOWN)}")
    await ctx.send(embed=embed)

@bot.command()
async def ship(ctx, user1: discord.Member, user2: discord.Member):
    seed = (user1.id + user2.id) % 101
    random.seed(seed)
    percent = random.randint(0, 100)
    random.seed()

    bar_length = 20
    filled = int(bar_length * percent / 100)
    bar = "❤️" * filled + "🖤" * (bar_length - filled)

    if percent >= 90:
        comment = "💍 Âmes sœurs !"
        color = discord.Color.red()
    elif percent >= 70:
        comment = "💕 Très bonne complicité !"
        color = discord.Color.magenta()
    elif percent >= 50:
        comment = "💛 Ça pourrait marcher..."
        color = discord.Color.yellow()
    elif percent >= 30:
        comment = "🌊 Pas évident..."
        color = discord.Color.blue()
    else:
        comment = "💔 Mieux vaut rester amis."
        color = discord.Color.dark_gray()

    embed = discord.Embed(title="💘 Ship-o-mètre", color=color)
    embed.description = (
        f"**{user1.display_name}** ❤️ **{user2.display_name}**\n\n"
        f"`{bar}`\n"
        f"**{percent}%** — {comment}"
    )
    await ctx.send(embed=embed)

@bot.command()
async def howgay(ctx, member: discord.Member = None):
    target = member or ctx.author
    seed = target.id % 101
    random.seed(seed)
    percent = random.randint(0, 100)
    random.seed()

    bar_length = 20
    filled = int(bar_length * percent / 100)
    bar = "🌈" * filled + "⬜" * (bar_length - filled)

    if percent == 100:
        comment = "💯 Maximum atteint 🏳️‍🌈"
    elif percent >= 80:
        comment = "C'est clairement établi 🌈"
    elif percent >= 50:
        comment = "La moitié du chemin est faite"
    elif percent >= 20:
        comment = "Un tout petit peu peut-être ?"
    else:
        comment = "Presque rien 😌"

    embed = discord.Embed(
        title=f"🌈 Gaymètre de {target.display_name}",
        color=discord.Color.from_rgb(255, 105, 180)
    )
    embed.description = f"`{bar}`\n**{percent}%** — {comment}"
    embed.set_thumbnail(url=target.display_avatar.url)
    await ctx.send(embed=embed)

# ==========================================
# VIEW — TIC-TAC-TOE
# ==========================================

class TicTacToeButton(discord.ui.Button):
    def __init__(self, row, col):
        super().__init__(style=discord.ButtonStyle.secondary, label="\u200b", row=row)
        self.row_pos = row
        self.col_pos = col

    async def callback(self, interaction: discord.Interaction):
        view: TicTacToeView = self.view
        if interaction.user != view.current_player():
            return await interaction.response.send_message("Ce n'est pas ton tour !", ephemeral=True)
        if view.board[self.row_pos][self.col_pos] != 0:
            return await interaction.response.send_message("Cette case est déjà prise !", ephemeral=True)

        symbol = "❌" if view.turn == 0 else "⭕"
        self.label = symbol
        self.style = discord.ButtonStyle.danger if view.turn == 0 else discord.ButtonStyle.primary
        self.disabled = True
        view.board[self.row_pos][self.col_pos] = view.turn + 1
        view.turn = 1 - view.turn

        winner = view.check_winner()
        if winner:
            winner_member = view.players[winner - 1]
            for child in view.children:
                child.disabled = True
            embed = discord.Embed(
                title="🎮 Tic-Tac-Toe",
                description=f"🏆 **{winner_member.display_name}** a gagné !",
                color=discord.Color.green()
            )
            view.stop()
            await interaction.response.edit_message(embed=embed, view=view)
        elif view.is_draw():
            for child in view.children:
                child.disabled = True
            embed = discord.Embed(title="🎮 Tic-Tac-Toe", description="⚖️ **Match nul !**", color=discord.Color.orange())
            view.stop()
            await interaction.response.edit_message(embed=embed, view=view)
        else:
            embed = discord.Embed(
                title="🎮 Tic-Tac-Toe",
                description=f"Tour de **{view.current_player().display_name}** ({'❌' if view.turn == 0 else '⭕'})",
                color=discord.Color.blurple()
            )
            await interaction.response.edit_message(embed=embed, view=view)


class TicTacToeView(discord.ui.View):
    def __init__(self, player1: discord.Member, player2: discord.Member):
        super().__init__(timeout=120)
        self.players = [player1, player2]
        self.turn = 0
        self.board = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        self.message = None
        for r in range(3):
            for c in range(3):
                self.add_item(TicTacToeButton(r, c))

    def current_player(self):
        return self.players[self.turn]

    def check_winner(self):
        b = self.board
        lines = [
            [b[0][0], b[0][1], b[0][2]],
            [b[1][0], b[1][1], b[1][2]],
            [b[2][0], b[2][1], b[2][2]],
            [b[0][0], b[1][0], b[2][0]],
            [b[0][1], b[1][1], b[2][1]],
            [b[0][2], b[1][2], b[2][2]],
            [b[0][0], b[1][1], b[2][2]],
            [b[0][2], b[1][1], b[2][0]],
        ]
        for line in lines:
            if line[0] != 0 and line[0] == line[1] == line[2]:
                return line[0]
        return None

    def is_draw(self):
        return all(self.board[r][c] != 0 for r in range(3) for c in range(3))

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(view=self)
            except:
                pass

@bot.command()
async def tictactoe(ctx, opponent: discord.Member):
    if opponent.bot or opponent == ctx.author:
        return await ctx.send("❌ Choisis un vrai adversaire !")
    view = TicTacToeView(ctx.author, opponent)
    embed = discord.Embed(
        title="🎮 Tic-Tac-Toe",
        description=(
            f"**{ctx.author.display_name}** (❌) VS **{opponent.display_name}** (⭕)\n"
            f"Tour de **{ctx.author.display_name}** (❌)"
        ),
        color=discord.Color.blurple()
    )
    msg = await ctx.send(embed=embed, view=view)
    view.message = msg

# ==========================================
# VIEW — PENDU
# ==========================================

PENDU_WORDS = [
    "discord", "serveur", "giveaway", "moderation", "roblox", "communaute",
    "botixirya", "verification", "quarantaine", "rémunération", "programmation",
    "python", "commande", "permission", "administrateur", "leaderboard", "streak",
    "jackpot", "bouton", "categorie", "ticket", "sauvegarde", "statistiques"
]

PENDU_STAGES = [
    "```\n  +---+\n  |   |\n      |\n      |\n      |\n      |\n=========```",
    "```\n  +---+\n  |   |\n  O   |\n      |\n      |\n      |\n=========```",
    "```\n  +---+\n  |   |\n  O   |\n  |   |\n      |\n      |\n=========```",
    "```\n  +---+\n  |   |\n  O   |\n /|   |\n      |\n      |\n=========```",
    "```\n  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n      |\n=========```",
    "```\n  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n      |\n=========```",
    "```\n  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n      |\n=========```",
]

class PenduView(discord.ui.View):
    def __init__(self, ctx, word: str):
        super().__init__(timeout=300)
        self.ctx = ctx
        self.word = word.lower()
        self.guessed = set()
        self.errors = 0
        self.max_errors = 6
        self.message = None

    def display_word(self):
        return " ".join(c if c in self.guessed else "_" for c in self.word)

    def is_won(self):
        return all(c in self.guessed for c in self.word)

    def build_embed(self):
        color = discord.Color.green() if self.is_won() else (
            discord.Color.red() if self.errors >= self.max_errors else discord.Color.blurple()
        )
        embed = discord.Embed(title="🪢 Pendu", color=color)
        embed.add_field(name="Pendu",            value=PENDU_STAGES[self.errors], inline=False)
        embed.add_field(name="Mot",              value=f"`{self.display_word()}`", inline=False)
        guessed_str = " ".join(sorted(self.guessed)) if self.guessed else "—"
        embed.add_field(name="Lettres essayées", value=guessed_str,               inline=True)
        embed.add_field(name="Erreurs",          value=f"{self.errors}/{self.max_errors}", inline=True)
        return embed

@bot.command()
async def pendu(ctx):
    word = random.choice(PENDU_WORDS)
    game = PenduView(ctx, word)

    embed = game.build_embed()
    embed.set_footer(text="Tape une lettre dans le chat pour jouer !")
    msg = await ctx.send(embed=embed)
    game.message = msg

    def check(m):
        return (
            m.channel == ctx.channel
            and m.author == ctx.author
            and len(m.content) == 1
            and m.content.isalpha()
        )

    while game.errors < game.max_errors and not game.is_won():
        try:
            guess_msg = await bot.wait_for("message", timeout=60, check=check)
        except asyncio.TimeoutError:
            await msg.edit(embed=discord.Embed(
                title="🪢 Pendu",
                description=f"⏱️ Temps écoulé ! Le mot était **{word}**.",
                color=discord.Color.orange()
            ))
            return

        letter = guess_msg.content.lower()
        try:
            await guess_msg.delete()
        except:
            pass

        if letter in game.guessed:
            continue

        game.guessed.add(letter)
        if letter not in game.word:
            game.errors += 1

        embed = game.build_embed()
        if game.is_won():
            embed.description = f"🎉 Bravo **{ctx.author.display_name}** ! Le mot était **{word}** !"
        elif game.errors >= game.max_errors:
            embed.description = f"💀 Perdu ! Le mot était **{word}**."
        else:
            embed.set_footer(text="Tape une lettre dans le chat pour jouer !")

        await msg.edit(embed=embed)

# ==========================================
# COMMANDES BACKUP
# ==========================================

@bot.command()
async def COMMANDSON(ctx):
    global commands_on_backup
    if ctx.guild.id != BACKUP_SERVER_ID:
        return
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Réservé au propriétaire.")
    commands_on_backup = True
    await ctx.send("✅ Toutes les commandes sont maintenant actives sur ce serveur.")

@bot.command()
async def backup(ctx):
    if ctx.guild.id != BACKUP_SERVER_ID:
        return await ctx.send("❌ Cette commande ne fonctionne que sur le serveur de backup.")
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Réservé au propriétaire.")

    main_guild = bot.get_guild(MAIN_SERVER_ID)
    if not main_guild:
        return await ctx.send("❌ Impossible d'accéder au serveur principal.")

    backup_guild = ctx.guild
    status_msg = await ctx.send("🔄 Démarrage de la backup...")

    await status_msg.edit(content="🔄 Copie des rôles en cours...")
    role_map = {}
    existing_roles = {r.name: r for r in backup_guild.roles}

    for role in sorted(main_guild.roles, key=lambda r: r.position):
        if role.is_default():
            continue
        if role.name in existing_roles:
            role_map[role.id] = existing_roles[role.name]
        else:
            try:
                new_role = await backup_guild.create_role(
                    name=role.name, color=role.color, permissions=role.permissions,
                    hoist=role.hoist, mentionable=role.mentionable, reason="Botixirya Backup"
                )
                role_map[role.id] = new_role
                existing_roles[role.name] = new_role
                await asyncio.sleep(0.4)
            except Exception as e:
                await ctx.send(f"⚠️ Rôle `{role.name}` ignoré : {e}")

    await status_msg.edit(content="🔄 Copie des catégories en cours...")
    category_map = {}
    existing_channels = {c.name: c for c in backup_guild.channels}

    for category in main_guild.categories:
        if category.name in existing_channels:
            category_map[category.id] = existing_channels[category.name]
        else:
            try:
                new_cat = await backup_guild.create_category(name=category.name, reason="Botixirya Backup")
                category_map[category.id] = new_cat
                existing_channels[category.name] = new_cat
                await asyncio.sleep(0.4)
            except Exception as e:
                await ctx.send(f"⚠️ Catégorie `{category.name}` ignorée : {e}")

    await status_msg.edit(content="🔄 Copie des salons en cours...")

    def convert_overwrites(source_overwrites: dict) -> dict:
        result = {}
        for target, perms in source_overwrites.items():
            if isinstance(target, discord.Role):
                new_target = backup_guild.default_role if target.is_default() else role_map.get(target.id)
            else:
                new_target = None
            if new_target:
                result[new_target] = perms
        return result

    for channel in main_guild.channels:
        if isinstance(channel, discord.CategoryChannel):
            continue
        if channel.name in existing_channels:
            continue
        cat = category_map.get(channel.category_id) if channel.category_id else None
        overwrites = convert_overwrites(channel.overwrites)
        try:
            if isinstance(channel, discord.TextChannel):
                await backup_guild.create_text_channel(
                    name=channel.name, category=cat, topic=channel.topic or "",
                    overwrites=overwrites, reason="Botixirya Backup"
                )
            elif isinstance(channel, discord.VoiceChannel):
                await backup_guild.create_voice_channel(
                    name=channel.name, category=cat,
                    overwrites=overwrites, reason="Botixirya Backup"
                )
            await asyncio.sleep(0.4)
        except Exception as e:
            await ctx.send(f"⚠️ Salon `{channel.name}` ignoré : {e}")

    await status_msg.edit(content="✅ **Backup terminée !**\nRôles, catégories et salons copiés depuis le serveur principal.")

# ==========================================
# AUTOMOD
# ==========================================

AUTOMOD_RULES = {"spam": "Spam", "links": "Liens dangereux", "invites": "Invitations Discord", "mentions": "Mentions en masse"}
SPAM_WARN = 4                               # avertissement au 4e message en 6 s
SPAM_MESSAGES, SPAM_SECONDS = 6, 6          # mute au 6e message en 6 s (1 message par seconde)
SPAM_DUPLICATES, SPAM_DUP_SECONDS = 6, 30   # mute à la 6e fois du même message en 30 s
SPAM_WARN_DELAY = 30                        # au plus un avertissement toutes les 30 s par membre
MAX_USER_MENTIONS, MAX_ROLE_MENTIONS = 3, 3     # dans un même message
PING_LIMIT, PING_SECONDS = 3, 15            # pings répartis sur plusieurs messages
AFTER_MUTE_SECONDS = 10                     # messages partis pendant que le mute s'applique : supprimés aussi
SPAM_MUTE, SCAM_MUTE, STRIKE_MUTE = 300, 3600, 600     # durées de mute en secondes
STRIKES_BEFORE_MUTE, STRIKE_WINDOW = 3, 3600

OFFICIAL_DOMAINS = {
    "roblox.com", "rbxcdn.com", "rbx.com", "blox.com", "robloxlabs.com",
    "discord.com", "discord.gg", "discord.gift", "discord.media", "discord.dev", "discord.new", "discord.store",
    "discordapp.com", "discordapp.net", "discordstatus.com", "discordsays.com",
    "steamcommunity.com", "steampowered.com", "steamstatic.com",
}
ALLOWED_DOMAINS = {"discord.me", "discord.bots.gg", "discords.com", "discordjs.guide"}
IP_LOGGERS = {
    "grabify.link", "iplogger.org", "iplogger.com", "iplogger.ru", "iplogger.co", "2no.co", "yip.su", "blasze.com",
    "blasze.tk", "ipgrabber.ru", "ipgraber.ru", "ps3cfw.com", "wl.gl", "ezstat.ru", "02ip.ru", "maper.info",
}
BRANDS = ("roblox", "discord", "steamcommunity", "steampowered")
LURES = ("free", "gift", "nitro", "claim", "reward", "promo", "login", "signin", "verif", "giveaway", "airdrop",
         "generator", "robux", "bonus", "gratuit", "hack", "unlock")
CONFUSABLES = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ѕ": "s", "ԁ": "d", "ӏ": "l",
    "ο": "o", "α": "a", "ι": "i", "ν": "v", "ɡ": "g", "ı": "i", "0": "o", "1": "l", "3": "e", "5": "s",
})
URL_RE = re.compile(r"https?://([^\s/?#<>()\[\]\"'`|\\]+)([^\s<>()\[\]\"'`|]*)", re.I)
INVITE_RE = re.compile(r"(discord(?:app)?\.com/invite|discord\.gg|dsc\.gg|discord\.me|invite\.gg)/([A-Za-z0-9-]{2,32})", re.I)
FREE_RE = re.compile(r"\b(free|gratuits?|gagne[rz]?|claim|get)\b.{0,25}\b(robux|nitro)\b", re.I | re.S)

automod_recent = {}         # {(guild_id, user_id): [(ts, salon, message_id, texte)]}
automod_pings = {}          # {(guild_id, user_id): [(ts, salon, message_id, nombre de pings)]}
automod_muted_at = {}       # {(guild_id, user_id): heure du dernier mute automod}
automod_warned = {}         # {(guild_id, user_id): dernier avertissement de spam}
automod_strikes = {}        # {(guild_id, user_id): [timestamps]}
automod_deleted = []        # derniers messages supprimés par l'automod (pas recopiés dans les logs de messages)
invite_checks = {}          # {code: (expiration, autorisé)}


def clean_host(raw: str) -> str:
    host = raw.rsplit("@", 1)[-1].split(":")[0].strip(".").lower()
    try:
        if "xn--" in host:
            host = host.encode("ascii").decode("idna")
    except UnicodeError:
        pass
    return host


def judge_link(host: str, path: str = ""):
    """'scam' (dangereux, mute), 'suspect' (supprimé, avertissement) ou None."""
    registered = ".".join(host.split(".")[-2:])
    if registered in OFFICIAL_DOMAINS or registered in ALLOWED_DOMAINS or host in ALLOWED_DOMAINS:
        return None
    if registered in IP_LOGGERS:
        return "scam"
    plain = host.translate(CONFUSABLES)
    labels = plain.split(".")
    if ".".join(labels[-2:]) in OFFICIAL_DOMAINS:       # r0blox.com, rоblox.com (lettres ressemblantes)
        return "scam"
    for official in ("roblox.com", "discord.com", "discord.gg", "discord.gift", "steamcommunity.com", "steampowered.com"):
        if re.search(rf"(^|[.-]){re.escape(official)}[.-]", plain):     # roblox.com.piege.ru
            return "scam"
    name = labels[-2] if len(labels) >= 2 else labels[0]
    if name in BRANDS:                                  # roblox.xyz
        return "scam"
    text = plain + path.lower()
    lure = any(w in text for w in LURES)
    for token in re.split(r"[.-]", ".".join(labels[:-1])):
        for brand in BRANDS:
            if brand not in token and len(token) >= 5 and difflib.SequenceMatcher(None, token, brand).ratio() >= 0.83:
                return "scam" if lure else "suspect"    # robiox.com
    if lure and any(b in name for b in BRANDS):         # roblox-gift.com
        return "scam"
    if any(b in l and any(w in l for w in LURES) for l in labels[:-1] for b in BRANDS):     # discord-nitro.site.ru
        return "scam"
    if any(w in name for w in ("robux", "nitro")) and any(w in plain for w in ("free", "gift", "claim", "generator", "gratuit")):
        return "scam"
    return None


def judge_message_links(content: str):
    worst = None
    outside = False
    for m in URL_RE.finditer(content):
        host = clean_host(m.group(1))
        verdict = judge_link(host, m.group(2))
        if verdict == "scam":
            return "scam", host
        if verdict:
            worst = (verdict, host)
        if ".".join(host.split(".")[-2:]) not in OFFICIAL_DOMAINS:
            outside = True
    if worst:
        return worst
    if outside and FREE_RE.search(content):
        return "suspect", "promesse de Robux ou Nitro gratuits avec un lien"
    return None


async def foreign_invite(guild, content: str):
    """Première invitation vers un autre serveur, ou None. Celles de ce serveur sont autorisées."""
    for m in INVITE_RE.finditer(content):
        site, code = m.group(1).lower(), m.group(2)
        if site in ("dsc.gg", "discord.me", "invite.gg"):
            return m.group(0)
        if code in invite_cache.get(guild.id, {}) or code == guild.vanity_url_code:
            continue
        expires, allowed = invite_checks.get(code, (0, None))
        if time.time() >= expires:
            try:
                invite = await bot.fetch_invite(code, with_counts=False, with_expiration=False)
                allowed = bool(invite.guild and invite.guild.id == guild.id)
            except discord.NotFound:
                allowed = True      # invitation expirée ou inexistante : sans danger
            except discord.HTTPException:
                continue            # Discord ne répond pas : dans le doute, on ne sanctionne pas
            if len(invite_checks) > 500:
                invite_checks.clear()
            invite_checks[code] = (time.time() + 3600, allowed)
        if not allowed:
            return m.group(0)
    return None


def spam_verdict(message):
    """("mute", [(salon, id)]) si c'est du spam, ("warn", []) si ça commence à l'être, sinon None."""
    key = (message.guild.id, message.author.id)
    now = message.created_at.timestamp()    # heure d'envoi réelle, insensible aux ralentissements
    text = " ".join(message.content.lower().split())
    if len(automod_recent) > 2000:
        automod_recent.clear()
    val = lambda name: rule_value(message.author.id, f"spam.{name}")
    window, dup_window = val("temps"), val("repetes_temps")
    recent = [r for r in automod_recent.get(key, []) if now - r[0] < max(window, dup_window)]
    recent.append((now, message.channel, message.id, text))
    automod_recent[key] = recent[-30:]
    fast = [r for r in recent if now - r[0] < window]
    same = []
    if len(text) >= 5 and not text.startswith(COMMAND_PREFIX):
        same = [r for r in recent if r[3] == text and now - r[0] < dup_window]
    for found, limit in ((fast, val("limite")), (same, val("repetes"))):
        if len(found) >= limit:
            automod_recent.pop(key, None)
            return "mute", [(r[1], r[2]) for r in found]
    if max(len(fast), len(same)) >= val("avertir"):
        return "warn", []
    return None


def ping_verdict(message, count: int):
    """Messages à supprimer si le membre enchaîne les pings sur plusieurs messages, sinon None."""
    if not count or message.content.startswith(COMMAND_PREFIX):
        return None
    key, now = (message.guild.id, message.author.id), message.created_at.timestamp()
    if len(automod_pings) > 2000:
        automod_pings.clear()
    recent = [p for p in automod_pings.get(key, []) if now - p[0] < rule_value(message.author.id, "pings.temps")]
    recent.append((now, message.channel, message.id, count))
    automod_pings[key] = recent[-30:]
    if sum(p[3] for p in recent) >= rule_value(message.author.id, "pings.limite") and len(recent) > 1:
        automod_pings.pop(key, None)
        return [(p[1], p[2]) for p in recent]
    return None


async def automod_delete(targets) -> int:
    """Supprime des messages. Retourne le nombre de suppressions refusées par Discord."""
    by_channel, refused = {}, 0
    for channel, mid in targets:
        by_channel.setdefault(channel, []).append(mid)
        automod_deleted.append(mid)
    del automod_deleted[:-300]
    for channel, ids in by_channel.items():
        if len(ids) > 1:
            try:
                await channel.delete_messages([discord.Object(i) for i in ids])
                continue
            except Exception:
                pass        # on réessaie un par un
        for mid in ids:
            try:
                await channel.get_partial_message(mid).delete()
            except discord.NotFound:
                pass        # déjà supprimé
            except Exception:
                refused += 1
    return refused


async def spam_warning(message):
    """Prévient le membre avant le mute (le message n'est pas supprimé)."""
    key, now = (message.guild.id, message.author.id), time.time()
    if now - automod_warned.get(key, 0) < SPAM_WARN_DELAY:
        return
    if len(automod_warned) > 2000:
        automod_warned.clear()
    automod_warned[key] = now
    if automod_settings["mode"] == "test":
        return await automod_log(message, "spam", "avertissement", "Mode test : rien n'a été fait")
    await automod_log(message, "spam", f"{rule_value(message.author.id, 'spam.avertir')} messages", "Averti(e)")
    try:
        await message.channel.send(
            f"⚠️ {message.author.mention} doucement ! Si tu continues à spammer, tu seras muté(e) "
            f"{human_time(rule_value(message.author.id, 'spam.mute'))}.", delete_after=10)
    except discord.HTTPException:
        pass


async def automod_verdict(message, edited: bool, active):
    """(règle, détail, mute en secondes, messages à supprimer) ou None. active(règle) : s'applique à ce membre ?"""
    uid = message.author.id
    in_ticket = (getattr(message.channel, "topic", None) or "").startswith("TICKET|")
    own = [(message.channel, message.id)]
    if active("links"):
        found = judge_message_links(message.content)
        if found:
            return "links", found[1], rule_value(uid, "liens.mute") if found[0] == "scam" else 0, own
    if active("invites") and not in_ticket:
        invite = await foreign_invite(message.guild, message.content)
        if invite:
            return "invites", invite, 0, own
    if active("mentions") and not in_ticket:
        replied = getattr(getattr(message.reference, "resolved", None), "author", None)
        users = {u.id for u in message.mentions} - {message.author.id, getattr(replied, "id", None)}
        if len(users) >= rule_value(uid, "pings.message") or len(message.role_mentions) >= rule_value(uid, "pings.roles"):
            return "mentions", f"{len(users)} membres, {len(message.role_mentions)} rôles", 0, own
        if not edited:
            pings = ping_verdict(message, len(users) + len(message.role_mentions))
            if pings:
                return "mentions", f"pings répétés sur {len(pings)} messages", 0, pings
    if active("spam") and not edited:
        spam = spam_verdict(message)
        if spam and spam[0] == "warn":
            await spam_warning(message)
        elif spam:
            return "spam", f"{len(spam[1])} messages", rule_value(uid, "spam.mute"), spam[1]
    return None


async def automod_mute(member, seconds: int, reason: str) -> bool:
    key = f"{member.guild.id}:{member.id}"
    if key in mutes_data or not member.guild.get_role(MUTED_ROLE_ID):
        return False
    try:
        await apply_mute(member, f"[Automod] {reason}")
    except Exception:
        if key not in mutes_data:
            return False
    tempmute_data[key] = {
        "user_id": member.id, "guild_id": member.guild.id, "end_time": time.time() + seconds,
        "reason": f"Automod : {reason}", "moderator_id": bot.user.id, "username": str(member)
    }
    await save_tempmutes()
    return True


async def automod_log(message, rule: str, detail: str, action: str):
    chan = bot.get_channel(AUTOMOD_LOG_CHANNEL_ID) or bot.get_channel(MESSAGES_LOG_CHANNEL_ID)
    if not chan:
        return
    embed = discord.Embed(title=f"🛡️ Automod — {AUTOMOD_RULES.get(rule, rule)}", color=discord.Color.orange(), timestamp=discord.utils.utcnow())
    embed.add_field(name="Membre", value=f"{message.author.mention} (`{message.author.id}`)", inline=True)
    embed.add_field(name="Salon", value=message.channel.mention, inline=True)
    embed.add_field(name="Action", value=action, inline=True)
    embed.add_field(name="Détail", value=f"`{detail.replace('`', '')[:200]}`", inline=False)
    text = message.content.replace("`", "'")[:500]
    if text:
        embed.add_field(name="Message", value=f"```{text}```", inline=False)
    try:
        await chan.send(embed=embed)
    except discord.HTTPException:
        pass


async def automod_check(message, edited: bool = False) -> bool:
    """Vérifie un message. True s'il a été supprimé (il ne faut alors plus s'en occuper)."""
    member, guild = message.author, message.guild
    if automod_settings["mode"] == "off" or guild.id != MAIN_SERVER_ID:
        return False
    perms = getattr(member, "guild_permissions", None)
    if perms is None or member.bot or is_trusted(guild, member.id):
        return False
    staff = perms.administrator or perms.manage_messages
    own_rules = rules_of(member.id)
    if staff and not own_rules.get("strict"):
        return False

    def active(rule):
        if not automod_settings["rules"].get(rule, True):
            return False
        name = RULE_NAMES[rule]
        return name in own_rules.get("strict", ()) if staff else name not in own_rules.get("exempt", ())

    if automod_settings["mode"] == "on" and time.time() - automod_muted_at.get((guild.id, member.id), 0) < AFTER_MUTE_SECONDS:
        if is_muted(member.id, guild.id):
            await automod_delete([(message.channel, message.id)])
            return True
    verdict = await automod_verdict(message, edited, active)
    if not verdict:
        return False
    rule, detail, mute_seconds, targets = verdict

    if automod_settings["mode"] == "test":
        await automod_log(message, rule, detail, "Mode test : rien n'a été fait")
        return False

    refused = await automod_delete(targets)

    if not mute_seconds:
        key, now = (guild.id, member.id), time.time()
        strikes = [t for t in automod_strikes.get(key, []) if now - t < rule_value(member.id, "fautes.temps")] + [now]
        automod_strikes[key] = strikes
        if len(strikes) >= rule_value(member.id, "fautes.limite"):
            automod_strikes.pop(key, None)
            mute_seconds = rule_value(member.id, "fautes.mute")
    muted = False
    if mute_seconds:
        if len(automod_muted_at) > 2000:
            automod_muted_at.clear()
        automod_muted_at[(guild.id, member.id)] = time.time()
        muted = await automod_mute(member, mute_seconds, AUTOMOD_RULES[rule])
        if not muted:
            automod_muted_at.pop((guild.id, member.id), None)
    done = f"🆘 {refused} message(s) non supprimé(s) : donne-moi **Gérer les messages** ici" if refused else "Supprimé"
    if muted:
        done += f" + mute {human_time(mute_seconds)}"
    elif mute_seconds:
        done += " — 🆘 mute impossible (rôle Muted absent ou au-dessus du mien)"
    await automod_log(message, rule, detail, done)
    try:
        notice = f"🔇 muté {human_time(mute_seconds)}" if muted else "⚠️ message supprimé"
        await message.channel.send(f"{member.mention} {notice} : {AUTOMOD_RULES[rule].lower()}.", delete_after=10)
    except discord.HTTPException:
        pass
    return True

# ==========================================
# COMMANDES — PROTECTION
# ==========================================

@bot.command()
async def quarantine(ctx, user: discord.Member = None, *, reason: str = "décision du propriétaire"):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    if user is None:
        if not quarantined_users:
            return await ctx.send("✅ Personne n'est en quarantaine.")
        lines = []
        for uid, roles in list(quarantined_users.items())[:25]:
            here = "sur le serveur" if ctx.guild.get_member(int(uid)) else "parti(e) : rôles gardés jusqu'à son retour"
            lines.append(f"<@{uid}> (`{uid}`) — {len(roles)} rôle(s) sauvegardé(s), {here}")
        embed = discord.Embed(title="🔒 En quarantaine", description="\n".join(lines), color=discord.Color.red())
        return await ctx.send(embed=embed)
    if is_trusted(ctx.guild, user.id):
        return await ctx.send(f"❌ {user.mention} est protégé(e). Si besoin : `{COMMAND_PREFIX}removesafe` d'abord.")
    if in_quarantine(user.id):
        return await ctx.send(f"ℹ️ {user.mention} est déjà en quarantaine.")
    async with ctx.typing():
        done = await quarantine_user(ctx.guild, user, reason, manual=True)
    await ctx.send(f"🔒 {user.mention} est en quarantaine." if done else
                   f"🆘 Quarantaine incomplète : vérifie <#{RAID_LOG_CHANNEL_ID}>.")


@bot.command()
async def raidmode(ctx, value: str = None, minutes: int = None):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    value = (value or "").lower()
    if value == "on":
        minutes = RAID_MODE_MINUTES if minutes is None else minutes
        if not 1 <= minutes <= 1440:
            return await ctx.send("❌ La durée doit être entre 1 et 1440 minutes.")
        await start_raid_mode(minutes, "activé par le propriétaire")
        return await ctx.send(f"🛡️ Mode raid activé pour {minutes} min.")
    if value == "off":
        raid_mode["until"] = 0
        join_tracker.clear()
        await store.sync("state")
        await raid_alert("✅ **Mode raid arrêté** par le propriétaire.")
        return await ctx.send("✅ Mode raid désactivé.")
    state = f"🛡️ **actif**, fin <t:{int(raid_mode['until'])}:R>" if raid_mode_active() else "✅ inactif"
    await ctx.send(f"Mode raid : {state}\nUtilisation : `{command_usage(ctx.command)}`")


@bot.command()
async def automod(ctx, what: str = None, value: str = None):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    what, value = (what or "").lower(), (value or "").lower()
    if what in ("on", "off", "test"):
        automod_settings["mode"] = what
        await store.sync("state")
    elif what in AUTOMOD_RULES and value in ("on", "off"):
        automod_settings["rules"][what] = value == "on"
        await store.sync("state")
    elif what:
        return await ctx.send(f"❌ Utilisation : `{command_usage(ctx.command)}`")
    labels = {"on": "✅ actif", "off": "❌ désactivé", "test": "🧪 test (signale sans rien supprimer)"}
    rules = "\n".join(f"{'✅' if automod_settings['rules'].get(k, True) else '❌'} `{k}` — {v}" for k, v in AUTOMOD_RULES.items())
    embed = discord.Embed(title="🛡️ Automod", description=f"Mode : **{labels[automod_settings['mode']]}**\n\n{rules}", color=discord.Color.blurple())
    embed.set_footer(text=command_usage(ctx.command))
    await ctx.send(embed=embed)

# ==========================================
# RÉGLAGES GÉNÉRAUX (config)
# ==========================================

class Setting:
    def __init__(self, label, kind, path, lo, hi, personal=False):
        # kind : n = nombre, s = durée (secondes), min = durée (minutes), j = jours, b = oui/non
        self.label, self.kind, self.path, self.lo, self.hi, self.personal = label, kind, path, lo, hi, personal


DAY = 86400
SETTINGS = {
    "everyone.limite":      Setting("@everyone avant quarantaine", "n", ("EVERYONE_LIMIT",), 1, 20, True),
    "everyone.temps":       Setting("Durée sur laquelle on compte", "s", ("EVERYONE_WINDOW",), 10, DAY, True),
    "everyone.avertir":     Setting("Avertir dans le salon et automod-logs", "b", ("EVERYONE_WARN",), 0, 1),
    "everyone.webhook":     Setting("@everyone d'un webhook avant sa suppression", "n", ("WEBHOOK_EVERYONE_LIMIT",), 1, 10),
    "suppressions.limite":  Setting("Salons/rôles supprimés avant quarantaine", "n", ("RAID_RULES", "suppressions", "limit"), 1, 50, True),
    "suppressions.temps":   Setting("Durée sur laquelle on compte", "s", ("RAID_RULES", "suppressions", "window"), 10, DAY, True),
    "sanctions.limite":     Setting("Bans/kicks avant quarantaine", "n", ("RAID_RULES", "sanctions", "limit"), 1, 100, True),
    "sanctions.temps":      Setting("Durée sur laquelle on compte", "s", ("RAID_RULES", "sanctions", "window"), 10, DAY, True),
    "webhooks.limite":      Setting("Webhooks créés avant quarantaine", "n", ("RAID_RULES", "webhooks", "limit"), 1, 50, True),
    "webhooks.temps":       Setting("Durée sur laquelle on compte", "s", ("RAID_RULES", "webhooks", "window"), 10, DAY, True),
    "bots.limite":          Setting("Bots ajoutés avant quarantaine", "n", ("RAID_RULES", "bots", "limit"), 1, 20, True),
    "bots.temps":           Setting("Durée sur laquelle on compte", "s", ("RAID_RULES", "bots", "window"), 10, DAY, True),
    "purge.limite":         Setting("Membres purgés avant quarantaine", "n", ("PRUNE_LIMIT",), 1, 1000, True),
    "spam.avertir":         Setting("Messages avant l'avertissement", "n", ("SPAM_WARN",), 2, 24, True),
    "spam.limite":          Setting("Messages avant le mute", "n", ("SPAM_MESSAGES",), 3, 25, True),
    "spam.temps":           Setting("Durée sur laquelle on compte", "s", ("SPAM_SECONDS",), 2, 60, True),
    "spam.repetes":         Setting("Messages identiques avant le mute", "n", ("SPAM_DUPLICATES",), 3, 25, True),
    "spam.repetes_temps":   Setting("Durée pour les messages identiques", "s", ("SPAM_DUP_SECONDS",), 5, 300, True),
    "spam.mute":            Setting("Durée du mute", "s", ("SPAM_MUTE",), 10, 28 * DAY, True),
    "pings.message":        Setting("Membres pingués dans un message", "n", ("MAX_USER_MENTIONS",), 1, 50, True),
    "pings.roles":          Setting("Rôles pingués dans un message", "n", ("MAX_ROLE_MENTIONS",), 1, 50, True),
    "pings.limite":         Setting("Pings sur plusieurs messages", "n", ("PING_LIMIT",), 2, 50, True),
    "pings.temps":          Setting("Durée sur laquelle on compte", "s", ("PING_SECONDS",), 2, 600, True),
    "liens.mute":           Setting("Mute pour un lien d'arnaque", "s", ("SCAM_MUTE",), 10, 28 * DAY, True),
    "fautes.limite":        Setting("Suppressions automod avant mute", "n", ("STRIKES_BEFORE_MUTE",), 1, 20, True),
    "fautes.temps":         Setting("Durée sur laquelle on compte", "s", ("STRIKE_WINDOW",), 60, 7 * DAY, True),
    "fautes.mute":          Setting("Durée du mute", "s", ("STRIKE_MUTE",), 10, 28 * DAY, True),
    "arrivees.limite":      Setting("Arrivées avant l'alerte", "n", ("JOIN_RAID_LIMIT",), 3, 200),
    "arrivees.temps":       Setting("Durée sur laquelle on compte", "s", ("JOIN_RAID_WINDOW",), 5, 3600),
    "arrivees.auto":        Setting("Mode raid automatique", "b", ("JOIN_RAID_AUTO",), 0, 1),
    "raid.duree":           Setting("Durée du mode raid", "min", ("RAID_MODE_MINUTES",), 1, 1440),
    "raid.age":             Setting("Âge minimum du compte en mode raid", "j", ("RAID_MIN_ACCOUNT_DAYS",), 0, 365),
    "warns.limite":         Setting("Warns pour un big warn", "n", ("WARNS_PER_BIGWARN",), 1, 10),
    "warns.expiration":     Setting("Expiration d'un warn", "j", ("WARN_SIMPLE_EXPIRY_DAYS",), 1, 365),
    "bigwarn.expiration":   Setting("Expiration d'un big warn", "j", ("BIGWARN_EXPIRY_DAYS",), 1, 730),
    "bigwarn.mute1":        Setting("Mute du 1er big warn", "s", ("BIGWARN_MUTE_1",), 60, 365 * DAY),
    "bigwarn.mute2":        Setting("Mute du 2e big warn", "s", ("BIGWARN_MUTE_2",), 60, 365 * DAY),
    "bigwarn.ban":          Setting("Ban du 3e big warn", "s", ("BIGWARN_BAN",), 60, 365 * DAY),
    "invites.recompense":   Setting("Robux par invitation", "n", ("INVITE_REWARD_PER_INVITE",), 0, 1000),
    "invites.minimum":      Setting("Minimum pour un cashout", "n", ("INVITE_CASHOUT_MINIMUM",), 1, 100000),
    "invites.age":          Setting("Âge minimum du compte invité", "j", ("INVITE_MIN_ACCOUNT_AGE_DAYS",), 0, 365),
    "xp.min":               Setting("XP minimum par message", "n", ("XP_MIN",), 0, 1000),
    "xp.max":               Setting("XP maximum par message", "n", ("XP_MAX",), 0, 1000),
    "xp.cooldown":          Setting("Délai entre deux gains", "s", ("XP_COOLDOWN",), 1, 3600),
    "jeux.slots":           Setting("Délai entre deux slots", "s", ("SLOTS_COOLDOWN",), 1, DAY),
    "jeux.roulette":        Setting("Mute de la roulette", "s", ("ROULETTE_MUTE",), 10, DAY),
}
SETTING_GROUPS = {
    "everyone": "📢 @everyone", "suppressions": "🗑️ Suppressions", "sanctions": "🔨 Bans et kicks", "webhooks": "🪝 Webhooks",
    "bots": "🤖 Bots", "purge": "🧹 Purge", "spam": "💬 Spam", "pings": "🔔 Pings", "liens": "🔗 Liens",
    "fautes": "⚠️ Fautes automod", "arrivees": "👥 Arrivées", "raid": "🛡️ Mode raid", "warns": "⚠️ Warns",
    "bigwarn": "🚨 Big warns", "invites": "📨 Invitations", "xp": "📊 XP", "jeux": "🎮 Jeux",
}
TIME_UNITS = {"s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600, "j": DAY, "d": DAY}


def setting_get(key: str):
    path = SETTINGS[key].path
    value = globals()[path[0]]
    for part in path[1:]:
        value = value[part]
    return value


def setting_put(key: str, value):
    path = SETTINGS[key].path
    if len(path) == 1:
        globals()[path[0]] = value
        return
    target = globals()[path[0]]
    for part in path[1:-1]:
        target = target[part]
    target[path[-1]] = value


DEFAULT_SETTINGS = {key: setting_get(key) for key in SETTINGS}


def apply_settings():
    """Applique les réglages enregistrés (valeurs d'origine pour les autres)."""
    for key, default in DEFAULT_SETTINGS.items():
        setting_put(key, settings_overrides.get(key, default))


def human_time(seconds: int) -> str:
    seconds = int(seconds)
    parts = []
    for size, unit in ((DAY, "j"), (3600, "h"), (60, "min"), (1, "s")):
        if seconds >= size:
            parts.append(f"{seconds // size} {unit}")
            seconds %= size
    return " ".join(parts[:2]) or "0 s"


def format_setting(key: str, value) -> str:
    kind = SETTINGS[key].kind
    if kind == "b":
        return "oui" if value else "non"
    if kind == "s":
        return human_time(value)
    if kind == "min":
        return human_time(value * 60)
    if kind == "j":
        return f"{value} j"
    return str(value)


def parse_setting(key: str, text: str):
    """Convertit '10', '30s', '5m', '2h', '7j' ou 'oui' en valeur. Lève ValueError avec une explication."""
    s = SETTINGS[key]
    text = re.sub(r"\s+", "", text or "").lower()
    if s.kind == "b":
        if text in ("oui", "on", "yes", "true", "1"):
            return True
        if text in ("non", "off", "no", "false", "0"):
            return False
        raise ValueError("réponds par `oui` ou `non`")
    if s.kind == "n":
        if not re.fullmatch(r"\d{1,9}", text):
            raise ValueError("un nombre entier est attendu")
        value = int(text)
    else:
        size = {"s": 1, "min": 60, "j": DAY}[s.kind]
        m = re.fullmatch(r"(\d{1,9})(s|sec|m|min|h|j|d)?", text)
        if not m:
            raise ValueError("une durée est attendue : `30s`, `5m`, `2h` ou `7j`")
        if m.group(2):
            seconds = int(m.group(1)) * TIME_UNITS[m.group(2)]
            if seconds % size:
                raise ValueError("la durée doit être un nombre entier de " + ("minutes" if s.kind == "min" else "jours"))
            value = seconds // size
        elif s.kind == "j" or m.group(1) == "0":
            value = int(m.group(1))
        else:
            raise ValueError("précise l'unité : `30s`, `5m`, `2h` ou `7j`")
    if not s.lo <= value <= s.hi:
        raise ValueError(f"la valeur doit être entre {format_setting(key, s.lo)} et {format_setting(key, s.hi)}")
    return value


def setting_conflict(get):
    """Réglages incompatibles entre eux. get(clé) donne la valeur effective."""
    if get("spam.avertir") >= get("spam.limite"):
        return "`spam.avertir` doit être plus petit que `spam.limite`"
    if get("spam.avertir") >= get("spam.repetes"):
        return "`spam.avertir` doit être plus petit que `spam.repetes`"
    if get("xp.min") > get("xp.max"):
        return "`xp.min` ne peut pas dépasser `xp.max`"
    return None


def settings_embed(group: str = None):
    embed = discord.Embed(title="⚙️ Réglages", color=discord.Color.blurple())
    for name, title in SETTING_GROUPS.items():
        if group and name != group:
            continue
        lines = []
        for key, s in SETTINGS.items():
            if key.split(".")[0] != name:
                continue
            value = format_setting(key, setting_get(key))
            mark = " ✏️" if key in settings_overrides else ""
            lines.append(f"`{key}` : **{value}**{mark} — {s.label}" if group else f"`{key.split('.', 1)[1]}` **{value}**{mark}")
        embed.add_field(name=f"{title} ({name})", value=("\n" if group else " · ").join(lines), inline=False)
    if group:
        embed.set_footer(text=f"{COMMAND_PREFIX}config {group}.réglage valeur — ou reset pour revenir à l'origine")
    else:
        embed.description = (f"Détail : `{COMMAND_PREFIX}config spam`\nChanger : `{COMMAND_PREFIX}config spam.mute 10m`\n"
                             f"Revenir à l'origine : `{COMMAND_PREFIX}config spam.mute reset`\n✏️ = modifié")
    return embed


def change_setting(key: str, text: str):
    """Modifie un réglage général. Retourne (ancienne, nouvelle) valeur, lève ValueError avec une explication."""
    old = setting_get(key)
    new = DEFAULT_SETTINGS[key] if (text or "").strip().lower() == "reset" else parse_setting(key, text)
    problem = setting_conflict(lambda k: new if k == key else setting_get(k))
    if problem:
        raise ValueError(problem)
    if new == DEFAULT_SETTINGS[key]:
        settings_overrides.pop(key, None)
    else:
        settings_overrides[key] = new
    apply_settings()
    return old, new


@bot.command()
async def config(ctx, key: str = None, *, value: str = None):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    if key is None:
        if ctx.guild and ctx.guild.id == MAIN_SERVER_ID:
            await open_panel(ctx, page="general")
            return
        return await ctx.send(embed=settings_embed())
    key = key.lower()
    if key == "liste":
        return await ctx.send(embed=settings_embed())
    if key in SETTING_GROUPS and value is None:
        return await ctx.send(embed=settings_embed(key))
    if key not in SETTINGS:
        close = difflib.get_close_matches(key, list(SETTINGS) + list(SETTING_GROUPS), n=1, cutoff=0.5)
        hint = f" Tu voulais dire `{close[0]}` ?" if close else ""
        return await reply_error(ctx, f"❌ Réglage inconnu.{hint}\nListe : `{COMMAND_PREFIX}config liste`")
    if value is None:
        return await ctx.send(embed=settings_embed(key.split(".")[0]))
    try:
        old, new = change_setting(key, value)
    except ValueError as e:
        return await reply_error(ctx, f"❌ `{key}` : {e}.")
    saved = await store.sync("state")
    await ctx.send(
        f"✅ `{key}` ({SETTINGS[key].label}) : **{format_setting(key, old)}** → **{format_setting(key, new)}**"
        + ("" if saved else "\n⚠️ Pas encore enregistré (base indisponible), nouvel essai automatique."))

# ==========================================
# COMMANDE PERMS
# ==========================================

def change_rules(user_id, action: str, value: str) -> str:
    """Applique une modification. Retourne le texte de confirmation, lève ValueError avec une explication."""
    uid = str(user_id)
    rules = copy.deepcopy(member_rules.get(uid, {}))
    words = [w for w in re.split(r"[\s,]+", value or "") if w]
    command_names = {c.name.lower(): c.name for c in bot.commands}

    if action == "reset":
        member_rules.pop(uid, None)
        return "toutes les règles personnelles ont été retirées"

    if action == "limite":
        if len(words) < 2 or words[0].lower() not in SETTINGS:
            raise ValueError("utilise `limite <réglage> <valeur>`, par exemple `limite spam.limite 10`")
        key = words[0].lower()
        if not SETTINGS[key].personal:
            raise ValueError(f"`{key}` est un réglage général : utilise `{COMMAND_PREFIX}config`")
        limits = rules.setdefault("limits", {})
        if words[1].lower() == "reset":
            limits.pop(key, None)
            done = f"`{key}` revient à la valeur générale"
        else:
            limits[key] = parse_setting(key, "".join(words[1:]))
            done = f"`{key}` = {format_setting(key, limits[key])}"
        problem = setting_conflict(lambda k: limits.get(k, setting_get(k)))
        if problem:
            raise ValueError(problem)
    elif action in ("exempter", "surveiller", "autoriser", "interdire", "normal"):
        if not words:
            raise ValueError("il manque le nom de la protection ou de la commande")
        for word in words:
            low = word.lower()
            lists = {n: rules.setdefault(n, []) for n in ("exempt", "strict", "allow", "deny")}

            def put(target, names, *others):
                for item in names:
                    for other in others:
                        if item in lists[other]:
                            lists[other].remove(item)
                    if target and item not in lists[target]:
                        lists[target].append(item)

            if action in ("exempter", "surveiller"):
                if low != "tout" and low not in PROTECTIONS:
                    raise ValueError(f"protection inconnue : `{low[:30]}`. Choix : {', '.join(PROTECTIONS)}, tout")
                names = list(PROTECTIONS) if low == "tout" else [low]
                if action == "surveiller":
                    names = [n for n in names if n in RULE_NAMES.values()]
                    if not names:
                        raise ValueError("`surveiller` concerne seulement spam, liens, invitations et pings (le staff en est dispensé) ; "
                                         "les autres protections surveillent déjà tout le monde")
                    put("strict", names, "exempt")
                else:
                    put("exempt", names, "strict")
            elif action == "normal" and low == "tout":
                for n in lists:
                    rules[n] = []
            elif action == "normal" and low in PROTECTIONS:
                put(None, [low], "exempt", "strict")
            else:
                name = command_names.get(low)
                if not name:
                    raise ValueError(f"commande inconnue : `{low[:30]}`")
                if name in OWNER_COMMANDS:
                    raise ValueError(f"`{name}` reste réservée au propriétaire")
                if action == "autoriser":
                    if name not in STAFF_COMMANDS:
                        raise ValueError(f"`{name}` est déjà ouverte à tous")
                    put("allow", [name], "deny")
                elif action == "interdire":
                    put("deny", [name], "allow")
                else:
                    put(None, [name], "allow", "deny")
        done = f"{action} : {', '.join(words)}"
    else:
        raise ValueError("action inconnue. Choix : exempter, surveiller, autoriser, interdire, normal, limite, reset")

    rules = {k: v for k, v in rules.items() if v}
    if rules:
        member_rules[uid] = rules
    else:
        member_rules.pop(uid, None)
    return done


def perms_embed(guild, user):
    rules, member = rules_of(user.id), guild.get_member(user.id)
    embed = discord.Embed(title=f"🎛️ Règles de {user.display_name}", color=discord.Color.blurple())
    if user.id in safe_users:
        embed.description = f"🛡️ **En liste blanche** (`{COMMAND_PREFIX}safe`) : ignoré(e) par toutes les protections."

    def lines(name, empty):
        return ", ".join(f"`{x}`" for x in rules.get(name, [])) or empty
    embed.add_field(name="✅ Dispensé(e) de", value=lines("exempt", "rien"), inline=False)
    embed.add_field(name="👁️ Surveillé(e) même si staff", value=lines("strict", "rien"), inline=False)
    embed.add_field(name="➕ Commandes autorisées en plus", value=lines("allow", "aucune"), inline=False)
    embed.add_field(name="🚫 Commandes interdites", value=lines("deny", "aucune")[:1000], inline=False)
    limits = [f"`{k}` : **{format_setting(k, v)}** (général : {format_setting(k, setting_get(k))})"
              for k, v in rules.get("limits", {}).items() if k in SETTINGS]
    embed.add_field(name="⏱️ Limites personnelles", value="\n".join(limits)[:1000] or "aucune", inline=False)
    channels = [f"<#{cid}>" for cid in rules.get("channels", {})]
    embed.add_field(name="📺 Accès réglés dans ces salons", value=" ".join(channels)[:1000] or "aucun", inline=False)
    if member:
        p = member.guild_permissions
        has = [label for perm, label in IMPORTANT_PERMISSIONS.items() if getattr(p, perm, False)]
        embed.add_field(name="🔎 Permissions Discord (données par ses rôles)", value=", ".join(has) or "aucune particulière", inline=False)
    embed.set_footer(text=f"{COMMAND_PREFIX}perms @user exempter/surveiller/autoriser/interdire/normal/limite/reset")
    return embed


def clean_rules(user_id):
    uid = str(user_id)
    rules = {k: v for k, v in member_rules.get(uid, {}).items() if v}
    if rules:
        member_rules[uid] = rules
    else:
        member_rules.pop(uid, None)


async def clear_channel_rules(guild, user):
    """Retire de Discord les accès aux salons réglés avec PermsConfig (sauf pendant une quarantaine)."""
    if in_quarantine(user.id):
        return
    for cid in list(rules_of(user.id).get("channels", {})):
        channel = guild.get_channel(int(cid))
        if channel:
            try:
                await channel.set_permissions(user, overwrite=None, reason="Règles personnelles réinitialisées")
            except Exception:
                pass


async def reapply_channel_rules(guild, member):
    """Remet les accès réglés avec PermsConfig (une quarantaine les efface)."""
    for cid, (allow, deny) in list(rules_of(member.id).get("channels", {}).items()):
        channel = guild.get_channel(int(cid))
        if channel:
            overwrite = discord.PermissionOverwrite.from_pair(discord.Permissions(allow), discord.Permissions(deny))
            try:
                await channel.set_permissions(member, overwrite=overwrite, reason="Règles personnelles")
            except Exception:
                pass

# ==========================================
# PANNEAU GRAPHIQUE (PermsConfig)
# ==========================================
# Discord limite un panneau à 5 lignes et 25 choix par menu : tout est donc réparti en pages.

PANEL_PAGES = {
    "home":        ("🏠", "Résumé", "Vue d'ensemble, liste blanche, réinitialisation"),
    "protections": ("🛡️", "Protections", "Ce que l'anti-raid et l'automod ignorent"),
    "limits":      ("⏱️", "Limites et durées", "Ses propres limites et durées"),
    "commands":    ("⌨️", "Commandes du bot", "Commandes autorisées ou interdites"),
    "roles":       ("🎭", "Rôles Discord", "Ajouter ou retirer des rôles"),
    "channels":    ("📺", "Accès aux salons", "Voir, écrire, parler... salon par salon"),
    "start":       ("👤", "Choisir un membre", "Ouvrir le panneau de quelqu'un d'autre"),
    "general":     ("⚙️", "Réglages généraux", "Limites et durées pour tout le monde"),
}
USER_PAGES = ("home", "protections", "limits", "commands", "roles", "channels")
PROTECTION_BUTTONS = {
    "everyone": "@everyone", "spam": "Spam", "liens": "Liens", "invitations": "Invitations", "pings": "Pings",
    "suppressions": "Suppressions", "sanctions": "Bans et kicks", "webhooks": "Webhooks", "bots": "Bots", "purge": "Purge",
}
PROTECTION_STATES = {
    "normal": ("⚪", "surveillé normalement", discord.ButtonStyle.secondary),
    "exempt": ("✅", "dispensé", discord.ButtonStyle.success),
    "strict": ("👁️", "surveillé même si staff", discord.ButtonStyle.primary),
}
CHANNEL_PERMS = {
    "view_channel": "Voir", "send_messages": "Écrire", "attach_files": "Fichiers", "embed_links": "Aperçus de liens",
    "add_reactions": "Réactions", "read_message_history": "Historique", "mention_everyone": "@everyone",
    "manage_messages": "Gérer messages", "connect": "Se connecter", "speak": "Parler",
}
CHANNEL_STATES = {
    None: ("⚪", discord.ButtonStyle.secondary),
    True: ("✅", discord.ButtonStyle.success),
    False: ("⛔", discord.ButtonStyle.danger),
}
IMPORTANT_PERMISSIONS = {
    "administrator": "Administrateur", "manage_guild": "Gérer le serveur", "manage_roles": "Gérer les rôles",
    "manage_channels": "Gérer les salons", "manage_webhooks": "Gérer les webhooks", "ban_members": "Bannir",
    "kick_members": "Expulser", "moderate_members": "Exclure temporairement", "manage_messages": "Gérer les messages",
    "manage_nicknames": "Gérer les pseudos", "mention_everyone": "Mentionner @everyone", "view_audit_log": "Voir les logs",
}
CHOICES = {
    "n": (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 250, 300, 500, 750, 1000,
          2000, 5000, 10000, 50000, 100000),
    "s": (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 45, 60, 90, 120, 180, 300, 600, 900, 1200, 1800, 2700, 3600, 7200, 10800,
          21600, 43200, DAY, 2 * DAY, 3 * DAY, 7 * DAY, 14 * DAY, 28 * DAY, 60 * DAY, 90 * DAY, 180 * DAY, 365 * DAY),
    "min": (1, 2, 3, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 480, 720, 1440),
    "j": (0, 1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 270, 365, 730),
}
PANEL_FOOTER = "Réservé au propriétaire · le panneau se ferme après 15 min sans clic"


def setting_text(key: str, value) -> str:
    """Valeur sous la forme acceptée par parse_setting."""
    kind = SETTINGS[key].kind
    if kind == "b":
        return "oui" if value else "non"
    return f"{value}" + {"n": "", "s": "s", "min": "m", "j": "j"}[kind]


def value_choices(key: str, current, reference) -> list:
    """25 valeurs au plus à proposer dans le menu : les plus proches de la valeur actuelle."""
    s = SETTINGS[key]
    if s.kind == "b":
        return [True, False]
    must = {current, reference}
    others = sorted({v for v in CHOICES[s.kind] if s.lo <= v <= s.hi} - must,
                    key=lambda v: abs(math.log((v + 1) / (current + 1))))
    return sorted(must | set(others[:25 - len(must)]))


def member_commands() -> list:
    """Commandes ouvertes à tous les membres."""
    return sorted((c.name for c in bot.commands if c.name not in OWNER_COMMANDS and c.name not in STAFF_COMMANDS), key=str.lower)


class ValueModal(discord.ui.Modal):
    def __init__(self, panel, key: str, general: bool):
        super().__init__(title="Autre valeur", timeout=300)
        s = SETTINGS[key]
        example = {"n": "10", "s": "30s, 5m, 2h, 7j", "min": "15m, 1h", "j": "7", "b": "oui ou non"}[s.kind]
        self.panel, self.key, self.general = panel, key, general
        self.field = discord.ui.TextInput(
            label=s.label[:45], max_length=20,
            placeholder=f"Ex : {example} (de {format_setting(key, s.lo)} à {format_setting(key, s.hi)})"[:100])
        self.add_item(self.field)

    async def on_submit(self, interaction):
        await self.panel.set_value(interaction, self.key, self.field.value, self.general)


class PermsPanel(discord.ui.View):
    """Panneau graphique : règles d'un membre (user), ou réglages généraux."""

    def __init__(self, guild, user=None, page: str = None):
        super().__init__(timeout=900)
        self.guild, self.user = guild, user
        self.page = page or ("home" if user else "start")
        self.member = None
        self.group = self.key = None        # page limites / réglages généraux
        self.channel_id = self.overwrite = None
        self.command_page = 0
        self.pending = None                 # (texte, action) en attente de confirmation
        self.notice = None
        self.message = None
        self.lock = asyncio.Lock()
        self.redraw()

    # ---------- outils

    async def interaction_check(self, interaction):
        if interaction.user.id != OWNER_ID:
            await interaction.response.send_message("❌ Réservé au propriétaire.", ephemeral=True)
            return False
        return True

    async def on_timeout(self):
        if self.message:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass

    def add_button(self, name, label, callback, style=discord.ButtonStyle.secondary, row=None, disabled=False):
        button = discord.ui.Button(label=label[:80], style=style, row=row, disabled=disabled, custom_id=f"pp:{self.page}:{name}"[:100])
        button.callback = callback
        self.add_item(button)

    def add_menu(self, select, callback):
        async def run(interaction):
            await callback(interaction, list(select.values))
        select.callback = run
        self.add_item(select)

    def add_select(self, name, placeholder, options, callback, row, multi=False):
        if not options:
            return
        self.add_menu(discord.ui.Select(
            placeholder=placeholder[:150], options=options[:25], row=row, custom_id=f"pp:{self.page}:{name}"[:100],
            min_values=0 if multi else 1, max_values=len(options[:25]) if multi else 1), callback)

    def redraw(self, member=None):
        self.member = member or (self.guild.get_member(self.user.id) if self.user else None)
        self.clear_items()
        if self.pending:
            self.add_button("yes", "✅ Confirmer", self.on_confirm, discord.ButtonStyle.danger, 0)
            self.add_button("no", "Annuler", self.on_cancel, discord.ButtonStyle.secondary, 0)
            return
        pages = (USER_PAGES if self.user else ()) + ("start", "general")
        options = [discord.SelectOption(label=PANEL_PAGES[p][1], description=PANEL_PAGES[p][2][:100], emoji=PANEL_PAGES[p][0],
                                        value=p, default=p == self.page) for p in pages]
        options.append(discord.SelectOption(label="Fermer le panneau", emoji="✖️", value="close"))
        self.add_select("nav", "Changer de page...", options, self.on_nav, 0)
        getattr(self, f"build_{self.page}")()

    def embed(self):
        if self.pending:
            embed = discord.Embed(title="❓ Confirmer", description=self.pending[0], color=discord.Color.red())
        else:
            embed = getattr(self, f"embed_{self.page}")()
        if self.notice:
            embed.description = f"{self.notice}\n\n{embed.description or ''}"[:4000]
            self.notice = None
        if self.user and (self.pending or self.page in USER_PAGES):
            embed.set_author(name=str(self.user.display_name)[:250], icon_url=self.user.display_avatar.url)
        embed.set_footer(text=PANEL_FOOTER)
        return embed

    def page_embed(self, description):
        icon, title, _ = PANEL_PAGES[self.page]
        return discord.Embed(title=f"{icon} {title}", description=description, color=discord.Color.blurple())

    async def show(self, interaction):
        self.redraw()
        await interaction.response.edit_message(embed=self.embed(), view=self)

    async def show_deferred(self, interaction, member=None):
        self.redraw(member)
        await interaction.edit_original_response(embed=self.embed(), view=self)

    async def log(self, text):
        who = f"{self.user} (`{self.user.id}`)" if self.user and self.page != "general" else "réglages généraux"
        try:
            await send_log(f"🎛️ **PermsConfig** — {who} : {text}"[:1900])
        except discord.HTTPException:
            pass

    async def save(self, interaction, collection, text):
        """Enregistre après l'affichage, pour répondre à Discord dans les 3 secondes."""
        if not await store.sync(collection):
            try:
                await interaction.followup.send(
                    "⚠️ Pas encore enregistré (base indisponible), nouvel essai automatique.", ephemeral=True)
            except discord.HTTPException:
                pass
        await self.log(text)

    async def apply(self, interaction, action, value):
        try:
            done = change_rules(self.user.id, action, value)
        except ValueError as e:
            self.notice = f"❌ {e}."
            return await self.show(interaction)
        self.notice = f"✅ {done}"
        await self.show(interaction)
        await self.save(interaction, "member_rules", done)

    def ask(self, text, action):
        self.pending = (text, action)

    async def on_confirm(self, interaction):
        if not self.pending:
            return await self.show(interaction)
        action, self.pending = self.pending[1], None
        await action(interaction)

    async def on_cancel(self, interaction):
        self.pending = None
        self.notice = "Annulé, rien n'a changé."
        await self.show(interaction)

    async def on_nav(self, interaction, values):
        page = values[0] if values else self.page
        if page == "close":
            self.stop()
            return await interaction.response.edit_message(content="✖️ Panneau fermé.", embed=None, view=None)
        self.page = page
        self.group = self.key = self.channel_id = self.overwrite = None
        self.command_page = 0
        await self.show(interaction)

    def blocked(self):
        """Raison pour laquelle on ne peut pas toucher aux rôles et salons de ce membre, ou None."""
        if self.member is None:
            return "❌ Cette personne n'est pas sur le serveur : ses rôles et ses accès ne peuvent pas être modifiés."
        if in_quarantine(self.user.id):
            return f"🔒 Cette personne est en quarantaine. Libère-la d'abord avec `{COMMAND_PREFIX}safe` ou le bouton de restauration."
        return None

    # ---------- choisir un membre

    def add_user_menu(self, row):
        self.add_menu(discord.ui.UserSelect(placeholder="👤 Choisir un membre...", row=row, custom_id=f"pp:{self.page}:user"), self.on_pick)

    def build_start(self):
        self.add_user_menu(1)
        options = []
        for uid in list(member_rules)[:25]:
            member = self.guild.get_member(int(uid))
            options.append(discord.SelectOption(label=(member.display_name if member else f"Parti ({uid})")[:100], value=uid,
                                                description=f"{sum(len(v) for v in member_rules[uid].values())} règle(s)"))
        self.add_select("known", "📋 Membres qui ont déjà des règles...", options, self.on_pick, 2)

    def embed_start(self):
        return self.page_embed(
            "Choisis un membre pour gérer **ses** protections, limites, commandes, rôles et salons.\n\n"
            "Pour changer les limites et durées de **tout le monde**, choisis la page **Réglages généraux** dans le premier menu.")

    async def on_pick(self, interaction, values):
        user = values[0]
        if isinstance(user, str):
            uid = int(user)
            user = self.guild.get_member(uid) or bot.get_user(uid)
            if user is None:
                try:
                    user = await bot.fetch_user(uid)
                except discord.HTTPException:
                    self.notice = "❌ Ce compte est introuvable."
                    return await self.show(interaction)
        else:
            user = self.guild.get_member(user.id) or user
        if user.id in (OWNER_ID, bot.user.id):
            self.notice = "ℹ️ Le propriétaire et le bot ont déjà tous les droits."
            return await self.show(interaction)
        self.user, self.page = user, "home"
        self.group = self.key = self.channel_id = self.overwrite = None
        await self.show(interaction)

    # ---------- résumé

    def build_home(self):
        trusted = self.user.id in safe_users
        self.add_button("safe", "🛡️ Retirer de la liste blanche" if trusted else "🛡️ Mettre en liste blanche", self.on_safe,
                        discord.ButtonStyle.secondary if trusted else discord.ButtonStyle.success, 1)
        self.add_button("reset", "♻️ Tout réinitialiser", self.on_reset, discord.ButtonStyle.danger, 1,
                        disabled=str(self.user.id) not in member_rules)
        self.add_user_menu(2)

    def embed_home(self):
        return perms_embed(self.guild, self.user)

    async def on_safe(self, interaction):
        if self.user.id in safe_users:
            return await self.run_safe(interaction, False)
        if self.blocked():
            self.notice = self.blocked()
            return await self.show(interaction)
        self.ask(f"Mettre {self.user.mention} en **liste blanche** ?\n\nL'anti-raid et l'automod l'ignoreront **complètement**, "
                 f"même s'il supprime tous les salons. Pour un seul droit, utilise plutôt la page **Protections**.",
                 lambda i: self.run_safe(i, True))
        await self.show(interaction)

    async def run_safe(self, interaction, value):
        (safe_users.add if value else safe_users.discard)(self.user.id)
        done = "mis(e) en liste blanche" if value else "retiré(e) de la liste blanche"
        self.notice = f"✅ {done}"
        await self.show(interaction)
        await self.save(interaction, "safe_users", done)

    async def on_reset(self, interaction):
        self.ask(f"Effacer **toutes** les règles de {self.user.mention} (protections, limites, commandes, accès aux salons) ?\n\n"
                 f"Ses rôles et la liste blanche ne changent pas.", self.run_reset)
        await self.show(interaction)

    async def run_reset(self, interaction):
        await interaction.response.defer()
        async with self.lock:
            await clear_channel_rules(self.guild, self.member or self.user)
            done = change_rules(self.user.id, "reset", "")
        self.notice = f"✅ {done}"
        await self.show_deferred(interaction)
        await self.save(interaction, "member_rules", done)

    # ---------- protections

    def protection_state(self, name):
        rules = rules_of(self.user.id)
        return "exempt" if name in rules.get("exempt", ()) else "strict" if name in rules.get("strict", ()) else "normal"

    def build_protections(self):
        for i, (name, label) in enumerate(PROTECTION_BUTTONS.items()):
            icon, _, style = PROTECTION_STATES[self.protection_state(name)]
            self.add_button(name, f"{icon} {label}", partial(self.on_protection, name), style, 1 + i // 5)
        self.add_button("all", "✅ Tout dispenser", partial(self.on_protections, "exempter", "tout"), discord.ButtonStyle.success, 3)
        self.add_button("none", "⚪ Tout remettre à normal", partial(self.on_protections, "normal", " ".join(PROTECTIONS)), row=3)

    def embed_protections(self):
        lines = []
        for name, label in PROTECTION_BUTTONS.items():
            icon, text, _ = PROTECTION_STATES[self.protection_state(name)]
            lines.append(f"{icon} **{label}** — {PROTECTIONS[name] if icon == '✅' else text}")
        head = "Clique sur un bouton pour changer : ⚪ normal → ✅ dispensé"
        head += "\n💬 Spam, liens, invitations et pings ont un 3ᵉ état : 👁️ surveillé même si staff (le staff en est dispensé d'office)."
        if self.user.id in safe_users:
            head += "\n\n🛡️ **En liste blanche** : tout est déjà ignoré, ces réglages n'ont pas d'effet."
        return self.page_embed(head + "\n\n" + "\n".join(lines))

    async def on_protection(self, name, interaction):
        state = self.protection_state(name)
        if state == "normal":
            action = "exempter"
        elif state == "exempt" and name in RULE_NAMES.values():
            action = "surveiller"
        else:
            action = "normal"
        await self.apply(interaction, action, name)

    async def on_protections(self, action, value, interaction):
        await self.apply(interaction, action, value)

    # ---------- limites (membre) et réglages généraux

    def current(self, key):
        return setting_get(key) if self.page == "general" else rule_value(self.user.id, key)

    def keys(self, group=None):
        return [k for k, s in SETTINGS.items()
                if (self.page == "general" or s.personal) and (group is None or k.split(".")[0] == group)]

    def build_settings(self):
        groups = list(dict.fromkeys(k.split(".")[0] for k in self.keys()))
        self.add_select("group", "1. Choisis une catégorie...", [
            discord.SelectOption(label=SETTING_GROUPS[g][SETTING_GROUPS[g].index(" ") + 1:], emoji=SETTING_GROUPS[g].split(" ")[0],
                                 value=g, default=g == self.group) for g in groups], self.on_group, 1)
        if not self.group:
            return
        self.add_select(f"key:{self.group}", "2. Choisis un réglage...", [
            discord.SelectOption(label=SETTINGS[k].label[:100], value=k, default=k == self.key,
                                 description=f"Actuel : {format_setting(k, self.current(k))}"[:100]) for k in self.keys(self.group)],
            self.on_key, 2)
        limits = rules_of(self.user.id).get("limits", {}) if self.user and self.page == "limits" else {}
        if self.key:
            now = self.current(self.key)
            reference = DEFAULT_SETTINGS[self.key] if self.page == "general" else setting_get(self.key)
            word = "origine" if self.page == "general" else "valeur générale"
            self.add_select(f"value:{self.key}", "3. Choisis une valeur...", [
                discord.SelectOption(label=format_setting(self.key, v), value=setting_text(self.key, v), default=v == now,
                                     description=" · ".join(t for t, ok in (("actuel", v == now), (word, v == reference)) if ok) or None)
                for v in value_choices(self.key, now, reference)], self.on_value, 3)
            self.add_button("other", "✏️ Autre valeur", self.on_other, discord.ButtonStyle.primary, 4)
            changed = self.key in (settings_overrides if self.page == "general" else limits)
            self.add_button("back", "↩️ Valeur d'origine" if self.page == "general" else "↩️ Valeur générale", self.on_back, row=4, disabled=not changed)
        if limits:
            self.add_button("clear", "♻️ Effacer toutes ses limites", self.on_clear_limits, discord.ButtonStyle.danger, 4)

    build_limits = build_general = build_settings

    def setting_lines(self, keys):
        lines = []
        for k in keys:
            value = format_setting(k, self.current(k))
            if self.page == "general":
                extra = f" ✏️ (origine : {format_setting(k, DEFAULT_SETTINGS[k])})" if k in settings_overrides else ""
            else:
                extra = f" ✏️ (général : {format_setting(k, setting_get(k))})" if k in rules_of(self.user.id).get("limits", {}) else ""
            lines.append(f"{'▶️' if k == self.key else '▫️'} {SETTINGS[k].label} : **{value}**{extra}")
        return lines

    def embed_limits(self):
        if not self.group:
            own = [k for k in rules_of(self.user.id).get("limits", {}) if k in SETTINGS]
            return self.page_embed("Choisis une catégorie, puis un réglage, puis une valeur.\n\n**Ses limites personnelles :**\n"
                                   + ("\n".join(self.setting_lines(own))[:3000] or "*aucune, il/elle suit les réglages généraux*"))
        return self.embed_group()

    def embed_general(self):
        if not self.group:
            own = [k for k in SETTINGS if k in settings_overrides]
            return self.page_embed("Ces réglages s'appliquent à **tout le monde**. Choisis une catégorie, puis un réglage, puis une valeur.\n\n"
                                   "**Réglages modifiés :**\n" + ("\n".join(self.setting_lines(own))[:3000] or "*aucun, tout est d'origine*"))
        return self.embed_group()

    def embed_group(self):
        text = f"### {SETTING_GROUPS[self.group]}\n" + "\n".join(self.setting_lines(self.keys(self.group)))
        if self.key:
            s = SETTINGS[self.key]
            text += f"\n\nPossible : de **{format_setting(self.key, s.lo)}** à **{format_setting(self.key, s.hi)}**" if s.kind != "b" else ""
        else:
            text += "\n\nChoisis maintenant un réglage."
        return self.page_embed(text)

    async def on_group(self, interaction, values):
        self.group, self.key = values[0], None
        own = self.keys(self.group)
        if len(own) == 1:
            self.key = own[0]
        await self.show(interaction)

    async def on_key(self, interaction, values):
        self.key = values[0]
        await self.show(interaction)

    async def on_value(self, interaction, values):
        await self.set_value(interaction, self.key, values[0], self.page == "general")

    async def on_other(self, interaction):
        await interaction.response.send_modal(ValueModal(self, self.key, self.page == "general"))

    async def on_back(self, interaction):
        await self.set_value(interaction, self.key, "reset", self.page == "general")

    async def set_value(self, interaction, key, text, general):
        try:
            if general:
                old, new = change_setting(key, text)
                done = f"{SETTINGS[key].label} : {format_setting(key, old)} → {format_setting(key, new)}"
            else:
                change_rules(self.user.id, "limite", f"{key} {text}")
                done = f"{SETTINGS[key].label} : {format_setting(key, rule_value(self.user.id, key))}"
        except ValueError as e:
            self.notice = f"❌ {e}."
            return await self.show(interaction)
        self.notice = f"✅ {done}"
        await self.show(interaction)
        await self.save(interaction, "state" if general else "member_rules", f"{done} (`{key}`)")

    async def on_clear_limits(self, interaction):
        self.ask(f"Effacer toutes les limites personnelles de {self.user.mention} ?", self.run_clear_limits)
        await self.show(interaction)

    async def run_clear_limits(self, interaction):
        member_rules.get(str(self.user.id), {}).pop("limits", None)
        clean_rules(self.user.id)
        self.notice = "✅ toutes ses limites ont été effacées"
        await self.show(interaction)
        await self.save(interaction, "member_rules", "limites effacées")

    # ---------- commandes

    def command_options(self, names, chosen):
        return [discord.SelectOption(label=n, value=n, default=n in chosen,
                                     description=f"{COMMAND_PREFIX}{n} {USAGES.get(n, '')}".strip()[:100]) for n in names]

    def build_commands(self):
        rules = rules_of(self.user.id)
        allow, deny = rules.get("allow", []), rules.get("deny", [])
        self.add_select("allow", "➕ Commandes staff autorisées en plus...", self.command_options(STAFF_COMMANDS, allow),
                        partial(self.set_commands, "allow", STAFF_COMMANDS), 1, multi=True)
        self.add_select("denystaff", "🚫 Commandes staff interdites...", self.command_options(STAFF_COMMANDS, deny),
                        partial(self.set_commands, "deny", STAFF_COMMANDS), 2, multi=True)
        names = member_commands()
        pages = max(1, math.ceil(len(names) / 25))
        self.command_page %= pages
        part = names[self.command_page * 25:(self.command_page + 1) * 25]
        self.add_select(f"denymember{self.command_page}", "🚫 Commandes membres interdites...", self.command_options(part, deny),
                        partial(self.set_commands, "deny", part), 3, multi=True)
        if pages > 1:
            self.add_button("next", f"Commandes membres : page {self.command_page + 1}/{pages} ▶", self.on_next_commands, discord.ButtonStyle.primary, 4)
        self.add_button("normal", "♻️ Remettre les commandes à normal", self.on_reset_commands, discord.ButtonStyle.danger, 4, disabled=not (allow or deny))

    def embed_commands(self):
        rules = rules_of(self.user.id)
        embed = self.page_embed(
            "Dans chaque menu, coche les commandes voulues puis clique à côté pour valider. Décocher annule.\n"
            "Les commandes du propriétaire ne peuvent être données à personne.")
        embed.add_field(name="➕ Autorisées en plus", value=", ".join(f"`{c}`" for c in rules.get("allow", [])) or "aucune", inline=False)
        embed.add_field(name="🚫 Interdites", value=(", ".join(f"`{c}`" for c in rules.get("deny", [])) or "aucune")[:1000], inline=False)
        return embed

    async def set_commands(self, target, scope, interaction, values):
        uid = str(self.user.id)
        rules = copy.deepcopy(member_rules.get(uid, {}))
        other = "deny" if target == "allow" else "allow"
        values = [c for c in scope if c in values and c not in OWNER_COMMANDS]
        rules[target] = [c for c in rules.get(target, []) if c not in scope] + values
        rules[other] = [c for c in rules.get(other, []) if c not in values]
        member_rules[uid] = rules
        clean_rules(uid)
        done = ("autorisées" if target == "allow" else "interdites") + " : " + (", ".join(rules[target]) or "aucune")
        self.notice = f"✅ Commandes {done}"[:500]
        await self.show(interaction)
        await self.save(interaction, "member_rules", f"commandes {done}")

    async def on_next_commands(self, interaction):
        self.command_page += 1
        await self.show(interaction)

    async def on_reset_commands(self, interaction):
        rules = member_rules.get(str(self.user.id), {})
        rules.pop("allow", None)
        rules.pop("deny", None)
        clean_rules(self.user.id)
        self.notice = "✅ commandes remises à normal"
        await self.show(interaction)
        await self.save(interaction, "member_rules", "commandes remises à normal")

    # ---------- rôles Discord

    def can_give(self, role):
        return (role is not None and not role.managed and role != self.guild.default_role
                and role.id not in (MUTED_ROLE_ID, RAIDER_ROLE_ID) and role < self.guild.me.top_role)

    def build_roles(self):
        if self.blocked():
            return
        own = [r for r in reversed(self.member.roles) if self.can_give(r)][:25]
        self.add_select("remove", "➖ Retirer des rôles...", [
            discord.SelectOption(label=r.name[:100], value=str(r.id)) for r in own], self.on_remove_roles, 1, multi=True)
        self.add_menu(discord.ui.RoleSelect(placeholder="➕ Ajouter des rôles...", min_values=1, max_values=10, row=2,
                                            custom_id=f"pp:{self.page}:add"), self.on_add_roles)

    def embed_roles(self):
        if self.blocked():
            return self.page_embed(self.blocked())
        roles = [r.mention for r in reversed(self.member.roles) if r != self.guild.default_role]
        perms_list = [label for p, label in IMPORTANT_PERMISSIONS.items() if getattr(self.member.guild_permissions, p, False)]
        embed = self.page_embed(
            "Les permissions Discord viennent des rôles. Muted et Raider se gèrent avec `mute` et `quarantine`, "
            "et je ne peux pas toucher aux rôles au-dessus du mien.")
        embed.add_field(name="Ses rôles", value=" ".join(roles)[:1000] or "aucun", inline=False)
        embed.add_field(name="Permissions importantes que ça lui donne", value=", ".join(perms_list) or "aucune", inline=False)
        return embed

    async def on_add_roles(self, interaction, values):
        if self.blocked():
            return await self.show(interaction)
        picked = [self.guild.get_role(r.id) for r in values]
        add = [r for r in picked if self.can_give(r) and r not in self.member.roles]
        refused = [r.name for r in picked if r and not self.can_give(r)]
        note = f"\n⚠️ Impossible à donner : {', '.join(refused)}"[:500] if refused else ""
        if not add:
            self.notice = "ℹ️ Rien à ajouter." + note
            return await self.show(interaction)
        danger = sorted({label for r in add for p, label in IMPORTANT_PERMISSIONS.items()
                         if p in DANGEROUS_PERMISSIONS and getattr(r.permissions, p, False)})
        if danger:
            self.ask(f"Donner **{', '.join(r.name for r in add)}** à {self.user.mention} ?\n\n"
                     f"⚠️ Ça lui donne : **{', '.join(danger)}**.", lambda i: self.run_roles(i, add, [], note))
            return await self.show(interaction)
        await self.run_roles(interaction, add, [], note)

    async def on_remove_roles(self, interaction, values):
        roles = [self.guild.get_role(int(v)) for v in values]
        await self.run_roles(interaction, [], [r for r in roles if self.can_give(r)], "")

    async def run_roles(self, interaction, add, remove, note):
        await interaction.response.defer()
        async with self.lock:
            fresh = None
            if self.blocked() or not (add or remove):
                self.notice = self.blocked() or "ℹ️ Rien à changer."
                return await self.show_deferred(interaction)
            names = ", ".join([f"+{r.name}" for r in add] + [f"-{r.name}" for r in remove])
            try:
                reason = f"PermsConfig par {interaction.user}"
                if add:
                    await self.member.add_roles(*add, reason=reason)
                if remove:
                    await self.member.remove_roles(*remove, reason=reason)
                self.notice, done = f"✅ Rôles : {names}{note}"[:1000], True
            except discord.HTTPException:
                self.notice, done = "❌ Discord refuse : vérifie que mon rôle est assez haut et que j'ai **Gérer les rôles**.", False
            try:
                fresh = await self.guild.fetch_member(self.user.id)     # rôles à jour sans attendre le cache
            except discord.HTTPException:
                pass
            await self.show_deferred(interaction, fresh)
        if done:
            await self.log(f"rôles {names}")

    # ---------- accès aux salons

    def channel(self):
        return self.guild.get_channel(self.channel_id) if self.channel_id else None

    def build_channels(self):
        if self.blocked():
            return
        types = discord.ChannelType
        self.add_menu(discord.ui.ChannelSelect(
            placeholder="Choisis un salon ou une catégorie...", row=1, custom_id=f"pp:{self.page}:channel",
            channel_types=[types.text, types.news, types.voice, types.stage_voice, types.forum, types.category]), self.on_channel)
        if not self.channel() or self.overwrite is None:
            return
        for i, (perm, label) in enumerate(CHANNEL_PERMS.items()):
            icon, style = CHANNEL_STATES[getattr(self.overwrite, perm)]
            self.add_button(f"{self.channel_id}:{perm}", f"{icon} {label}", partial(self.on_channel_perm, perm), style, 2 + i // 5)
        self.add_button(f"{self.channel_id}:clear", "♻️ Enlever ses réglages ici", self.on_channel_clear, discord.ButtonStyle.danger, 4,
                        disabled=self.overwrite.is_empty())

    def embed_channels(self):
        if self.blocked():
            return self.page_embed(self.blocked())
        text = "⚪ suit ses rôles · ✅ autorisé · ⛔ refusé\nClique sur un bouton pour changer."
        channel = self.channel()
        if channel:
            p = channel.permissions_for(self.member)
            text += (f"\n\n**Salon : {channel.mention}**\nEn ce moment : voir {'✅' if p.view_channel else '⛔'} · "
                     f"écrire {'✅' if p.send_messages else '⛔'} · se connecter {'✅' if p.connect else '⛔'}")
            if self.member.guild_permissions.administrator:
                text += "\n⚠️ Cette personne est **Administrateur** : un refus n'a aucun effet sur elle."
        others = [c.mention for c in self.guild.channels if not c.overwrites_for(self.member).is_empty()]
        embed = self.page_embed(text)
        embed.add_field(name="Salons avec un réglage pour cette personne", value=" ".join(others[:25])[:1000] or "aucun", inline=False)
        return embed

    async def on_channel(self, interaction, values):
        channel = self.guild.get_channel(values[0].id)
        if channel is None or self.blocked():
            self.notice = None if self.blocked() else "❌ Salon introuvable."
            return await self.show(interaction)
        self.channel_id = channel.id
        self.overwrite = channel.overwrites_for(self.member)
        await self.show(interaction)

    async def on_channel_perm(self, perm, interaction):
        await interaction.response.defer()
        async with self.lock:
            if self.overwrite is None:
                return await self.show_deferred(interaction)
            new = discord.PermissionOverwrite.from_pair(*self.overwrite.pair())
            setattr(new, perm, {None: True, True: False, False: None}[getattr(new, perm)])
            await self.run_channel(interaction, new, CHANNEL_PERMS[perm])

    async def on_channel_clear(self, interaction):
        await interaction.response.defer()
        async with self.lock:
            await self.run_channel(interaction, discord.PermissionOverwrite(), "réglages enlevés")

    async def run_channel(self, interaction, new, label):
        channel = self.channel()
        if channel is None or self.blocked():
            self.notice = self.blocked() or "❌ Salon introuvable."
            return await self.show_deferred(interaction)
        try:
            await channel.set_permissions(self.member, overwrite=None if new.is_empty() else new,
                                          reason=f"PermsConfig par {interaction.user}")
        except discord.HTTPException:
            self.notice = ("❌ Discord refuse : il me manque **Gérer les permissions** dans ce salon, "
                           "ou je n'ai pas moi-même cette permission.")
            return await self.show_deferred(interaction)
        self.overwrite = new
        rules = member_rules.setdefault(str(self.user.id), {})
        saved = rules.setdefault("channels", {})
        if new.is_empty():
            saved.pop(str(channel.id), None)
        else:
            allow, deny = new.pair()
            saved[str(channel.id)] = [allow.value, deny.value]
        clean_rules(self.user.id)
        self.notice = f"✅ {channel.mention} — {label}"
        await self.show_deferred(interaction)
        await self.save(interaction, "member_rules", f"salon {channel.name} — {label}")


async def open_panel(ctx, user=None, page=None):
    panel = PermsPanel(ctx.guild, user, page)
    panel.message = await ctx.send(embed=panel.embed(), view=panel)
    return panel


@bot.command(aliases=["permsconfig", "Permsconfig", "permsConfig"])
async def PermsConfig(ctx, user: discord.User = None):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    if not ctx.guild or ctx.guild.id != MAIN_SERVER_ID:
        return await ctx.send("❌ Commande disponible seulement sur le serveur principal.")
    if user and user.id in (OWNER_ID, bot.user.id):
        return await ctx.send("ℹ️ Le propriétaire et le bot ont déjà tous les droits.")
    await open_panel(ctx, user)


@bot.command()
async def perms(ctx, user: discord.User = None, action: str = None, *, value: str = ""):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Commande réservée au propriétaire.")
    if not ctx.guild or ctx.guild.id != MAIN_SERVER_ID:
        return await ctx.send("❌ Commande disponible seulement sur le serveur principal.")
    if user is None:
        if not member_rules:
            return await ctx.send(f"Aucune règle personnelle. Exemple : `{COMMAND_PREFIX}perms @user`")
        lines = []
        for uid, r in list(member_rules.items())[:25]:
            count = sum(len(v) for v in r.values())
            lines.append(f"<@{uid}> — {count} règle(s)")
        return await ctx.send(embed=discord.Embed(title="🎛️ Règles personnelles", description="\n".join(lines), color=discord.Color.blurple()))
    if user.id in (OWNER_ID, bot.user.id):
        return await ctx.send("ℹ️ Le propriétaire et le bot ont déjà tous les droits.")
    if action is None:
        await open_panel(ctx, user)
        return
    try:
        if action.lower() == "reset":
            await clear_channel_rules(ctx.guild, ctx.guild.get_member(user.id) or user)
        done = change_rules(user.id, action.lower(), value)
    except ValueError as e:
        return await reply_error(ctx, f"❌ {e}.")
    saved = await store.sync("member_rules")
    await ctx.send(
        content=f"✅ {done}" + ("" if saved else "\n⚠️ Pas encore enregistré (base indisponible), nouvel essai automatique."),
        embed=perms_embed(ctx.guild, user), allowed_mentions=discord.AllowedMentions.none())

# ==========================================
# RESTAURATION D'UNE COPIE DE SECOURS
# ==========================================
# 1. La copie est téléchargée et vérifiée (empreinte, contenu).
# 2. L'état actuel est sauvegardé dans backup-json.
# 3. Les données à remettre sont d'abord écrites à part (restore_staging), puis appliquées.
#    Si le bot s'arrête au milieu, l'application reprend toute seule au démarrage suivant.

# Remis exactement comme dans la copie
RESTORE_EXACT = ("xp", "donations", "warns", "already_invited", "invited_by", "table", "invite_balances",
                 "purchases", "purchase_counts", "purchase_items", "purchase_monthly", "state")


class RestoreStuck(Exception):
    """La restauration a commencé mais n'a pas pu se terminer : elle reprendra au redémarrage."""


def merge_restore(cur: dict, bak: dict, members: dict, banned: set, alive_giveaways: set, now: float) -> dict:
    """
    Calcule l'état final. Ce qui existe réellement sur Discord (mutes, bans, tickets, giveaways, liaisons)
    et les cashouts ne sont jamais ramenés en arrière : on ne rejoue ni une sanction levée, ni un paiement.
    members : {user_id: {role_ids}} du serveur principal.
    """
    final = {n: copy.deepcopy(bak[n]) for n in RESTORE_EXACT if n in bak}
    if "purchases" in bak:
        final.setdefault("purchase_monthly", {})

    def absent(key):
        return key.split(":")[-1] not in members

    def has_role(key, role_id):
        return role_id in members.get(key.split(":")[-1], ())

    if "state" in final:
        # Messages Discord actuels et suivi des copies : toujours ceux d'aujourd'hui
        for name in ("table_meta", "scoreboard", "backup", "raid_mode", "automod", "settings"):
            if name in cur["state"]:
                final["state"][name] = copy.deepcopy(cur["state"][name])
        meta = final["state"].setdefault("purchase_meta", {"processed_ids": {}})
        meta["leaderboard_message_ids"] = copy.deepcopy(cur["state"]["purchase_meta"]["leaderboard_message_ids"])

    if "tickets" in bak:
        final["tickets"] = {**copy.deepcopy(bak["tickets"]), **copy.deepcopy(cur["tickets"])}

    if "giveaways" in bak:
        final["giveaways"] = copy.deepcopy(cur["giveaways"])
        for gid, gw in bak["giveaways"].items():
            if gid not in cur["giveaways"] and (gw.get("ended") or gid in alive_giveaways):
                final["giveaways"][gid] = {**copy.deepcopy(gw), "ended": gw.get("ended") or gw.get("end_time", 0) <= now}

    if "invite_balances" in bak:
        cash = copy.deepcopy(bak.get("invite_cashouts", {}))
        for rid, rec in cur["invite_cashouts"].items():
            if rid not in cash:     # demandé après la copie : le solde remis doit en tenir compte
                entry = final["invite_balances"].get(str(rec["user_id"]))
                if entry:
                    entry["balance"] = max(0, entry.get("balance", 0) - rec["amount"])
            cash[rid] = copy.deepcopy(rec)
        final["invite_cashouts"] = cash

    if "roblox_links" in bak:
        links = copy.deepcopy(cur["roblox_links"])
        used = {d.get("roblox_id") for d in links.values()}
        for uid, d in bak["roblox_links"].items():
            if uid not in links and uid in members and d.get("roblox_id") not in used:
                links[uid] = copy.deepcopy(d)
                used.add(d.get("roblox_id"))
        final["roblox_links"] = links

    for name in ("bans", "tempbans"):
        if name in bak:
            final[name] = copy.deepcopy(cur[name])
            for key, info in bak[name].items():
                end = info.get("end_time")
                if key in cur["bans"] or key in cur["tempbans"] or key not in banned:
                    continue
                if end is None or end > now:
                    final[name][key] = copy.deepcopy(info)

    if "tempmutes" in bak or "mutes" in bak:
        old_temp = bak.get("tempmutes", {})
        final["tempmutes"], final["mutes"] = copy.deepcopy(cur["tempmutes"]), copy.deepcopy(cur["mutes"])
        for name in ("tempmutes", "mutes"):
            for key, info in bak.get(name, {}).items():
                if key in final[name]:
                    continue
                if absent(key):
                    if key in old_temp and old_temp[key].get("end_time", 0) <= now:
                        continue        # mute terminé pendant l'absence
                elif not has_role(key, MUTED_ROLE_ID):
                    continue            # mute levé depuis la copie
                elif name == "tempmutes" and key in cur["mutes"]:
                    continue            # remplacé depuis par un mute permanent
                final[name][key] = copy.deepcopy(info)

    if "quarantine" in bak:
        final["quarantine"] = copy.deepcopy(cur["quarantine"])
        for uid, roles in bak["quarantine"].items():
            if uid not in final["quarantine"] and (absent(uid) or has_role(uid, RAIDER_ROLE_ID)):
                final["quarantine"][uid] = list(roles)

    if "safe_users" in bak:
        final["safe_users"] = copy.deepcopy(cur["safe_users"] or bak["safe_users"])

    if "member_rules" in bak:
        final["member_rules"] = copy.deepcopy(cur["member_rules"] or bak["member_rules"])

    return final


async def stage_restore(final: dict):
    """Écrit l'état final à part. Rien n'est encore modifié dans les vraies données."""
    staging = store.db["restore_staging"]
    await staging.delete_many({})
    ops = [
        ReplaceOne({"_id": f"{name}/{k}"}, {"_id": f"{name}/{k}", "c": name, "k": k, "v": v}, upsert=True)
        for name, data in final.items() for k, v in data.items()
    ]
    for i in range(0, len(ops), 500):
        await staging.bulk_write(ops[i:i + 500], ordered=False)
    count = 0
    async for _ in staging.find({}, {"_id": 1}):
        count += 1
    if count != len(ops):
        raise RuntimeError("préparation de la restauration incomplète")
    await store.db["meta"].replace_one(
        {"_id": "restore"},
        {"_id": "restore", "status": "commit", "collections": sorted(final), "count": count, "at": time.time()},
        upsert=True)


async def apply_staged_restore() -> bool:
    """Applique une restauration préparée (peut être rejouée sans risque). True s'il y en avait une."""
    doc = await store.db["meta"].find_one({"_id": "restore"})
    if not doc or doc.get("status") != "commit":
        return False
    data = {name: {} for name in doc["collections"]}
    count = 0
    async for d in store.db["restore_staging"].find({}):
        data[d["c"]][d["k"]] = d["v"]
        count += 1
    if count != doc["count"]:
        raise RuntimeError("restauration préparée incomplète : préviens le développeur")
    for name, entries in data.items():
        col = store.db[name]
        ops = [ReplaceOne({"_id": k}, {"_id": k, "v": v}, upsert=True) for k, v in entries.items()]
        async for d in col.find({}, {"_id": 1}):
            if d["_id"] not in entries:
                ops.append(DeleteOne({"_id": d["_id"]}))
        for i in range(0, len(ops), 500):
            await col.bulk_write(ops[i:i + 500], ordered=False)
    await store.db["meta"].replace_one(
        {"_id": "restore"}, {"_id": "restore", "status": "done", "at": time.time()}, upsert=True)
    await store.db["restore_staging"].delete_many({})
    return True


async def restore_facts(guild, bak: dict):
    """Ce qui est vrai sur Discord en ce moment : membres, bans encore actifs, giveaways encore affichés."""
    if not guild.chunked:
        await guild.chunk()
    members = {str(m.id): {r.id for r in m.roles} for m in guild.members}
    banned, alive = set(), set()
    for key in {*bak.get("bans", {}), *bak.get("tempbans", {})}:
        gid, uid = key.split(":")
        if int(gid) != guild.id:
            continue
        try:
            await guild.fetch_ban(discord.Object(int(uid)))
            banned.add(key)
        except discord.NotFound:
            pass
    for mid, gw in bak.get("giveaways", {}).items():
        if gw.get("ended") or mid in giveaway_data:
            continue
        chan = guild.get_channel(gw.get("channel_id"))
        if chan:
            try:
                await chan.fetch_message(int(mid))
                alive.add(mid)
            except discord.NotFound:
                pass
    return members, banned, alive


async def run_restore(guild, bak: dict):
    """Restaure une copie déjà vérifiée. Lève RestoreStuck si un redémarrage est nécessaire pour finir."""
    facts = await restore_facts(guild, bak)
    store.restoring = True      # commandes refusées et enregistrements suspendus
    stuck = False
    try:
        async with store.lock:
            cur = {name: copy.deepcopy(view()) for name, view in COLLECTIONS.items()}
            final = merge_restore(cur, bak, *facts, time.time())
            try:
                await stage_restore(final)
            except Exception as e:
                try:
                    doc = await store.db["meta"].find_one({"_id": "restore"})
                except PyMongoError:
                    stuck = True
                    raise RestoreStuck() from e
                if not doc or doc.get("status") != "commit":
                    raise           # rien n'a été modifié
            for attempt in range(5):
                try:
                    await apply_staged_restore()
                    await load_data()
                    break
                except PyMongoError as e:
                    if attempt == 4:
                        stuck = True
                        raise RestoreStuck() from e
                    await asyncio.sleep(5)
    finally:
        if not stuck:
            store.restoring = False


async def after_restore(guild):
    """Remet l'affichage Discord en accord avec les données restaurées."""
    for ticket_id in ticket_configs:
        bot.add_view(TicketCreateView(ticket_id))
    for request_id, record in invite_data["cashouts"].items():
        if record.get("status") == "pending":
            bot.add_view(ConfirmPaymentView(request_id))
    for refresh in (refresh_scoreboard(), refresh_purchase_leaderboards(), refresh_table_message(guild)):
        try:
            await refresh
        except Exception as e:
            await report_bug("affichage après restauration", e)


async def list_backups(chan, limit: int = 2000):
    """Copies complètes de backup-json, de la plus récente à la plus ancienne."""
    sets, order = {}, []
    async for m in chan.history(limit=limit):
        if m.author.id != bot.user.id or not m.attachments:
            continue
        f = m.content.split("|")
        if f[0] == "MIGRATION_BACKUP":
            sid, total, digest = f"migration-{m.id}", 1, None
        elif f[0] == "MONGO_BACKUP" and len(f) >= 4 and "/" in f[2]:
            sid, total, digest = f[1], int(f[2].split("/")[1]), f[3]
        elif f[0] == "MONGO_BACKUP":
            sid, total, digest = f"ancien-{m.id}", 1, None
        else:
            continue
        if sid not in sets:
            sets[sid] = {"sid": sid, "total": total, "digest": digest, "parts": {}, "at": m.created_at,
                         "migration": f[0] == "MIGRATION_BACKUP"}
            order.append(sid)
        n = int(f[2].split("/")[0]) if digest else 1
        sets[sid]["parts"][n] = m
    return [sets[sid] for sid in order if sorted(sets[sid]["parts"]) == list(range(1, sets[sid]["total"] + 1))]


async def read_backup(entry: dict) -> dict:
    """Télécharge, recolle et vérifie une copie. Lève ValueError si elle n'est pas utilisable."""
    payload = b""
    for n in range(1, entry["total"] + 1):
        payload += await entry["parts"][n].attachments[0].read()
    if entry["digest"] and hashlib.sha256(payload).hexdigest() != entry["digest"]:
        raise ValueError("le fichier ne correspond pas à son empreinte")
    try:
        raw = await asyncio.to_thread(gzip.decompress, payload)
        data = json.loads(raw.decode("utf-8"))
    except (OSError, EOFError, ValueError):
        raise ValueError("le fichier est abîmé")
    known = {*COLLECTIONS, *EXTRA_COLLECTIONS}
    if not isinstance(data, dict) or not all(isinstance(v, dict) for v in data.values()):
        raise ValueError("le contenu n'a pas la forme attendue")
    if not {"xp", "state", "invite_balances", "roblox_links"} <= set(data):
        raise ValueError("il manque des données essentielles")
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"données inconnues : {', '.join(sorted(unknown))}")
    return data


class RestoreConfirmView(discord.ui.View):
    def __init__(self, guild, data: dict, label: str):
        super().__init__(timeout=180)
        self.guild, self.data, self.label = guild, data, label
        self.used = False
        self.message = None

    async def interaction_check(self, interaction):
        if interaction.user.id != OWNER_ID:
            await interaction.response.send_message("❌ Réservé au propriétaire.", ephemeral=True)
            return False
        return True

    async def on_timeout(self):
        if self.message and not self.used:
            try:
                await self.message.edit(content="⌛ Restauration annulée (aucune réponse).", view=None)
            except discord.HTTPException:
                pass

    @discord.ui.button(label="Restaurer cette copie", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction, button):
        if self.used or store.restoring:
            return await interaction.response.send_message("⏳ Déjà en cours.", ephemeral=True)
        self.used = True
        self.stop()
        await interaction.response.edit_message(content="⏳ Sauvegarde de l'état actuel avant la restauration...", view=None)
        channel = interaction.channel
        try:
            chan = bot.get_channel(BACKUP_JSON_CHANNEL_ID)
            await make_backup(chan)
        except Exception as e:
            return await channel.send(f"❌ **Restauration annulée** : impossible de sauvegarder l'état actuel (`{type(e).__name__}`). Rien n'a changé.")
        try:
            await run_restore(self.guild, self.data)
        except RestoreStuck:
            return await channel.send(
                f"⚠️ <@{OWNER_ID}> **Restauration interrompue** : MongoDB ne répond plus. Les commandes sont bloquées. "
                f"Redéploie le bot dans Koyeb : elle se terminera toute seule au démarrage.")
        except Exception as e:
            code = await report_bug("restauration d'une copie", e)
            return await channel.send(f"❌ **Restauration annulée** (code `{code}`). Rien n'a changé.")
        await after_restore(self.guild)
        await channel.send(f"✅ **Copie du {self.label} restaurée.** L'état d'avant est la copie n°1 dans `{COMMAND_PREFIX}BackupList`.")

    @discord.ui.button(label="Annuler", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction, button):
        self.used = True
        self.stop()
        await interaction.response.edit_message(content="Restauration annulée. Rien n'a changé.", embed=None, view=None)


async def backup_command_channel(ctx):
    """Vérifications communes aux commandes Backup. Retourne le salon backup-json, ou None."""
    if ctx.author.id != OWNER_ID:
        await ctx.send("❌ Commande réservée au propriétaire.")
        return None
    if not ctx.guild or ctx.guild.id != MAIN_SERVER_ID:
        await ctx.send("❌ Commande disponible seulement sur le serveur principal.")
        return None
    chan = bot.get_channel(BACKUP_JSON_CHANNEL_ID)
    if not chan:
        await ctx.send("❌ Salon backup-json introuvable.")
    return chan


@bot.command()
async def BackupNow(ctx):
    chan = await backup_command_channel(ctx)
    if not chan:
        return
    async with ctx.typing():
        try:
            await make_backup(chan)
            await prune_backups(chan, BACKUP_KEEP)
        except Exception as e:
            code = await report_bug("copie manuelle", e)
            return await ctx.send(f"❌ La copie a échoué (code `{code}`).")
    await ctx.send(f"✅ Copie envoyée et vérifiée dans {chan.mention}.")


@bot.command()
async def BackupList(ctx):
    chan = await backup_command_channel(ctx)
    if not chan:
        return
    async with ctx.typing():
        found = await list_backups(chan)
    if not found:
        return await ctx.send("Aucune copie complète dans backup-json.")
    lines = []
    for i, e in enumerate(found[:20], start=1):
        size = sum(m.attachments[0].size for m in e["parts"].values())
        size_txt = f"{size / 1048576:.1f} Mo" if size >= 1048576 else f"{max(1, size // 1024)} Ko"
        extra = " · copie de la migration" if e["migration"] else ""
        lines.append(f"`{i}` — <t:{int(e['at'].timestamp())}:f> · {size_txt} · {e['total']} fichier(s){extra}")
    embed = discord.Embed(title="💾 Copies disponibles", description="\n".join(lines), color=discord.Color.blurple())
    embed.set_footer(text=f"{COMMAND_PREFIX}BackupRestore <numéro> — une confirmation sera demandée")
    await ctx.send(embed=embed)


@bot.command()
async def BackupRestore(ctx, number: int):
    chan = await backup_command_channel(ctx)
    if not chan:
        return
    async with ctx.typing():
        found = await list_backups(chan)
        if not 1 <= number <= len(found):
            return await ctx.send(f"❌ Numéro invalide. Tape `{COMMAND_PREFIX}BackupList` pour voir les copies.")
        entry = found[number - 1]
        try:
            data = await read_backup(entry)
        except ValueError as e:
            return await ctx.send(f"❌ Cette copie n'est pas utilisable : {e}. Rien n'a changé.")

    label = entry["at"].strftime("%d/%m/%Y à %H:%M UTC")
    rows = []
    for title, name in (("XP (membres)", "xp"), ("Donateurs", "donations"), ("Warns", "warns"),
                        ("Soldes d'invitations", "invite_balances"), ("Tableau", "table"), ("Acheteurs", "purchase_counts")):
        rows.append(f"{title} : {len(COLLECTIONS[name]())} → **{len(data[name]) if name in data else 'inchangé'}**")
    robux_now = sum(e.get("balance", 0) for e in invite_data["balances"].values())
    robux_then = sum(e.get("balance", 0) for e in data["invite_balances"].values())
    rows.append(f"Total des soldes : {robux_now} → **{robux_then}** Robux (moins les cashouts demandés depuis)")
    rows.append(f"Total Raised : {total_raised} → **{data['state'].get('total_raised', {}).get('value', 0)}** Robux")
    embed = discord.Embed(
        title="⚠️ Confirmer la restauration",
        description=(
            f"Copie du **{label}**\n\n" + "\n".join(rows) +
            "\n\n**Ce qui revient en arrière** : XP, donations, warns, soldes d'invitations, tableau, achats, "
            "Total Raised et comptage. Ce qui a été gagné depuis cette copie est perdu.\n"
            "**Ce qui ne revient pas en arrière** : cashouts, mutes, bans, tickets, giveaways en cours et liaisons Roblox récentes.\n\n"
            "L'état actuel sera sauvegardé juste avant."
        ),
        color=discord.Color.red())
    view = RestoreConfirmView(ctx.guild, data, label)
    view.message = await ctx.send(embed=embed, view=view)

ALL_LOOPS = [
    flush_store, daily_json_backup, check_warn_expiry, check_group_purchases, update_total_raised_counter,
    check_giveaways, check_bans, check_tempbans, check_tempmutes, cleanup_oauth_states, enforce_permissions,
    update_online_counter, update_roblox_funds, check_raid_mode,
]
for _loop in ALL_LOOPS:
    guard_loop(_loop)

# ==========================================

if __name__ == "__main__":
    keep_alive()
    token = os.getenv('DISCORD_TOKEN')
    if token:
        bot.run(token)
