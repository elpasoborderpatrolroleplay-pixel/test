import aiohttp
from datetime import datetime, timedelta
from typing import Optional, List, Dict

class RobloxAPI:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://apis.roblox.com"
        self.games_url = "https://games.roproxy.com"
        self.users_url = "https://users.roproxy.com"
    
    async def get_user_info(self, roblox_id: str) -> Optional[Dict]:
        url = f"{self.users_url}/v1/users/{roblox_id}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data
                    else:
                        print(f"Error fetching user info: {response.status}")
                        return None
        except Exception as e:
            print(f"Exception fetching user info: {e}")
            return None
    
    async def check_gamepass_ownership(self, roblox_id: str, gamepass_id: str) -> bool:
        url = f"https://inventory.roproxy.com/v1/users/{roblox_id}/items/GamePass/{gamepass_id}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('data', []) != []
                    return False
        except Exception as e:
            print(f"Exception checking gamepass ownership: {e}")
            return False
    
    async def get_gamepass_sales(self, universe_id: str, gamepass_id: str, start_date: Optional[datetime] = None) -> List[Dict]:
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        
        url = f"https://apis.roblox.com/cloud/v2/universes/{universe_id}/user-restrictions"
        
        headers = {
            "x-api-key": self.api_key
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('sales', [])
                    else:
                        print(f"Error fetching gamepass sales: {response.status}")
                        text = await response.text()
                        print(f"Response: {text}")
                        return []
        except Exception as e:
            print(f"Exception fetching gamepass sales: {e}")
            return []
    
    async def verify_recent_purchase(self, roblox_id: str, gamepass_id: str, since_date: datetime) -> Optional[datetime]:
        try:
            owns_gamepass = await self.check_gamepass_ownership(roblox_id, gamepass_id)
            
            if owns_gamepass:
                return datetime.now()
            
            return None
            
        except Exception as e:
            print(f"Exception verifying purchase: {e}")
            return None
    
    async def validate_roblox_id(self, roblox_id: str) -> bool:
        user_info = await self.get_user_info(roblox_id)
        return user_info is not None
