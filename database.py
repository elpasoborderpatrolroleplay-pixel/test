import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, List

class Database:
    def __init__(self, db_path: str = "bot_data.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_mappings (
                discord_id TEXT PRIMARY KEY,
                roblox_id TEXT UNIQUE NOT NULL,
                linked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS role_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT NOT NULL,
                roblox_id TEXT NOT NULL,
                gamepass_id TEXT NOT NULL,
                purchase_date TIMESTAMP NOT NULL,
                expiry_date TIMESTAMP NOT NULL,
                role_given_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                role_removed_at TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (discord_id) REFERENCES user_mappings(discord_id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS purchase_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roblox_id TEXT NOT NULL,
                gamepass_id TEXT NOT NULL,
                purchase_date TIMESTAMP NOT NULL,
                checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(roblox_id, gamepass_id, purchase_date)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def link_user(self, discord_id: str, roblox_id: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT discord_id FROM user_mappings WHERE roblox_id = ?",
                (roblox_id,)
            )
            existing = cursor.fetchone()
            
            if existing and existing['discord_id'] != discord_id:
                conn.close()
                return False
            
            cursor.execute(
                "INSERT OR REPLACE INTO user_mappings (discord_id, roblox_id) VALUES (?, ?)",
                (discord_id, roblox_id)
            )
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error linking user: {e}")
            return False
    
    def get_roblox_id(self, discord_id: str) -> Optional[str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT roblox_id FROM user_mappings WHERE discord_id = ?",
            (discord_id,)
        )
        result = cursor.fetchone()
        conn.close()
        
        return result['roblox_id'] if result else None
    
    def get_discord_id(self, roblox_id: str) -> Optional[str]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT discord_id FROM user_mappings WHERE roblox_id = ?",
            (roblox_id,)
        )
        result = cursor.fetchone()
        conn.close()
        
        return result['discord_id'] if result else None
    
    def add_role_assignment(self, discord_id: str, roblox_id: str, gamepass_id: str, purchase_date: datetime, expiry_date: datetime) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO role_assignments 
                (discord_id, roblox_id, gamepass_id, purchase_date, expiry_date, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (discord_id, roblox_id, gamepass_id, purchase_date.isoformat(), expiry_date.isoformat()))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding role assignment: {e}")
            return False
    
    def get_active_role_assignment(self, discord_id: str) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM role_assignments 
            WHERE discord_id = ? AND is_active = 1
            ORDER BY expiry_date DESC
            LIMIT 1
        """, (discord_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result['id'],
                'discord_id': result['discord_id'],
                'roblox_id': result['roblox_id'],
                'gamepass_id': result['gamepass_id'],
                'purchase_date': datetime.fromisoformat(result['purchase_date']),
                'expiry_date': datetime.fromisoformat(result['expiry_date']),
                'role_given_at': datetime.fromisoformat(result['role_given_at']),
                'is_active': bool(result['is_active'])
            }
        return None
    
    def deactivate_role_assignment(self, assignment_id: int) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE role_assignments 
                SET is_active = 0, role_removed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (assignment_id,))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error deactivating role assignment: {e}")
            return False
    
    def get_all_active_assignments(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM role_assignments 
            WHERE is_active = 1
        """)
        
        results = cursor.fetchall()
        conn.close()
        
        assignments = []
        for result in results:
            assignments.append({
                'id': result['id'],
                'discord_id': result['discord_id'],
                'roblox_id': result['roblox_id'],
                'gamepass_id': result['gamepass_id'],
                'purchase_date': datetime.fromisoformat(result['purchase_date']),
                'expiry_date': datetime.fromisoformat(result['expiry_date']),
                'role_given_at': datetime.fromisoformat(result['role_given_at']),
                'is_active': bool(result['is_active'])
            })
        
        return assignments
    
    def add_purchase_record(self, roblox_id: str, gamepass_id: str, purchase_date: datetime) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR IGNORE INTO purchase_history 
                (roblox_id, gamepass_id, purchase_date)
                VALUES (?, ?, ?)
            """, (roblox_id, gamepass_id, purchase_date.isoformat()))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding purchase record: {e}")
            return False
    
    def get_latest_purchase(self, roblox_id: str, gamepass_id: str) -> Optional[datetime]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT purchase_date FROM purchase_history 
            WHERE roblox_id = ? AND gamepass_id = ?
            ORDER BY purchase_date DESC
            LIMIT 1
        """, (roblox_id, gamepass_id))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return datetime.fromisoformat(result['purchase_date'])
        return None
