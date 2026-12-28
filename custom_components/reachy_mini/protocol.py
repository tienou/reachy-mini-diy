"""Small, testable MQTT state model. No motors or network access."""
from datetime import time
import json
import re


class State:
    def __init__(self):
        self.data = {}
        self.dates = {}
        self.online = False

    def receive(self, key, value, now):
        if not isinstance(value, str) or len(value)>4096:
            return False
        if key == "disponible":
            if value not in ("online","offline"):
                return False
            self.online = value == "online"
            if not self.online:
                self.data.clear()
                self.dates.clear()
            return True
        if key in ("contexte","diagnostic"):
            try:
                value=json.loads(value)
            except ValueError:
                return False
            if not isinstance(value,dict):
                return False
        elif key == "cibles":
            if value not in {"0","1","2","3"}:
                return False
            value=int(value)
        elif key=="etat":
            if not value or len(value)>64:
                return False
        elif key=="radar/disponible":
            if value not in ("online","offline"):
                return False
            if value=="offline":
                self.data.pop("cibles",None)
        else:
            return False
        self.data[key]=value
        self.dates[key]=now
        return True

    def live(self, now):
        return self.online and 0 <= now-self.dates.get("contexte",-1000) < 15

    def count(self, now):
        if (self.live(now) and self.data.get("radar/disponible")=="online"
                and 0 <= now-self.dates.get("cibles",-1000)<4):
            return self.data.get("cibles")
        return None

    def context(self,key):
        return self.data.get("contexte",{}).get(key)

    def schedule(self, key):
        value=self.context(key)
        if isinstance(value,str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",value):
            return time.fromisoformat(value)
        return None
