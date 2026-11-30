"""
MIGRATION UNIQUE : salons Discord -> MongoDB Atlas.

A lancer UNE fois a la place du bot :
  1. au demarrage, le script lit les sauvegardes et poste un rapport (rien n'est ecrit) ;
  2. le proprietaire tape <aav>migrate : le script relit tout, ecrit dans MongoDB, verifie chaque valeur,
     envoie une copie complete dans backup-json, puis controle que l'ancien bot n'ecrit plus ;
  3. SEULEMENT si tout a reussi, il supprime les salons qui ne servaient que de memoire.
     Les salons qui servent aussi de logs, ou qui contiennent autre chose que des sauvegardes, sont gardes.

Variables d'environnement : DISCORD_TOKEN, MONGODB_URI (et PORT, fourni par Koyeb).
"""
import asyncio
import gzip
import io
import json
import os
import sys
import time
from threading import Thread

import discord
from flask import Flask

try:
    from pymongo import AsyncMongoClient, DeleteOne, ReplaceOne
    from pymongo.errors import (ConfigurationError, OperationFailure, PyMongoError,
                                ServerSelectionTimeoutError)
    IMPORT_ERROR = None
except ImportError as e:
    IMPORT_ERROR = e

    class PyMongoError(Exception):
        pass
    ConfigurationError = OperationFailure = ServerSelectionTimeoutError = PyMongoError

DB_NAME = "botixirya"
OWNER_ID = 1339332485930160189
LOG_CHANNEL_ID = 1478437400496705721
MAIN_SERVER_ID = 1472951773026062482
MEMORY_CATEGORY_ID = 1479105107176984680     # aucun salon hors de cette categorie n'est supprime
BACKUP_JSON_CHANNEL_ID = 1577069700561510623
COMMAND = "<aav>migrate"
QUIET_SECONDS = 45      # attente avant de verifier que l'ancien bot n'ecrit plus rien

DB_CHANNEL_ID = 1479105188454338611
TICKET_MEMORY_CHANNEL_ID = 1482417571549544690
DONATION_SCOREBOARD_CHANNEL_ID = 1484302892059066538

# nom : (salon, marqueur, type attendu)
JSON_SOURCES = {
    "xp":              (1483747180853596190, "XP_SAVE|", dict),
    "donations":       (1484303351649665116, "DONATION_SAVE|", dict),
    "roblox_links":    (1484617094531387424, "ROBLOX_LINKS|", dict),
    "bans":            (1481201790375563498, "BANS_SAVE|", dict),
    "tempbans":        (1510401125616980169, "TEMPBAN_SAVE|", dict),
    "tempmutes":       (1510400362526543934, "TEMPMUTE_SAVE|", dict),
    "giveaways":       (1543983392733790329, "GIVEAWAY_SAVE|", dict),
    "warns":           (1545832162748792972, "WARN_DATA|", dict),
    "invites":         (1544421684201652314, "INVITE_DATA|", dict),
    "already_invited": (1544426137164455967, "ALREADY_INVITED|", list),
    "table":           (1483437540299243670, "TABLE_SAVE|", dict),
    "purchase":        (1547572927984173056, "PURCHASE_DATA|", dict),
    "total_raised":    (1547575762931032105, "TOTAL_RAISED|", dict),
}

# Salons qui ne servent QUE de memoire : supprimes apres une migration reussie.
# Absents volontairement, car le bot y envoie encore ses logs : bans, tempbans, tempmutes, purchase.
DELETABLE = {
    "xp": 1483747180853596190,
    "donations": 1484303351649665116,
    "roblox_links": 1484617094531387424,
    "giveaways": 1543983392733790329,
    "warns": 1545832162748792972,
    "invites": 1544421684201652314,
    "already_invited": 1544426137164455967,
    "table": 1483437540299243670,
    "total_raised": 1547575762931032105,
    "comptage": DB_CHANNEL_ID,
    "tickets": TICKET_MEMORY_CHANNEL_ID,
}
SAVE_MARKERS = tuple(m for _, m, _ in JSON_SOURCES.values()) + (
    "BACKUP_COUNT|", "TICKET_CONFIG|", "TICKET_CONFIG_FILE|")

HISTORY_LIMIT = 5000
BATCH = 500

app = Flask("")


@app.route("/")
def home():
    return "Botixirya migration: OK"


def keep_alive():
    port = int(os.environ.get("PORT", 8000))
    Thread(target=lambda: app.run(host="0.0.0.0", port=port), daemon=True).start()


class MigrationError(Exception):
    pass


def explain(e):
    """Message clair, sans jamais recopier l'URL MongoDB (elle contient le mot de passe)."""
    if isinstance(e, MigrationError):
        return str(e)
    if isinstance(e, ServerSelectionTimeoutError):
        return "MongoDB injoignable : vérifie 0.0.0.0/0 (Active) dans Network Access et l'adresse du cluster."
    if isinstance(e, OperationFailure):
        return (f"MongoDB refuse l'opération (code {e.code}) : mot de passe ou utilisateur incorrect, "
                "ou droits insuffisants (readWrite).")
    if isinstance(e, ConfigurationError):     # inclut InvalidURI
        return "MONGODB_URI mal formée ou adresse introuvable : recopie l'URL Atlas (mot de passe en lettres et chiffres)."
    if isinstance(e, PyMongoError):
        return f"erreur MongoDB ({type(e).__name__})."
    if isinstance(e, discord.LoginFailure):
        return "DISCORD_TOKEN invalide."
    if isinstance(e, discord.PrivilegedIntentsRequired):
        return "Message Content Intent désactivé dans le portail développeur Discord."
    if isinstance(e, discord.HTTPException):
        return f"erreur Discord : {e}"
    return f"erreur inattendue ({type(e).__name__})."


def say(text):
    print(f"[MIGRATION] {text}", file=sys.stderr, flush=True)


# ------------------------------------------------------------------ lecture

async def get_channel(client, channel_id, label):
    chan = client.get_channel(channel_id)
    if chan is None:
        try:
            chan = await client.fetch_channel(channel_id)
        except discord.HTTPException as e:
            raise MigrationError(f"salon `{channel_id}` ({label}) inaccessible : {e}")
    return chan


async def read_json(client, label, channel_id, marker, expected):
    """Derniere sauvegarde du salon, ou None s'il n'y en a aucune."""
    chan = await get_channel(client, channel_id, label)
    async for msg in chan.history(limit=HISTORY_LIMIT):
        if msg.author.id != client.user.id or not msg.content.startswith(marker):
            continue
        try:
            if msg.content == marker and msg.attachments:
                data = json.loads((await msg.attachments[0].read()).decode("utf-8"))
            else:
                data = json.loads(msg.content[len(marker):])
        except Exception as e:
            raise MigrationError(f"sauvegarde **{label}** illisible ({msg.jump_url}) : {e}")
        if not isinstance(data, expected):
            raise MigrationError(f"sauvegarde **{label}** de type inattendu ({msg.jump_url})")
        return data
    return None


async def read_counting(client):
    chan = await get_channel(client, DB_CHANNEL_ID, "comptage")
    async for msg in chan.history(limit=HISTORY_LIMIT):
        if msg.author.id == client.user.id and msg.content.startswith("BACKUP_COUNT|"):
            try:
                p = msg.content.split("|")
                return {
                    "count": int(p[1]),
                    "last_user_id": None if p[2] == "None" else int(p[2]),
                    "channel_id": int(p[3]),
                }
            except Exception as e:
                raise MigrationError(f"sauvegarde **comptage** illisible ({msg.jump_url}) : {e}")
    return None


async def read_tickets(client):
    chan = await get_channel(client, TICKET_MEMORY_CHANNEL_ID, "tickets")
    out = {}
    async for msg in chan.history(limit=HISTORY_LIMIT):
        if msg.author.id != client.user.id:
            continue
        try:
            if msg.content == "TICKET_CONFIG_FILE|" and msg.attachments:
                cfg = json.loads((await msg.attachments[0].read()).decode("utf-8"))
            elif msg.content.startswith("TICKET_CONFIG|"):
                cfg = json.loads(msg.content[len("TICKET_CONFIG|"):])
            else:
                continue
            out.setdefault(str(cfg["ticket_id"]), cfg)   # le plus recent gagne
        except Exception as e:
            raise MigrationError(f"config de ticket illisible ({msg.jump_url}) : {e}")
    return out


async def read_scoreboard_id(client):
    chan = await get_channel(client, DONATION_SCOREBOARD_CHANNEL_ID, "scoreboard")
    async for msg in chan.history(limit=200):
        if msg.author.id == client.user.id and msg.embeds and "TOPBOARD DES DONATIONS" in (msg.embeds[0].description or ""):
            return msg.id
    return None


async def read_everything(client):
    raw, missing = {}, []
    for label, (cid, marker, expected) in JSON_SOURCES.items():
        raw[label] = await read_json(client, label, cid, marker, expected)
        if raw[label] is None:
            missing.append(label)
            raw[label] = expected()
    raw["counting"] = await read_counting(client)
    if raw["counting"] is None:
        missing.append("comptage")
    raw["tickets"] = await read_tickets(client)
    if not raw["tickets"]:
        missing.append("tickets")
    raw["scoreboard_id"] = await read_scoreboard_id(client)
    return raw, missing


# ------------------------------------------------------------------ conversion

def build_collections(raw):
    """Transforme les anciennes sauvegardes en {collection: {cle: valeur}}."""
    inv, pur, tab = raw["invites"], raw["purchase"], raw["table"]
    state = {}
    if raw["counting"]:
        state["counting"] = raw["counting"]
    state["table_meta"] = {
        "channel_id": tab.get("table_channel_id"),
        "message_id": tab.get("table_message_id"),
    }
    state["scoreboard"] = {"message_id": raw["scoreboard_id"]}
    state["purchase_meta"] = {
        "processed_ids": pur.get("purchase_processed_ids", {}),
        "leaderboard_message_ids": pur.get("purchase_leaderboard_message_ids", {"discord": None, "all": None}),
    }
    state["total_raised"] = {"value": raw["total_raised"].get("total_raised", 0)}

    cols = {k: raw[k] for k in ("xp", "donations", "roblox_links", "bans", "tempbans",
                                "tempmutes", "giveaways", "warns", "tickets")}
    cols["invite_balances"] = inv.get("balances", {})
    cols["invite_cashouts"] = inv.get("cashouts", {})
    cols["invited_by"] = inv.get("invited_by", {})
    cols["already_invited"] = {str(i): True for i in raw["already_invited"]}
    cols["table"] = tab.get("data", {})
    cols["purchases"] = pur.get("purchase_data", {})
    cols["purchase_counts"] = pur.get("purchase_counts", {})
    cols["state"] = state
    return {name: {str(k): v for k, v in data.items()} for name, data in cols.items()}


# ------------------------------------------------------------------ MongoDB

async def preflight(mongo, db):
    """Verifie la connexion, les droits et les transactions avant de toucher aux donnees."""
    await db.command("ping")
    col = db["_preflight"]
    await col.delete_many({})

    async def work(session):
        await col.replace_one({"_id": "t"}, {"_id": "t", "v": 1}, upsert=True, session=session)
        await db["_preflight2"].replace_one({"_id": "t"}, {"_id": "t", "v": 1}, upsert=True, session=session)

    async with mongo.start_session() as session:
        await session.with_transaction(work)
    if (await col.find_one({"_id": "t"}) or {}).get("v") != 1:
        raise MigrationError("test d'ecriture MongoDB rate")
    await col.drop()
    await db["_preflight2"].drop()


async def already_done(db):
    doc = await db["meta"].find_one({"_id": "migration"})
    return bool(doc and doc.get("done"))


async def write_and_verify(db, cols, before_done=None):
    """before_done : derniers controles, lances apres la verification et avant de marquer la migration terminee."""
    if await already_done(db):
        raise MigrationError("la migration a deja ete faite : rien n'a ete ecrit.")
    await db["meta"].replace_one(
        {"_id": "migration"}, {"_id": "migration", "done": False, "started_at": time.time()}, upsert=True)

    for name, data in cols.items():
        col = db[name]
        ops = [ReplaceOne({"_id": k}, {"_id": k, "v": v}, upsert=True) for k, v in data.items()]
        # Restes d'une tentative precedente interrompue
        async for doc in col.find({}, {"_id": 1}):
            if doc["_id"] not in data:
                ops.append(DeleteOne({"_id": doc["_id"]}))
        for i in range(0, len(ops), BATCH):
            await col.bulk_write(ops[i:i + BATCH], ordered=False)

    for name, data in cols.items():
        stored = {}
        async for doc in db[name].find({}):
            stored[doc["_id"]] = doc["v"]
        if stored != data:
            bad = [k for k in set(stored) | set(data) if stored.get(k) != data.get(k)]
            raise MigrationError(f"verification ratee pour **{name}** ({len(bad)} entree(s) differentes)")

    if before_done:
        await before_done()

    await db["meta"].replace_one(
        {"_id": "migration"},
        {"_id": "migration", "done": True, "finished_at": time.time(),
         "counts": {n: len(d) for n, d in cols.items()}},
        upsert=True)


# ------------------------------------------------------------------ Discord

def report(cols, missing):
    lines = [f"`{name:<16}` {len(data)}" for name, data in cols.items()]
    text = "\n".join(lines)
    balances = sum(e.get("balance", 0) for e in cols["invite_balances"].values())
    text += (f"\n\nSoldes d'invitations : **{balances}** Robux"
             f"\nTotal Raised : **{cols['state']['total_raised']['value']}** Robux")
    if missing:
        text += ("\n\n⚠️ **Aucune sauvegarde trouvée pour** : " + ", ".join(missing) +
                 "\nNormal si ce système n'a jamais servi. **Sinon, ne clique pas.**")
    return text


async def send_backup(client, cols):
    """Copie complete dans backup-json, relue pour s'assurer qu'elle est utilisable."""
    chan = await get_channel(client, BACKUP_JSON_CHANNEL_ID, "backup-json")
    payload = gzip.compress(json.dumps(cols, ensure_ascii=False).encode("utf-8"))
    msg = await chan.send(
        content="MIGRATION_BACKUP| copie faite avant suppression des salons (a conserver)",
        file=discord.File(io.BytesIO(payload), filename="botixirya-migration.json.gz"))
    again = json.loads(gzip.decompress(await msg.attachments[0].read()).decode("utf-8"))
    if again != cols:
        raise MigrationError("la copie envoyee dans backup-json est incorrecte")


async def why_keep(client, chan):
    """Raison de garder ce salon, ou None s'il ne contient que des sauvegardes du bot."""
    if not isinstance(chan, discord.TextChannel):
        return "ce n'est pas un salon textuel"
    if chan.guild.id != MAIN_SERVER_ID:
        return "il n'est pas sur le serveur principal"
    if chan.category_id != MEMORY_CATEGORY_ID:
        return "il n'est pas dans la catégorie des sauvegardes"
    async for msg in chan.history(limit=None):
        if msg.author.id != client.user.id or not msg.content.startswith(SAVE_MARKERS):
            return f"il contient autre chose que des sauvegardes ({msg.jump_url})"
    return None


async def delete_channels(client, missing):
    deleted, kept = [], []
    for label, cid in DELETABLE.items():
        if label in missing:
            kept.append(f"{label} <#{cid}> : aucune sauvegarde trouvée dedans")
            continue
        try:
            chan = await get_channel(client, cid, label)
            reason = await why_keep(client, chan)
            if reason:
                kept.append(f"{label} <#{cid}> : {reason}")
                continue
            await chan.delete(reason="Migration MongoDB terminee et verifiee")
            deleted.append(label)
        except (discord.HTTPException, MigrationError) as e:
            kept.append(f"{label} <#{cid}> : {e}")
    return deleted, kept


async def migrate(client, notify):
    raw, missing = await read_everything(client)
    cols = build_collections(raw)

    async def final_checks():
        await send_backup(client, cols)
        await notify(f"⏳ Données écrites, vérifiées et copiées. Contrôle final ({QUIET_SECONDS} s)...")
        await asyncio.sleep(QUIET_SECONDS)
        raw2, missing2 = await read_everything(client)
        if build_collections(raw2) != cols or missing2 != missing:
            raise MigrationError("les sauvegardes ont changé pendant la migration : l'ancien bot tourne encore. "
                                 "Attends que son instance Koyeb soit arrêtée, puis recommence")

    await write_and_verify(client.db, cols, final_checks)
    return cols, missing


class MigrationClient(discord.Client):
    def __init__(self, mongo):
        intents = discord.Intents.default()
        intents.message_content = True      # deja active pour le bot dans le portail Discord
        super().__init__(intents=intents)
        self.mongo = mongo
        self.db = mongo[DB_NAME]
        self.started = False
        self.lock = asyncio.Lock()

    async def on_ready(self):
        if self.started:
            return
        self.started = True
        log = await self.fetch_channel(LOG_CHANNEL_ID)
        try:
            await preflight(self.mongo, self.db)
            if await already_done(self.db):
                await log.send("ℹ️ **Migration déjà faite** : rien à faire, remets le bot corrigé.")
                return
            await get_channel(self, BACKUP_JSON_CHANNEL_ID, "backup-json")
            raw, missing = await read_everything(self)
            cols = build_collections(raw)
        except Exception as e:
            say(explain(e))
            await log.send(f"❌ **Migration impossible** : {explain(e)}\nRien n'a été modifié."[:1900])
            return
        await log.send(
            content=f"<@{OWNER_ID}>",
            embed=discord.Embed(
                title="🔎 Prêt à migrer (rien n'est encore écrit)",
                description=report(cols, missing) + f"\n\nVérifie ces nombres, puis tape `{COMMAND}`.\n"
                            "⚠️ En cas de réussite, les salons de mémoire pure seront **définitivement supprimés**.",
                color=discord.Color.orange()))

    async def on_message(self, message):
        if message.author.id != OWNER_ID or message.content.strip() != COMMAND:
            return
        if not message.guild or message.guild.id != MAIN_SERVER_ID:
            return
        if self.lock.locked():
            return await message.channel.send("⏳ Déjà en cours.")
        async with self.lock:
            # Les resultats vont dans les logs : le salon de la commande pourrait etre supprime
            log = await self.fetch_channel(LOG_CHANNEL_ID)
            await log.send("⏳ Migration en cours...")
            try:
                cols, missing = await migrate(self, log.send)
            except Exception as e:
                say(explain(e))
                return await log.send(
                    f"❌ **Migration arrêtée** : {explain(e)}\n**Aucun salon n'a été supprimé.**"[:1900])
            await log.send(embed=discord.Embed(
                title="✅ Migration terminée et vérifiée",
                description=report(cols, missing),
                color=discord.Color.green()))
            deleted, kept = await delete_channels(self, missing)
            text = f"🗑️ **Salons supprimés ({len(deleted)})** : {', '.join(deleted) or 'aucun'}"
            if kept:
                text += "\n📌 **Gardés par sécurité** :\n" + "\n".join(kept)
            await log.send((text + "\n\nTu peux maintenant remettre le bot corrigé.")[:1900])


async def run_migration():
    if IMPORT_ERROR:
        raise MigrationError(f"dépendance manquante ({IMPORT_ERROR.name}) : ajoute pymongo>=4.13,<5 à requirements.txt")
    env = {}
    for name in ("DISCORD_TOKEN", "MONGODB_URI"):
        # espaces ou guillemets collés par erreur avec la valeur
        env[name] = os.getenv(name, "").strip().strip("\"'").strip()
        if not env[name]:
            raise MigrationError(f"variable {name} absente du service Koyeb")
    uri = env["MONGODB_URI"]
    if not uri.startswith(("mongodb+srv://", "mongodb://")):
        raise MigrationError("MONGODB_URI doit commencer par mongodb+srv://")
    if "<" in uri or ">" in uri or "TON_MOT_DE_PASSE" in uri:
        raise MigrationError("MONGODB_URI contient encore le texte à remplacer par le mot de passe")
    say("configuration lue, connexion à Discord...")
    mongo = AsyncMongoClient(uri, serverSelectionTimeoutMS=15000)
    async with MigrationClient(mongo) as client:
        await client.start(env["DISCORD_TOKEN"])


if __name__ == "__main__":
    # Le serveur web démarre en premier et reste allumé : le déploiement réussit et l'erreur est lisible
    keep_alive()
    say("serveur web démarré")
    try:
        asyncio.run(run_migration())
    except Exception as e:
        say("ARRÊT : " + explain(e))
    while True:
        time.sleep(3600)
