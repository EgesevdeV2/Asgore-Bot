import os
import time
import asyncio
import discord
from discord.ext import commands, tasks
import yt_dlp
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
SES_KANAL_ID = int(os.getenv("SES_KANAL_ID"))
BASLANGIC_ZAMANI = time.time()

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)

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
        parcalar.append(f"{gun} GÜN")
    if saat > 0:
        parcalar.append(f"{saat} SAAT")
    parcalar.append(f"{dakika} DK")
    return "🟢 " + " ".join(parcalar) + " Aktif | ⚡ ASGORE  |"

async def sese_baglan():
    await bot.wait_until_ready()
    kanal = bot.get_channel(SES_KANAL_ID)
    if not kanal:
        print("HATA: Ses kanalı bulunamadı! SES_KANAL_ID değerini kontrol edin.")
        return

    vc = discord.utils.get(bot.voice_clients, guild=kanal.guild)
    try:
        if vc and vc.is_connected():
            if vc.channel.id != SES_KANAL_ID:
                await vc.move_to(kanal)
        else:
            await kanal.connect(self_deaf=True)
            print(f"{kanal.name} kanalına AFK olarak bağlanıldı.")
    except Exception as e:
        print(f"Ses bağlantı hatası: {e}")

@tasks.loop(seconds=30)
async def ses_kontrol():
    kanal = bot.get_channel(SES_KANAL_ID)
    if kanal:
        vc = discord.utils.get(bot.voice_clients, guild=kanal.guild)
        if not vc or not vc.is_connected():
            await sese_baglan()

@tasks.loop(seconds=60)
async def durum_guncelle():
    durum_metni = sure_hesapla()
    await bot.change_presence(activity=discord.Game(name=durum_metni))

@bot.event
async def on_ready():
    print(f"{bot.user} aktif! Ses nöbeti ve süre sayacı başladı.")
    await sese_baglan()
    if not ses_kontrol.is_running():
        ses_kontrol.start()
    if not durum_guncelle.is_running():
        durum_guncelle.start()

@bot.event
async def on_voice_state_update(member, before, after):
    if member.id == bot.user.id:
        if after.channel is None or after.channel.id != SES_KANAL_ID:
            await asyncio.sleep(2)
            await sese_baglan()

@bot.command(name="çal", aliases=["cal", "play", "p"])
async def cal(ctx, *, arama: str):
    vc = ctx.guild.voice_client
    if not vc or not vc.is_connected():
        await sese_baglan()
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
        await ctx.send(f"Çalınıyor: **{baslik}**")

@bot.command(name="dur", aliases=["stop"])
async def dur(ctx):
    vc = ctx.guild.voice_client
    if vc and vc.is_playing():
        vc.stop()
        await ctx.send("Müzik durduruldu, AFK kalmaya devam ediyorum.")

bot.run(TOKEN)
