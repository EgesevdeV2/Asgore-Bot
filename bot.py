import os
import time
import asyncio
import discord
from discord.ext import commands, tasks
import yt_dlp
from dotenv import load_dotenv
import datetime
from discord import app_commands

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise ValueError("❌ DISCORD_TOKEN bulunamadı! .env dosyasını kontrol edin.")
AKTIF_KANAL_ID = int(os.getenv("SES_KANAL_ID"))
BASLANGIC_ZAMANI = time.time()
MANUEL_CIKIS = False
REXNIUS_ID = 456177879856840714
BAGLANIYOR = False

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix=["-", "."], intents=intents)

YTDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": True,
    "default_search": "ytsearch1",
    "extractor_args": {
        "youtube": {
            "player_client": ["ios", "android"],
            "player_skip": ["webpage", "configs"],
        }
    },
}




FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -nostdin",
    "options": "-vn -b:a 64k",
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)

def sure_hesapla():
    gecen = int(time.time() - BASLANGIC_ZAMANI)
    gun, kalan = divmod(gecen, 86400)
    saat, kalan = divmod(kalan, 3600)
    dakika, _ = divmod(kalan, 60)

    parcalar = []
    if gun > 0:
        parcalar.append(f"{gun} GÜNDÜR")
    if saat > 0:
        parcalar.append(f"{saat} SAATTİR")
    parcalar.append(f"{dakika} DKDİR")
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

@tasks.loop(seconds=30)
async def ses_kontrol():
    if MANUEL_CIKIS or BAGLANIYOR:
        return
    kanal = bot.get_channel(AKTIF_KANAL_ID)
    if kanal:
        vc = discord.utils.get(bot.voice_clients, guild=kanal.guild)
        # Bot gerçekten odanın üye listesinde var mı kontrol eder
        odada_mi = bot.user is not None and any(m.id == bot.user.id for m in kanal.members)

        if not vc or not vc.is_connected() or not odada_mi:
            if vc:
                try:
                    await vc.disconnect(force=True)
                except Exception:
                    pass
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

async def setup_hook():
    await bot.tree.sync()

bot.setup_hook = setup_hook

YENIDEN_BAGLANMA_SAYACI = 0

@bot.event
async def on_voice_state_update(member, before, after):
    global YENIDEN_BAGLANMA_SAYACI
    if member.id == bot.user.id:
        await durum_ayarla()
        if not MANUEL_CIKIS and not BAGLANIYOR and after.channel is None:
            if YENIDEN_BAGLANMA_SAYACI >= 5:
                print("⚠️ Çok fazla yeniden bağlanma denemesi, 60 saniye bekleniyor...")
                await asyncio.sleep(60)
                YENIDEN_BAGLANMA_SAYACI = 0
            await asyncio.sleep(5)
            YENIDEN_BAGLANMA_SAYACI += 1
            basarili = await sese_baglan()
            if basarili:
                YENIDEN_BAGLANMA_SAYACI = 0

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

    hedef_id = AKTIF_KANAL_ID
    if kanal_id:
        hedef_id = kanal_id
    elif ctx.author.voice and ctx.author.voice.channel:
        hedef_id = ctx.author.voice.channel.id

    basarili = await sese_baglan(hedef_id)

    if basarili:
        kanal = bot.get_channel(hedef_id)
        await ctx.send(f"✅ **{kanal.name}** Kanalına Bağlanıldı.")
    else:
        await ctx.send("❌ Ses Kanalına Bağlanılamadı! (Oda Dolu Olabilir Veya Zaten Oradayım.)")


@bot.command(name="çık", aliases=["cik", "ayrıl", "leave"])
async def cik(ctx):
    if not ctx.author.guild_permissions.administrator:
        await ctx.reply("❌ Bu Komutu Sadece Sunucu Yöneticileri Kullanabilir!")
        return

    global MANUEL_CIKIS
    MANUEL_CIKIS = True
    vc = ctx.guild.voice_client
    if vc and vc.is_connected():
        await vc.disconnect()
    await durum_ayarla()

    if ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower():
        await ctx.reply(f"{ctx.author.mention} SG Lan Sana Mı Sorcam Çıkarken AE! Sırf Kendim İstiyorum Diye Çıkıyorum.")
    else:
        await ctx.send("🔴 **Aktif Değil** - Ses Kanalından Çıkıldı.")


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

    if not vc or not vc.is_connected():
        await bekleme_mesaji.edit(content="❌ Ses kanalına bağlanılamadı!")
        return

    loop = asyncio.get_event_loop()
    try:
        data = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: ytdl.extract_info(arama, download=False)),
            timeout=12.0
        )
    except asyncio.TimeoutError:
        await bekleme_mesaji.edit(content="⏳ Sunucu yavaşladığı için YouTube zaman aşımına uğradı, tekrar deneyin!")
        return
    except Exception as e:
        print(f"Arama hatası: {e}")
        if rexnius_mu:
            await bekleme_mesaji.edit(content=f"{ctx.author.mention} Ya Bu OE Yine Yanlış Şarkı İsmi Yazdı Sikcem Bunu İyiyce")
        else:
            await bekleme_mesaji.edit(content="❌ Şarkı bulunamadı veya YouTube engeline takıldı.")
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
    vc.play(source, after=lambda e: print(f"Müzik bitti veya hata: {e}") if e else print("Şarkı tamamlandı."))

    embed = discord.Embed(
        title="⚡ ASGORE - MÜZİK",
        description=f"🎵 Çalınıyor: **{baslik}**",
        color=0xFF0000
    )
    await bekleme_mesaji.edit(content=None, embed=embed)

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

class KomutlarView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)

    @discord.ui.button(label="Herkes İçin", style=discord.ButtonStyle.secondary, emoji="👥")
    async def herkes_buton(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="⚡ ASGORE - HERKES İÇİN KOMUTLAR",
            description="Sunucudaki Tüm Üyelerin Kullanabileceği Komutlar:",
            color=0xFF0000
        )
        embed.add_field(name="`-gir` / `-gel`", value="Bulunduğunuz Ses Kanalına Girer.", inline=False)
        embed.add_field(name="`-gir <kanal_id>`", value="Belirttiğiniz ID'li Ses Kanalına Girer.", inline=False)
        embed.add_field(name="`-çık` / `-ayrıl`", value="Ses Kanalından Çıkar (Aktif Değil Moduna Geçer).", inline=False)
        embed.add_field(name="`-ban @kişi <sebep>`", value="Eğlence Amaçlı Sahte Yasaklama Mesajı Atar.", inline=False)
        embed.set_footer(text="⚡ ASGORE | REXNİUS GİBİ Bİ MALA ÇALIŞMAM")
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Yönetici İçin", style=discord.ButtonStyle.danger, emoji="🛡️")
    async def yonetici_buton(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🛡️ ASGORE - YÖNETİCİ KOMUTLARI",
            description="Sadece Yetkili Kişilerin Kullanabileceği Slash (`/`) Komutları:",
            color=0xFF0000
        )
        embed.add_field(name="`/ban [uye] [silinecek_gun] [sebep]`", value="Üyeyi Sunucudan Kalıcı Olarak Yasaklar.", inline=False)
        embed.add_field(name="`/unban [kullanici_id]`", value="Yasaklanan Kişinin Yasağını Kaldırır.", inline=False)
        embed.add_field(name="`/mute [uye] [dakika] [silinecek_mesaj] [sebep]`", value="Üyeyi Belirtilen Süre Susturur Ve Son Mesajlarını Siler.", inline=False)
        embed.add_field(name="`/unmute [uye]`", value="Üyenin Susturmasını Anında Kaldırır.", inline=False)
        embed.set_footer(text="⚡ ASGORE | REXNİUS GİBİ Bİ MALA ÇALIŞMAM")
        await interaction.response.edit_message(embed=embed, view=self)

@bot.command(name="komutlar", aliases=["yardım", "yardim", "help"])
async def komutlar(ctx):
    if ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower():
        await ctx.reply(f"{ctx.author.mention} Sen Anca Benden Nasıl Adam Oluncağını Öğrenirsin OE")
        return

    embed = discord.Embed(
        title="⚡ ASGORE - HERKES İÇİN KOMUTLAR",
        description="Aşağıdaki Butonlardan Kategori Seçebilirsiniz:",
        color=0xFF0000
    )
    embed.add_field(name="`-gir` / `-gel`", value="Bulunduğunuz Ses Kanalına Girer.", inline=False)
    embed.add_field(name="`-gir <kanal_id>`", value="Belirttiğiniz ID'li Ses Kanalına Girer.", inline=False)
    embed.add_field(name="`-çık` / `-ayrıl`", value="Ses Kanalından Çıkar (Aktif Değil Moduna Geçer).", inline=False)
    embed.add_field(name="`-ban @kişi <sebep>`", value="Eğlence Amaçlı Sahte Yasaklama Mesajı Atar.", inline=False)
    embed.set_footer(text="⚡ ASGORE | REXNİUS GİBİ Bİ MALA ÇALIŞMAM")

    await ctx.send(embed=embed, view=KomutlarView())


@bot.command(name="ban")
async def sahte_ban(ctx, uye: discord.Member = None, *, sebep: str = "Sebep belirtilmedi"):
    rexnius_mu = ctx.author.id == REXNIUS_ID or "rexnius" in ctx.author.name.lower() or "rexnius" in ctx.author.display_name.lower()

    # Komutu Rexnius yazarsa ters teper
    if rexnius_mu:
        await ctx.reply(f"{ctx.author.mention} Sen Anca Yarrağımı Banlarsın OE! 🔨")
        return

    if not uye:
        await ctx.reply("Kimi Banlayacağımı Etiketlemedin! (Örnek: `-ban @kullanıcı`)")
        return

    embed = discord.Embed(
        title="🔨 ASGORE - YASAKLAMA İŞLEMİ",
        description=f"**{uye.mention}** Sunucudan Kalıcı Olarak Yasaklandı!\n\n📝 **Sebep:** {sebep}",
        color=0xFF0000
    )
    embed.set_footer(text=f"Yetkili: {ctx.author.display_name} | ⚡ ASGORE")
    await ctx.send(embed=embed)

@bot.tree.command(name="mute", description="Üyeyi Susturur Ve Son Mesajlarını Siler.")
@app_commands.describe(
    uye="Susturulacak Üyeyi Seçin",
    dakika="Kaç Dakika Susturulacak?",
    silinecek_mesaj="Son Kaç Mesajı Silinsin? (0 = Silme)",
    sebep="Susturma Sebebi"
)
async def slash_mute(
    interaction: discord.Interaction,
    uye: discord.Member = None,
    dakika: int = None,
    silinecek_mesaj: int = None,
    sebep: str = "Sebep Belirtilmedi"
):
    rexnius_mu = (
        interaction.user.id == REXNIUS_ID
        or "rexnius" in interaction.user.name.lower()
        or "rexnius" in interaction.user.display_name.lower()
    )

    # Yetki kontrolü
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Bu Komutu Kullanmak İçin **Üyelere Zaman Aşımı Uygula** Yetkin Olmalı!", ephemeral=True)
        return

    # 1. Üye seçilmediyse
    if uye is None:
        if rexnius_mu:
            await interaction.response.send_message(f"{interaction.user.mention} Kimi Susturacağımı Söylemedin AE!")
        else:
            await interaction.response.send_message("❌ Kimi Susturacağımı Seçmedin Sen Harbi Gerizekalısın!", ephemeral=True)
        return

    # 2. Dakika yazılmadıysa veya 0/eksi girildiyse
    if dakika is None or dakika <= 0:
        if rexnius_mu:
            await interaction.response.send_message(f"{interaction.user.mention} Kaç Dakika Susturacağımı Da Yaz Mal!")
        else:
            await interaction.response.send_message("❌ Geçerli Bir Dakika Süresi Girmelisin!", ephemeral=True)
        return

    # 3. Silinecek mesaj sayısı yazılmadıysa
    if silinecek_mesaj is None or silinecek_mesaj < 0:
        if rexnius_mu:
            await interaction.response.send_message(f"{interaction.user.mention} Son Kaç Mesajını Silelim Onu Da Yaz Mal!")
        else:
            await interaction.response.send_message("❌ Silinecek Mesaj Sayısını Da Girmelisin! (Silinmesin İstiyorsan 0 Yaz)", ephemeral=True)
        return

    if uye.id == interaction.user.id or uye.guild_permissions.administrator:
        await interaction.response.send_message("❌ Kendini Veya Sunucu Yöneticilerini Susturamazsın!", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        sure = datetime.timedelta(minutes=dakika)
        await uye.timeout(sure, reason=sebep)

        silinen_sayisi = 0
        if silinecek_mesaj > 0:
            hedef_mesajlar = []
            async for msg in interaction.channel.history(limit=100):
                if msg.author.id == uye.id:
                    hedef_mesajlar.append(msg)
                    if len(hedef_mesajlar) >= silinecek_mesaj:
                        break
            if hedef_mesajlar:
                await interaction.channel.delete_messages(hedef_mesajlar)
                silinen_sayisi = len(hedef_mesajlar)

        aciklama = f"**{uye.mention}** Adlı Üye **{dakika} Dakika** Boyunca Susturuldu!\n📝 **Sebep:** {sebep}"
        if silinen_sayisi > 0:
            aciklama += f"\n🗑️ **Temizlenen Mesaj:** Son {silinen_sayisi} Mesajı Silindi."

        embed = discord.Embed(
            title="🔇 ASGORE - SUSTURMA İŞLEMİ",
            description=aciklama,
            color=0xFF0000
        )
        embed.set_footer(text=f"Yetkili: {interaction.user.display_name} | ⚡ ASGORE")
        await interaction.followup.send(embed=embed)
    except discord.Forbidden:
        await interaction.followup.send("❌ Bu Kişiyi Susturmaya Veya Mesajlarını Silmeye Yetkim Yetmiyor!")
    except discord.HTTPException as e:
        if e.code == 50034:
            await interaction.followup.send("❌ 14 Günden Eski Mesajlar Toplu Silinemez! Daha Yeni Mesajlar Seçin.")
        else:
            await interaction.followup.send(f"❌ Discord API Hatası: {e}")
    except Exception as e:
        await interaction.followup.send(f"❌ Bir Hata Oluştu: {e}")

@bot.tree.command(name="unmute", description="Üyenin Susturmasını Kaldırır.")
@app_commands.describe(uye="Susturması Kaldırılacak Üye")
async def slash_unmute(interaction: discord.Interaction, uye: discord.Member = None):
    rexnius_mu = (
        interaction.user.id == REXNIUS_ID
        or "rexnius" in interaction.user.name.lower()
        or "rexnius" in interaction.user.display_name.lower()
    )

    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Bu Komutu Kullanmak İçin Yetkin Yok!", ephemeral=True)
        return

    if uye is None:
        if rexnius_mu:
            await interaction.response.send_message(f"{interaction.user.mention} Kimin Susturmasını Kaldıracağımı Söylemedin Aptal!")
        else:
            await interaction.response.send_message("❌ Kimin Susturmasını Kaldıracağımı Seçmedin!", ephemeral=True)
        return

    try:
        await uye.timeout(None)
        await interaction.response.send_message(f"🔊 **{uye.mention}** Adlı Üyenin Susturması Kaldırıldı!")
    except discord.Forbidden:
        await interaction.response.send_message("❌ Bu Kişinin Susturmasını Kaldırmaya Yetkim Yetmiyor!", ephemeral=True)


@bot.tree.command(name="ban", description="Üyeyi Sunucudan Kalıcı Olarak Yasaklar.")
@app_commands.describe(
    uye="Yasaklanacak Üyeyi Seçin",
    silinecek_gun="Son Kaç Günlük Mesajları Silinsin? (0-7 Arası)",
    sebep="Yasaklama Sebebi"
)
async def slash_ban(
    interaction: discord.Interaction,
    uye: discord.Member = None,
    silinecek_gun: int = 0,
    sebep: str = "Sebep Belirtilmedi"
):
    rexnius_mu = (
        interaction.user.id == REXNIUS_ID
        or "rexnius" in interaction.user.name.lower()
        or "rexnius" in interaction.user.display_name.lower()
    )

    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ Bu Komutu Kullanmak İçin **Üyeleri Yasakla** Yetkin Olmalı!", ephemeral=True)
        return

    if uye is None:
        if rexnius_mu:
            await interaction.response.send_message(f"{interaction.user.mention} Kimi Banlayacağımı Söylemedin AE!")
        else:
            await interaction.response.send_message("❌ Kimi Yasaklayacağımı Seçmedin!", ephemeral=True)
        return

    if uye.id == interaction.user.id or uye.guild_permissions.administrator:
        await interaction.response.send_message("❌ Kendini Veya Sunucu Yöneticilerini Banlayamazsın!", ephemeral=True)
        return

    if silinecek_gun < 0 or silinecek_gun > 7:
        silinecek_gun = 0

    try:
        # Discord API'si gün yerine saniye cinsinden değer ister
        await uye.ban(reason=sebep, delete_message_seconds=silinecek_gun * 86400)

        embed = discord.Embed(
            title="🔨 ASGORE - KALICI YASAKLAMA",
            description=f"**{uye}** (`{uye.id}`) Sunucudan Kalıcı Olarak Yasaklandı!\n\n📝 **Sebep:** {sebep}\n🗑️ **Silinen Mesaj Geçmişi:** Son {silinecek_gun} Gün",
            color=0xFF0000
        )
        embed.set_footer(text=f"Yetkili: {interaction.user.display_name} | ⚡ ASGORE")
        await interaction.response.send_message(embed=embed)
    except discord.Forbidden:
        await interaction.response.send_message("❌ Bu Kişiyi Yasaklamaya Yetkim Yetmiyor! (Botun Rolünü Üyenin Rolünün Üstüne Taşıyın.)", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ Bir Hata Oluştu: {e}", ephemeral=True)

@bot.tree.command(name="unban", description="Yasaklanan Üyenin Yasağını Kaldırır.")
@app_commands.describe(kullanici_id="Yasağı Kaldırılacak Kişinin Discord ID'si")
async def slash_unban(interaction: discord.Interaction, kullanici_id: str = None):
    rexnius_mu = (
        interaction.user.id == REXNIUS_ID
        or "rexnius" in interaction.user.name.lower()
        or "rexnius" in interaction.user.display_name.lower()
    )

    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ Bu Komutu Kullanmak İçin Yetkin Yok!", ephemeral=True)
        return

    if not kullanici_id or not kullanici_id.isdigit():
        if rexnius_mu:
            await interaction.response.send_message(f"{interaction.user.mention} Kimin Banını Açacağımı Da ID Olarak Yaz Mal!")
        else:
            await interaction.response.send_message("❌ Geçerli Bir Kullanıcı ID'si Girmelisin!", ephemeral=True)
        return

    try:
        kullanici = await bot.fetch_user(int(kullanici_id))
        await interaction.guild.unban(kullanici)
        await interaction.response.send_message(f"🔓 **{kullanici}** (`{kullanici.id}`) Adlı Kullanıcının Yasağı Kaldırıldı!")
    except discord.NotFound:
        await interaction.response.send_message("❌ Bu ID'ye Sahip Yasaklı Bir Kullanıcı Bulunamadı!", ephemeral=True)
    except discord.Forbidden:
        await interaction.response.send_message("❌ Yasağı Kaldırmaya Yetkim Yetmiyor!", ephemeral=True)

bot.run(TOKEN)
