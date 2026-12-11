import os
import time
import asyncio
import discord
from discord.ext import commands, tasks
import yt_dlp
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
AKTIF_KANAL_ID = int(os.getenv("SES_KANAL_ID"))
BASLANGIC_ZAMANI = time.time()
MANUEL_CIKIS = False

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix=["-",".","-"], intents=intents)

YTDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "default_search": "ytsearch",
}

FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn",
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)

def sure_hesapla():
    gecen = int(time.time() - BASLANGIC_ZAMANI)
    gun, kalan = divmod(gecen, 86400)
    saat, kalan = divmod(kalan, 3600)
    dakika, _ = divmod(kalan, 60)

    parcalar = []
    if gun > 0:
        parcalar.append(f"{gun} GÜNDür")
    if saat > 0:
        parcalar.append(f"{saat} SAATTir")
    parcalar.append(f"{dakika} DKDır")
    return "🟢 " + " ".join(parcalar) + " Aktif | ⚡ ASGORE  |"

async def durum_ayarla():
    if bot.voice_clients and any(vc.is_connected() for vc in bot.voice_clients):
        await bot.change_presence(activity=discord.Game(name=sure_hesapla()))
    else:
        await bot.change_presence(activity=discord.Game(name="🔴 Aktif Değil | ⚡ ASGORE  |"))


async def sese_baglan(hedef_kanal_id=None):
    global AKTIF_KANAL_ID, MANUEL_CIKIS
    await bot.wait_until_ready()

    if hedef_kanal_id:
        AKTIF_KANAL_ID = int(hedef_kanal_id)
    MANUEL_CIKIS = False

    kanal = bot.get_channel(AKTIF_KANAL_ID)
    if not kanal:
        print("HATA: Ses Kanalı Bulunamadı!")
        return False

    vc = discord.utils.get(bot.voice_clients, guild=kanal.guild)
    try:
        if vc and vc.is_connected():
            if vc.channel.id != AKTIF_KANAL_ID:
                await vc.move_to(kanal)
        else:
            await kanal.connect(self_deaf=True)
            print(f"{kanal.name} Kanalına Bağlanıldı.")
        await durum_ayarla()
        return True
    except Exception as e:
        print(f"Ses Bağlantı Hatası: {e}")
        await durum_ayarla()
        return False

@tasks.loop(seconds=30)
async def ses_kontrol():
    if MANUEL_CIKIS:
        await durum_ayarla()
        return
    kanal = bot.get_channel(AKTIF_KANAL_ID)
    if kanal:
        vc = discord.utils.get(bot.voice_clients, guild=kanal.guild)
        if not vc or not vc.is_connected():
            await sese_baglan()

@tasks.loop(seconds=60)
async def durum_guncelle():
    await durum_ayarla()

@bot.event
async def on_ready():
    print(f"{bot.user} Aktif!")
    await sese_baglan()
    if not ses_kontrol.is_running():
        ses_kontrol.start()
    if not durum_guncelle.is_running():
        durum_guncelle.start()

@bot.event
async def on_voice_state_update(member, before, after):
    if member.id == bot.user.id:
        await durum_ayarla()
        if not MANUEL_CIKIS and (after.channel is None or after.channel.id != AKTIF_KANAL_ID):
            await asyncio.sleep(2)
            await sese_baglan()

@bot.command(name="gir", aliases=["gel", "join"])
async def gir(ctx, kanal_id: int = None):
    if kanal_id:
        basarili = await sese_baglan(kanal_id)
    elif ctx.author.voice and ctx.author.voice.channel:
        basarili = await sese_baglan(ctx.author.voice.channel.id)
    else:
        basarili = await sese_baglan(AKTIF_KANAL_ID)

    if basarili:
        kanal = bot.get_channel(AKTIF_KANAL_ID)
        await ctx.send(f"```ansi\n\u001b[1;31m[ASGORE]\u001b[0m \u001b[1;32m{kanal.name}\u001b[0m Kanalına Bağlanıldı.\n```")
    else:
        await ctx.send("```ansi\n\u001b[1;31m[ASGORE] Ses Kanalına Bağlanılamadı! ID'yi Veya İzinleri Kontrol Edin.\u001b[0m\n```")

@bot.command(name="çık", aliases=["cik", "ayrıl", "leave"])
async def cik(ctx):
    global MANUEL_CIKIS
    MANUEL_CIKIS = True
    vc = ctx.guild.voice_client
    if vc and vc.is_connected():
        await vc.disconnect()
    await durum_ayarla()
    await ctx.send("```ansi\n\u001b[1;31m[ASGORE] Aktif Değil\u001b[0m - Ses Kanalından Çıkıldı.\n```")

@bot.command(name="çal", aliases=["cal", "play", "p"])
async def cal(ctx, *, arama: str):
    vc = ctx.guild.voice_client
    if not vc or not vc.is_connected():
        hedef = ctx.author.voice.channel.id if (ctx.author.voice and ctx.author.voice.channel) else AKTIF_KANAL_ID
        await sese_baglan(hedef)
        vc = ctx.guild.voice_client

    async with ctx.typing():
        loop = asyncio.get_event_loop()
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(arama, download=False))

        if "entries" in data:
            data = data["entries"][0]

        url = data["url"]
        baslik = data.get("title", "Bilinmeyen Şarkı")

        if vc.is_playing():
            vc.stop()

        source = discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS)
        vc.play(source)
        await ctx.send(f"```ansi\n\u001b[1;31m[ASGORE]\u001b[0m \u001b[1;32mÇalınıyor:\u001b[0m {baslik}\n```")

@bot.command(name="dur", aliases=["stop"])
async def dur(ctx):
    vc = ctx.guild.voice_client
    if vc and vc.is_playing():
        vc.stop()
        await ctx.send("```ansi\n\u001b[1;31m[ASGORE]\u001b[0m Müzik Durduruldu, AFK Kalmaya Devam Ediyorum.\n```")

bot.remove_command("help")

@bot.command(name="komutlar", aliases=["yardım", "yardim", "help"])
async def komutlar(ctx):
    embed = discord.Embed(
        title="⚡ ASGORE - KOMUT LİSTESİ",
        description="Bot 7/24 Ses Kanalında AFK Kalır VE İstendiğinde Müzik Oynatır.",
        color=0xFF0000 
    )
    embed.add_field(name="`-Gir` / `.Gel`", value="Bulunduğunuz Ses Kanalına Girer.", inline=False)
    embed.add_field(name="`-Gir <kanal_id>`", value="Belirttiğiniz ID'li Ses Kanalına Girer.", inline=False)
    embed.add_field(name="`-Çık` / `.Ayrıl`", value="Ses kanalından çıkar (Aktif Değil Moduna Geçer).", inline=False)
    embed.add_field(name="`-Çal <şarkı/link>`", value="Yazdığınız Şarkıyı Ses Kanalında Çalar.", inline=False)
    embed.add_field(name="`-Dur`", value="Müziği Durdurur,Sseste AFK Kalmaya Devam Eder.", inline=False)
    embed.set_footer(text="⚡ ASGORE | 7/24 Kesintisiz Sistem")

    await ctx.send(embed=embed)

bot.run(TOKEN)
