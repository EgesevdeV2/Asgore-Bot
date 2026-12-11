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
REXNIUS_ID = 456177879856840714
BAGLANIYOR = False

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
    global AKTIF_KANAL_ID, MANUEL_CIKIS, BAGLANIYOR
    if BAGLANIYOR:
        return False

    await bot.wait_until_ready()
    if hedef_kanal_id:
        AKTIF_KANAL_ID = int(hedef_kanal_id)
    MANUEL_CIKIS = False

    kanal = bot.get_channel(AKTIF_KANAL_ID)
    if not kanal:
        print("HATA: Ses Kanalı Bulunamadı!")
        return False

    vc = discord.utils.get(bot.voice_clients, guild=kanal.guild)
    if vc and vc.is_connected() and vc.channel.id == AKTIF_KANAL_ID:
        return True

    BAGLANIYOR = True
    try:
        if vc and vc.is_connected():
            await vc.move_to(kanal)
        else:
            if vc:
                await vc.disconnect(force=True)
            await kanal.connect(self_deaf=True, reconnect=True)
            print(f"{kanal.name} Kanalına Bağlanıldı.")
        await durum_ayarla()
        return True
    except Exception as e:
        print(f"Ses Bağlantı Hatası: {e}")
        return False
    finally:
        BAGLANIYOR = False

@tasks.loop(seconds=45)
async def ses_kontrol():
    if MANUEL_CIKIS or BAGLANIYOR:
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
        if not MANUEL_CIKIS and not BAGLANIYOR and after.channel is None:
            await asyncio.sleep(5)
            await sese_baglan()

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    icerik = message.content.lower().strip()
    selamlar = ["sa", "s.a", "selam", "selamun aleyküm", "selamun aleykum"]
    rexnius_sorulari = [
        "erdem hakkında ne düşünüyorsun",
        "rexnius hakkında ne düşünüyorsun",
        "rexniusa neden bu kadar öfkelisin",
        "rexnius'a neden bu kadar öfkelisin",
        "erdeme neden bu kadar sinirli bu",
        "erdem bu bota ne yaptın",
        "erdem botun anasına mı sövdün",
        "erdem bot neden bu kadar sinirli",
        "erdem bota sövmüş"
    ]
    if icerik in selamlar:
        if message.author.id == REXNIUS_ID or "rexnius" in message.author.name.lower() or "rexnius" in message.author.display_name.lower():
            await message.reply(f"{message.author.mention} SG Sana Selam Yok")
        else:
            await message.reply("as")

    elif any(soru in icerik for soru in rexnius_sorulari):
        await message.reply("Rexnius Benim Mekanizmalarımda Zıplasın")

    # Diğer komutların (-çal, -gir vb.) çalışmaya devam etmesi için bu satır şarttır!
    await bot.process_commands(message)


@bot.command(name="gir", aliases=["gel", "join"])
async def gir(ctx, kanal_id: int = None):
    if ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower():
        await ctx.reply(f"{ctx.author.mention} Senden Emirmi Alcam SG Sen OE! Sadece İstediğimden Giriyorum.")
        return

    if kanal_id:
        basarili = await sese_baglan(kanal_id)
    elif ctx.author.voice and ctx.author.voice.channel:
        basarili = await sese_baglan(ctx.author.voice.channel.id)
    else:
        basarili = await sese_baglan(AKTIF_KANAL_ID)

    if basarili:
        kanal = bot.get_channel(AKTIF_KANAL_ID)
        await ctx.send(f"✅ **{kanal.name}** Kanalına Bağlanıldı.")

@bot.command(name="çık", aliases=["cik", "ayrıl", "leave"])
async def cik(ctx):
    global MANUEL_CIKIS
    MANUEL_CIKIS = True
    vc = ctx.guild.voice_client
    if vc and vc.is_connected():
        await vc.disconnect()
    await durum_ayarla()

    if ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower():
        await ctx.reply(f"{ctx.author.mention} SG Lan Sana Mı Sorcam Çıkarken AE! Sırf Kendim İstiyorum Diye Çıkıyorum.")
    else:
        await ctx.send("🔴 **Aktif Değil** - Ses kanalından çıkıldı.")

@bot.command(name="çal", aliases=["cal", "play", "p"])
async def cal(ctx, *, arama: str):
    kullanici_adi = ctx.author.name.lower()
    gorunen_ad = ctx.author.display_name.lower()
    rexnius_mu = ctx.author.id == REXNIUS_ID or "rexnius" in kullanici_adi or "rexnius" in gorunen_ad

    # 1. Anında (0.1 saniyede) tepki mesajı atar
    if rexnius_mu:
        bekleme_mesaji = await ctx.reply(f"{ctx.author.mention} **Sana Müzik Açmazdımda Neyse AE...** Aranıyor: `{arama}`")
    else:
        bekleme_mesaji = await ctx.send(f"🔎 Aranıyor: **{arama}**...")

    vc = ctx.guild.voice_client
    if not vc or not vc.is_connected():
        await sese_baglan(AKTIF_KANAL_ID)
        vc = ctx.guild.voice_client

    loop = asyncio.get_event_loop()
    try:
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(arama, download=False))
    except Exception:
        if rexnius_mu:
            await bekleme_mesaji.edit(content=f"{ctx.author.mention} Ya Bu OE Yine Yanlış Şarkı İsmi Yazdı Sikcem Bunu İyiyce")
        else:
            await bekleme_mesaji.edit(content="❌ Şarkı Bulunamadı Veya Geçersiz Bir Arama Yaptınız.")
        return

    if not data or ("entries" in data and not data["entries"]):
        if rexnius_mu:
            await bekleme_mesaji.edit(content=f"{ctx.author.mention} Ya Bu OE Yine Yanlış Şarkı İsmi Yazdı Sikcem Bunu İyiyce")
        else:
            await bekleme_mesaji.edit(content="❌ Şarkı Bulunamadı Veya Geçersiz Bir Arama Yaptınız.")
        return

    if "entries" in data:
        data = data["entries"][0]

    url = data.get("url")
    baslik = data.get("title", "Bilinmeyen Şarkı")

    if not url:
        if rexnius_mu:
            await bekleme_mesaji.edit(content=f"{ctx.author.mention} Ya Bu OE Yine Yanlış Şarkı İsmi Yazdı Sikcem Bunu İyiyce!")
        else:
            await bekleme_mesaji.edit(content="❌ Şarkı Akışı Alınamadı.")
        return

    if vc.is_playing():
        vc.stop()

    source = discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS)
    vc.play(source)

    embed = discord.Embed(
        title="⚡ ASGORE - MÜZİK",
        description=f"🎵 Çalınıyor: **{baslik}**",
        color=0xFF0000
    )
    await bekleme_mesaji.edit(content=None, embed=embed)




    async with ctx.typing():
        loop = asyncio.get_event_loop()
        data = await loop.run_in_executor(None, lambda: ytdl.extract_info(arama, download=False))

        if "entries" in data:
            data = data["entries"][0]

        url = data["url"]
        baslik = data.get("title", "Bilinmeyen Şarkı")

        if vc.is_playing():
            vc.stop()

@bot.command(name="dur", aliases=["stop"])
async def dur(ctx):
    rexnius_mu = ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower()
    vc = ctx.guild.voice_client

    if vc and (vc.is_playing() or vc.is_paused()):
        vc.stop()

    if rexnius_mu:
        await ctx.reply(f"{ctx.author.mention} Sen Anca Küçük Mekanizmamı Durdurursun AE.")
    else:
        await ctx.send("⏸️ Müzik durduruldu, AFK kalmaya devam ediyorum.")

bot.remove_command("help")

@bot.command(name="komutlar", aliases=["yardım", "yardim", "help"])
async def komutlar(ctx):
    if ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower():
        await ctx.reply(f"{ctx.author.mention} Sen Anca Benden Nasıl Adam Oluncağını Öğrenirsin OE")

    embed = discord.Embed(
        title="⚡ ASGORE - KOMUT LİSTESİ",
        description="Bot 7/24 ses kanalında AFK kalır ve istendiğinde müzik oynatır.",
        color=0xFF0000
    )
    embed.add_field(name="`-gir` / `.gel`", value="Bulunduğunuz Ses Kanalına Girer.", inline=False)
    embed.add_field(name="`-gir <kanal_id>`", value="Belirttiğiniz ID'li Ses Kanalına Girer.", inline=False)
    embed.add_field(name="`-çık` / `.ayrıl`", value="Ses Kanalından Çıkar (Aktif Değil Moduna Geçer).", inline=False)
    embed.add_field(name="`-çal <şarkı/link>`", value="Yazdığınız Şarkıyı Ses Kanalında Çalar.", inline=False)
    embed.add_field(name="`-dur`", value="Müziği Durdurur, Seste AFK Kalmaya Devam Eder.", inline=False)
    embed.set_footer(text="⚡ ASGORE | REXNİUSA ÇALIŞMAM O Benim Mekanizmamı Yalasın!")

    await ctx.send(embed=embed)

bot.run(TOKEN)
