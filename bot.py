import discord
from discord.ext import commands, tasks
from discord import app_commands
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
import pytz
import asyncio

from database import Database
from roblox_api import RobloxAPI

load_dotenv()

DISCORD_TOKEN = os.getenv('DISCORD_BOT_TOKEN', '')
ROBLOX_API_KEY = os.getenv('ROBLOX_API_KEY', '')
GUILD_ID = int(os.getenv('GUILD_ID', '0'))
GAMEPASS_1DAY_ID = os.getenv('GAMEPASS_1DAY_ID', '')
GAMEPASS_7DAY_ID = os.getenv('GAMEPASS_7DAY_ID', '')

ROLE_1DAY = "own 1 day"
ROLE_7DAY = "own 7 day"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix='!', intents=intents)
db = Database()
roblox_api = RobloxAPI(ROBLOX_API_KEY)

GAMEPASS_DURATIONS = {
    GAMEPASS_1DAY_ID: timedelta(days=1),
    GAMEPASS_7DAY_ID: timedelta(days=7)
}

GAMEPASS_ROLES = {
    GAMEPASS_1DAY_ID: ROLE_1DAY,
    GAMEPASS_7DAY_ID: ROLE_7DAY
}

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guild(s)')
    
    try:
        bot.tree.clear_commands(guild=None)
        await bot.tree.sync()
        print("Cleared global commands")
        
        synced = await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
        print(f"Synced {len(synced)} command(s) to guild {GUILD_ID}")
    except Exception as e:
        print(f"Failed to sync commands: {e}")
    
    if not hourly_verification.is_running():
        hourly_verification.start()
        print("Hourly verification task started (checks every hour)")

@bot.tree.command(name="link", description="Link your Discord account to your Roblox User ID", guild=discord.Object(id=GUILD_ID))
@app_commands.describe(roblox_id="Your Roblox User ID (numbers only)")
async def link(interaction: discord.Interaction, roblox_id: str):
    await interaction.response.defer(ephemeral=True)
    
    if not roblox_id.isdigit():
        embed = discord.Embed(
            title="❌ Invalid Roblox ID",
            description="Please provide a valid Roblox User ID (numbers only).",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    is_valid = await roblox_api.validate_roblox_id(roblox_id)
    if not is_valid:
        embed = discord.Embed(
            title="❌ Invalid Roblox User",
            description="This Roblox User ID does not exist. Please check and try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    existing_discord = db.get_discord_id(roblox_id)
    if existing_discord and existing_discord != str(interaction.user.id):
        embed = discord.Embed(
            title="❌ Roblox ID Already Linked",
            description="This Roblox ID is already linked to another Discord account.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    success = db.link_user(str(interaction.user.id), roblox_id)
    
    if success:
        user_info = await roblox_api.get_user_info(roblox_id)
        username = user_info.get('name', 'Unknown') if user_info else 'Unknown'
        
        embed = discord.Embed(
            title="✅ Account Linked Successfully",
            description=f"Your Discord account has been linked to Roblox user **{username}** (ID: {roblox_id})",
            color=discord.Color.green()
        )
        embed.add_field(
            name="Next Steps",
            value="Purchase one of the gamepasses and use `/verify` to get your role!",
            inline=False
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
    else:
        embed = discord.Embed(
            title="❌ Linking Failed",
            description="Failed to link your account. Please try again later.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="verify", description="Verify your gamepass purchase and get your role", guild=discord.Object(id=GUILD_ID))
async def verify(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    
    roblox_id = db.get_roblox_id(str(interaction.user.id))
    
    if not roblox_id:
        embed = discord.Embed(
            title="❌ Account Not Linked",
            description="You need to link your Roblox account first using `/link <your_roblox_id>`",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    active_assignment = db.get_active_role_assignment(str(interaction.user.id))
    if active_assignment and active_assignment['expiry_date'] > datetime.now():
        time_left = active_assignment['expiry_date'] - datetime.now()
        days = time_left.days
        hours = time_left.seconds // 3600
        
        embed = discord.Embed(
            title="⚠️ Active Subscription Exists",
            description=f"You already have an active subscription!",
            color=discord.Color.orange()
        )
        embed.add_field(
            name="Time Remaining",
            value=f"{days} day(s) and {hours} hour(s)",
            inline=False
        )
        embed.add_field(
            name="Note",
            value="You can only get the role once per purchase. Wait for your current subscription to expire before purchasing again.",
            inline=False
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    gamepass_found = None
    purchase_date = None
    duration = None
    
    print(f"[VERIFY] Checking gamepasses for Roblox ID: {roblox_id}")
    print(f"[VERIFY] Gamepass IDs to check: {list(GAMEPASS_DURATIONS.keys())}")
    
    for gamepass_id, gamepass_duration in GAMEPASS_DURATIONS.items():
        print(f"[VERIFY] Checking ownership for gamepass {gamepass_id}...")
        owns = await roblox_api.check_gamepass_ownership(roblox_id, gamepass_id)
        print(f"[VERIFY] Ownership result: {owns}")
        
        if owns:
            last_purchase = db.get_latest_purchase(roblox_id, gamepass_id)
            print(f"[VERIFY] Last purchase: {last_purchase}")
            
            if last_purchase:
                expected_expiry = last_purchase + gamepass_duration
                if datetime.now() < expected_expiry:
                    print(f"[VERIFY] Previous purchase still active, skipping")
                    continue
            
            gamepass_found = gamepass_id
            purchase_date = datetime.now()
            duration = gamepass_duration
            print(f"[VERIFY] Valid purchase found! Gamepass: {gamepass_id}")
            break
    
    if not gamepass_found or not purchase_date or not duration:
        print(f"[VERIFY] No valid purchase found for user {interaction.user.name}")
        embed = discord.Embed(
            title="❌ No Valid Purchase Found",
            description="You either don't own the required gamepass or you've already claimed your role for this purchase.",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Requirements",
            value="• Purchase one of the gamepasses\n• Wait for previous subscription to expire before repurchasing",
            inline=False
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    expiry_date = purchase_date + duration
    db.add_purchase_record(roblox_id, gamepass_found, purchase_date)
    db.add_role_assignment(str(interaction.user.id), roblox_id, gamepass_found, purchase_date, expiry_date)
    
    guild = bot.get_guild(GUILD_ID)
    if guild:
        member = guild.get_member(interaction.user.id)
        if member:
            role_name = GAMEPASS_ROLES.get(gamepass_found)
            role = discord.utils.get(guild.roles, name=role_name)
            if role:
                await member.add_roles(role)
                
                days = duration.days
                gamepass_name = "1-Day Premium" if gamepass_found == GAMEPASS_1DAY_ID else "7-Day Premium"
                
                embed = discord.Embed(
                    title="✅ Role Assigned Successfully",
                    description=f"You've been given the **{role_name}** role!",
                    color=discord.Color.green()
                )
                embed.add_field(name="Gamepass", value=gamepass_name, inline=True)
                embed.add_field(name="Duration", value=f"{days} day(s)", inline=True)
                embed.add_field(
                    name="Expires On",
                    value=f"<t:{int(expiry_date.timestamp())}:F>",
                    inline=False
                )
                embed.set_footer(text="Use /duration to check your remaining time")
                
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                embed = discord.Embed(
                    title="❌ Role Not Found",
                    description=f"The role '{role_name}' doesn't exist on this server. Please contact an administrator.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="duration", description="Check how much time is left on your subscription", guild=discord.Object(id=GUILD_ID))
async def duration(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    
    active_assignment = db.get_active_role_assignment(str(interaction.user.id))
    
    if not active_assignment:
        embed = discord.Embed(
            title="❌ No Active Subscription",
            description="You don't have an active subscription. Use `/verify` after purchasing a gamepass!",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    expiry_date = active_assignment['expiry_date']
    
    if expiry_date <= datetime.now():
        embed = discord.Embed(
            title="⏰ Subscription Expired",
            description="Your subscription has expired. Purchase the gamepass again to renew!",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    time_left = expiry_date - datetime.now()
    days = time_left.days
    hours = time_left.seconds // 3600
    minutes = (time_left.seconds % 3600) // 60
    
    embed = discord.Embed(
        title="⏰ Subscription Status",
        description="Your subscription is currently active!",
        color=discord.Color.blue()
    )
    embed.add_field(
        name="Time Remaining",
        value=f"{days} day(s), {hours} hour(s), and {minutes} minute(s)",
        inline=False
    )
    embed.add_field(
        name="Expires On",
        value=f"<t:{int(expiry_date.timestamp())}:F>",
        inline=False
    )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@tasks.loop(hours=1)
async def hourly_verification():
    est = pytz.timezone('US/Eastern')
    now_est = datetime.now(est)
    print(f"[{now_est.strftime('%Y-%m-%d %H:%M:%S EST')}] Running hourly verification...")
    
    active_assignments = db.get_all_active_assignments()
    
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found!")
        return
    
    removed_count = 0
    
    for assignment in active_assignments:
        if assignment['expiry_date'] <= datetime.now():
            member = guild.get_member(int(assignment['discord_id']))
            
            if member:
                gamepass_id = assignment.get('gamepass_id')
                
                if gamepass_id:
                    role_name = GAMEPASS_ROLES.get(gamepass_id)
                else:
                    continue
                
                if role_name:
                    role = discord.utils.get(guild.roles, name=role_name)
                    if role and role in member.roles:
                        await member.remove_roles(role)
                        print(f"Removed role '{role_name}' from {member.name} (expired)")
                        removed_count += 1
            
            db.deactivate_role_assignment(assignment['id'])
    
    print(f"Hourly verification complete. Removed {removed_count} expired role(s).")

@hourly_verification.before_loop
async def before_hourly_verification():
    await bot.wait_until_ready()
    print("Hourly verification will run every hour, starting now...")

if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("ERROR: DISCORD_BOT_TOKEN not found in environment variables!")
        print("Please create a .env file with your bot token.")
        exit(1)
    
    if not ROBLOX_API_KEY:
        print("WARNING: ROBLOX_API_KEY not found. Some features may not work properly.")
    
    if not GUILD_ID:
        print("ERROR: GUILD_ID not found in environment variables!")
        exit(1)
    
    if not GAMEPASS_1DAY_ID or not GAMEPASS_7DAY_ID:
        print("ERROR: Gamepass IDs not found in environment variables!")
        exit(1)
    
    bot.run(DISCORD_TOKEN)
