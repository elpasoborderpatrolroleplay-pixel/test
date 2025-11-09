# Discord Bot - Roblox Gamepass Role Manager

## Overview
A Python Discord bot that automatically manages role assignments based on Roblox gamepass purchases. The bot verifies gamepass ownership, assigns Discord roles for subscriptions (1-day or 7-day), and performs daily checks to remove expired roles.

## Purpose
- Prevent users from abusing subscription-based roles by getting them multiple times without repurchasing
- Automate role management based on Roblox gamepass purchases
- Track subscription durations and automatically remove roles when they expire
- Ensure one Roblox ID can only be linked to one Discord account

## Features
- **Account Linking**: Users link their Discord account to their Roblox User ID (one-to-one mapping)
- **Purchase Verification**: Bot checks Roblox API to verify gamepass ownership
- **Automatic Role Assignment**: Assigns the "bought" role when a valid purchase is detected
- **Abuse Prevention**: Prevents users from claiming the role multiple times without repurchasing
- **Daily Verification**: Runs every 24 hours (midnight EST) to check and remove expired roles
- **Duration Tracking**: Users can check remaining time on their subscription
- **Subscription Types**: 
  - 1-Day gamepass: Role lasts 1 day
  - 7-Day gamepass: Role lasts 7 days

## Recent Changes
- Initial project setup (November 9, 2025)
- Created database system for tracking user mappings and role assignments
- Implemented Roblox API integration for gamepass verification
- Built Discord bot with slash commands: `/link`, `/verify`, `/duration`
- Added daily verification scheduler with EST timezone support
- Implemented abuse prevention logic

## Project Architecture

### Files
- `bot.py` - Main Discord bot with commands and verification logic
- `database.py` - SQLite database wrapper for user data and role tracking
- `roblox_api.py` - Roblox API integration for gamepass verification
- `.env` - Environment variables (bot token, API keys, configuration)
- `.env.example` - Template for required environment variables

### Database Schema
- `user_mappings` - Links Discord IDs to Roblox IDs (one-to-one)
- `role_assignments` - Tracks all role assignments with expiry dates
- `purchase_history` - Records gamepass purchases to prevent abuse

### Commands
- `/link <roblox_id>` - Link Discord account to Roblox User ID
- `/verify` - Verify gamepass purchase and receive role
- `/duration` - Check remaining subscription time

### Scheduled Tasks
- Daily verification at midnight EST to remove expired roles
- Runs continuously to check all active subscriptions

## Configuration Required
Set these environment variables in `.env`:
- `DISCORD_BOT_TOKEN` - Your Discord bot token
- `ROBLOX_API_KEY` - Your Roblox Open Cloud API key
- `GUILD_ID` - Your Discord server ID
- `ROLE_NAME` - The role to assign (default: "bought")
- `GAMEPASS_1DAY_ID` - Roblox gamepass ID for 1-day subscription
- `GAMEPASS_7DAY_ID` - Roblox gamepass ID for 7-day subscription

## User Preferences
None set yet.

## Dependencies
- discord.py - Discord bot framework
- aiohttp - Async HTTP requests for Roblox API
- APScheduler - Task scheduling for daily verification
- python-dotenv - Environment variable management
- pytz - Timezone handling (EST)
- sqlite3 - Built-in database
